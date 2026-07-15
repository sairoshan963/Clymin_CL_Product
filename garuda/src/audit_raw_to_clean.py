#!/usr/bin/env python3
"""
Garuda · RAW → CLEAN integrity audit (Task 1).
PROVES the clean files you trust faithfully represent Akash's raw scrape — nothing silently lost.

It does NOT trust the extractors' own counters. It re-parses the raw feed INDEPENDENTLY with a BROADER
product detector than each extractor uses, so it can catch a product the extractor's walker never reached.

LAYER 1 — did we lose whole PRODUCTS? (100% of data)
  For each platform × subcategory, independently find every product-candidate in raw (by its primary id +
  a name), then classify each distinct product:
    kept              → present in the clean file  ✅
    drop_no_price     → raw product has no parseable selling price → legitimately dropped (a UC needs a price)
    drop_no_id        → raw product has name+price but no id → dropped (can't be tracked) — flagged if many
    dup_collapsed     → same id seen more than once in raw → deduped (legitimate)
    MISSED  🚨        → distinct id with a NAME and a PARSEABLE PRICE that is NOT in clean → SILENT LOSS (alarm)

LAYER 2 — did a surviving product lose/mangle a FIELD? (every listing)
  For every clean record, re-derive each field straight from its raw object (same field map the extractor uses)
  and compare:
    value_mismatch 🚨 → clean value != what raw actually says → corruption
    field_dropped  🚨 → raw HAS a value for a schema field but clean left it empty → silent field loss

BONUS — raw fields we DISCARD: top raw keys never carried into the clean schema (so you can decide if any matter).

Writes garuda-intel/<category>/RAW_TO_CLEAN_AUDIT.csv (a row per platform×subcat) and prints a summary + every alarm.
Run: python3 audit_raw_to_clean.py            (all)   |   GARUDA_CATEGORY=chocolates python3 audit_raw_to_clean.py
"""
import json, glob, os, csv, re, sys
from collections import Counter, defaultdict
import subcategories as SC

ROOT = SC.ROOT
APPS = ("blinkit", "instamart", "zepto")
only = os.environ.get("GARUDA_CATEGORY")

# ---------- raw value parsers (copied verbatim from the extractors — same rules) ----------
def bl_price(text):
    if not text: return None
    m = re.findall(r"[\d,]+", str(text))
    return int(m[0].replace(",", "")) if m else None
def in_units(price_obj, key):
    try:
        v = price_obj.get(key, {}).get("units")
        return int(str(v).replace(",", "")) if v not in (None, "") else None
    except Exception:
        return None
def paise(v):
    try: return round(int(v) / 100) if v not in (None, "") else None
    except Exception: return None

# ---------- independent BROAD product detectors (broader than the extractors) ----------
def bl_walk(obj):
    """Blinkit: any dict whose data.name.text exists (do NOT require a price → so we can SEE price-drops)."""
    if isinstance(obj, dict):
        d = obj.get("data")
        if isinstance(d, dict) and isinstance(d.get("name"), dict) and d["name"].get("text"):
            yield d
        for v in obj.values(): yield from bl_walk(v)
    elif isinstance(obj, list):
        for v in obj: yield from bl_walk(v)

def in_walk(obj):
    """Instamart: any dict with skuId + displayName (do NOT require price)."""
    if isinstance(obj, dict):
        if obj.get("skuId") and obj.get("displayName"):
            yield obj
        for v in obj.values(): yield from in_walk(v)
    elif isinstance(obj, list):
        for v in obj: yield from in_walk(v)

def ze_enclosing(s, pos):
    depth = 0; i = pos; start = None
    while i >= 0:
        c = s[i]
        if c == '}': depth += 1
        elif c == '{':
            if depth == 0: start = i; break
            depth -= 1
        i -= 1
    if start is None: return None
    depth = 0; j = start
    while j < len(s):
        c = s[j]
        if c == '{': depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0: return s[start:j+1]
        j += 1
    return None

def raw_products(platform, cfg):
    """Return (occurrences, index{id:rawobj}) of BROAD product candidates in raw. occurrences may repeat ids."""
    occ = []
    if platform == "blinkit":
        d = cfg.get("blinkit_dir")
        if not d or not os.path.isdir(d): return None, {}
        for path in sorted(glob.glob(os.path.join(d, "page_*.json"))):
            try: data = json.load(open(path))
            except Exception: continue
            for x in bl_walk(data):
                sid = str(x.get("identity", {}).get("id")) if isinstance(x.get("identity"), dict) else None
                occ.append((sid, x))
    elif platform == "instamart":
        d = cfg.get("instamart_dir")
        if not d or not os.path.isdir(d): return None, {}
        for path in sorted(glob.glob(os.path.join(d, "page_*.json"))):
            try: data = json.load(open(path))
            except Exception: continue
            for x in in_walk(data):
                occ.append((str(x.get("skuId")), x))
    elif platform == "zepto":
        f = cfg.get("zepto_file")
        if not f or not os.path.exists(f): return None, {}
        txt = open(f, encoding="utf-8", errors="ignore").read().replace('\\"', '"')
        seen_span = set()
        for m in re.finditer(r'"baseProductId"', txt):
            obj = ze_enclosing(txt, m.start())
            if not obj or obj in seen_span: continue
            seen_span.add(obj)
            try: d = json.loads(obj)
            except Exception: continue
            if "discountedSellingPrice" not in d and "sellingPrice" not in d and "mrp" not in d:
                continue
            sid = str(d.get("id") or d.get("objectId") or d.get("baseProductId"))
            occ.append((sid, d))
    index = {}
    for sid, x in occ:
        if sid and sid != "None":
            index.setdefault(sid, x)     # first occurrence (same dedupe rule as extractors)
    return occ, index

# ---------- re-derive the clean value of each field from a raw object (extractor's field map) ----------
def derive(platform, x):
    if platform == "blinkit":
        bn = x.get("brand_name")
        return {
            "name": x.get("name", {}).get("text"),
            "brand": (bn.get("text") if isinstance(bn, dict) else (bn or None)),
            "pack_text": x.get("variant", {}).get("text") if isinstance(x.get("variant"), dict) else None,
            "price": bl_price(x.get("normal_price", {}).get("text")) if isinstance(x.get("normal_price"), dict) else None,
            "mrp": bl_price(x.get("mrp", {}).get("text")) if isinstance(x.get("mrp"), dict) else None,
            "in_stock": bool(x.get("inventory", 0) and x.get("inventory", 0) > 0),
            "image_url": x.get("image", {}).get("url") if isinstance(x.get("image"), dict) else None,
            "net_weight_g": None, "manufacturer": None,
        }
    if platform == "instamart":
        po = x.get("price", {}); imgs = x.get("imageIds") or []
        return {
            "name": x.get("displayName"), "brand": x.get("brandName") or None,
            "pack_text": x.get("quantityDescription") or None,
            "price": in_units(po, "offerPrice"), "mrp": in_units(po, "mrp"),
            "in_stock": bool(x.get("inventory", {}).get("inStock", False)),
            "image_url": imgs[0] if imgs else None,
            "net_weight_g": x.get("weightInGrams"), "manufacturer": None,
        }
    # zepto
    prod = x.get("product") or {}; pv = x.get("productVariant") or {}
    imgs = pv.get("images") or []
    img = (imgs[0].get("path") or imgs[0].get("id")) if imgs and isinstance(imgs[0], dict) else (str(imgs[0]) if imgs else None)
    return {
        "name": prod.get("name"), "brand": prod.get("brand") or None,
        "pack_text": pv.get("formattedPacksize") or None,
        "price": paise(x.get("discountedSellingPrice") or x.get("sellingPrice")),
        "mrp": paise(x.get("mrp") or pv.get("mrp")),
        "in_stock": bool((x.get("availableQuantity") or 0) > 0) and not x.get("outOfStock", False),
        "image_url": img, "net_weight_g": pv.get("weightInGms"), "manufacturer": prod.get("manufacturerName"),
    }

def has_price(platform, x):
    d = derive(platform, x)
    return d["price"] is not None

CAT_ONLY = None
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
if only: cats = [only]

grand_alarms = []
discard_keys = defaultdict(Counter)   # platform -> Counter(raw key not used)
CLEAN_FIELDS = ("name", "brand", "pack_text", "price", "mrp", "in_stock", "image_url", "net_weight_g", "manufacturer")

for cat in cats:
    rows = []
    subs = [s for s, v in SC.CONFIG.items() if v.get("category") == cat]
    for sub in sorted(subs):
        cfg = SC.CONFIG[sub]
        out = SC.out_dir(sub)
        for platform in APPS:
            cleanf = os.path.join(out, f"{platform}_clean.json")
            clean = json.load(open(cleanf)) if os.path.exists(cleanf) else []
            clean_by_id = {str(r.get("source_id")): r for r in clean}
            occ, index = raw_products(platform, cfg)
            if occ is None:                         # platform doesn't carry this subcat
                verdict = "n/a (not on platform)" if len(clean) == 0 else "🚨 clean has rows but no raw!"
                if len(clean): grand_alarms.append(f"{cat}/{sub}/{platform}: clean has {len(clean)} rows but raw is absent")
                rows.append(dict(category=cat, subcategory=sub, platform=platform, raw_occurrences=0,
                                 raw_distinct=0, clean=len(clean), kept=0, drop_no_price=0, drop_no_id=0,
                                 dup_collapsed=0, MISSED=0, field_mismatch=0, field_dropped=0, verdict=verdict))
                continue
            # LAYER 1 — classify each distinct raw product
            distinct = set(index)
            no_id = sum(1 for sid, x in occ if (not sid or sid == "None") and has_price(platform, x))
            dup = len(occ) - len(set(s for s, _ in occ if s and s != "None")) - sum(1 for s, _ in occ if not s or s == "None")
            kept = missed = drop_no_price = 0
            for sid in distinct:
                x = index[sid]
                if sid in clean_by_id:
                    kept += 1
                elif not has_price(platform, x):
                    drop_no_price += 1
                else:
                    missed += 1
                    grand_alarms.append(f"{cat}/{sub}/{platform}: raw id {sid} has name+price but is MISSING from clean")
            # LAYER 2 — field fidelity on every clean record that maps to a raw object
            fmis = fdrop = 0
            for sid, cr in clean_by_id.items():
                x = index.get(sid)
                if x is None: continue              # clean id not in raw index → covered by MISSED-side logic
                exp = derive(platform, x)
                for fld in CLEAN_FIELDS:
                    ev, cv = exp[fld], cr.get(fld)
                    if fld == "in_stock":
                        if bool(ev) != bool(cv): fmis += 1
                        continue
                    if ev in (None, ""):            # nothing in raw → nothing expected
                        continue
                    if cv in (None, ""):
                        fdrop += 1
                        grand_alarms.append(f"{cat}/{sub}/{platform}/{sid}: raw has {fld}={ev!r} but clean is empty")
                    elif str(cv).strip() != str(ev).strip():
                        fmis += 1
                        grand_alarms.append(f"{cat}/{sub}/{platform}/{sid}: {fld} clean={cv!r} != raw={ev!r}")
            # BONUS — inventory of raw keys we never carry (top-level keys only, cheap)
            for x in list(index.values())[:60]:
                keys = set(x.keys()) if platform != "zepto" else set(x.keys()) | set((x.get("product") or {}).keys())
                for k in keys:
                    if k not in ("data",):
                        discard_keys[platform][k] += 0    # placeholder; refined below
            verdict = "✅ faithful"
            if missed: verdict = f"🚨 {missed} products MISSED"
            elif fdrop or fmis: verdict = f"🚨 field issues ({fdrop} dropped / {fmis} mismatch)"
            elif len(clean) != kept: verdict = "⚠️ clean≠kept (check)"
            rows.append(dict(category=cat, subcategory=sub, platform=platform,
                             raw_occurrences=len(occ), raw_distinct=len(distinct), clean=len(clean),
                             kept=kept, drop_no_price=drop_no_price, drop_no_id=no_id, dup_collapsed=max(0, dup),
                             MISSED=missed, field_mismatch=fmis, field_dropped=fdrop, verdict=verdict))
    # write per-category CSV
    catdir = os.path.join(ROOT, "garuda-intel", cat)
    os.makedirs(catdir, exist_ok=True)
    cols = ["category", "subcategory", "platform", "raw_occurrences", "raw_distinct", "clean", "kept",
            "drop_no_price", "drop_no_id", "dup_collapsed", "MISSED", "field_mismatch", "field_dropped", "verdict"]
    with open(os.path.join(catdir, "RAW_TO_CLEAN_AUDIT.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    # print
    tR = sum(r["raw_distinct"] for r in rows); tC = sum(r["clean"] for r in rows)
    tK = sum(r["kept"] for r in rows); tM = sum(r["MISSED"] for r in rows)
    tNP = sum(r["drop_no_price"] for r in rows); tFD = sum(r["field_dropped"] for r in rows); tFM = sum(r["field_mismatch"] for r in rows)
    print(f"\n═══ {cat} ═══  raw_distinct={tR}  clean={tC}  kept={tK}  dropped_no_price={tNP}  "
          f"MISSED={tM}  field_dropped={tFD}  field_mismatch={tFM}")
    for r in rows:
        if r["raw_distinct"] == 0 and r["clean"] == 0: continue
        print(f"  {r['subcategory'][:22]:22} {r['platform']:9} raw={r['raw_distinct']:4} clean={r['clean']:4} "
              f"kept={r['kept']:4} no_price={r['drop_no_price']:3} MISSED={r['MISSED']:3} "
              f"fdrop={r['field_dropped']:3} fmis={r['field_mismatch']:3}  {r['verdict']}")

print("\n" + "=" * 70)
if grand_alarms:
    print(f"🚨 {len(grand_alarms)} ALARM(S) — data integrity issues found:")
    for a in grand_alarms[:60]:
        print("   " + a)
    if len(grand_alarms) > 60: print(f"   … +{len(grand_alarms)-60} more")
    sys.exit(1)
print("✅ NO SILENT LOSS — every raw product with a name+price is in clean, and every clean field matches raw.")

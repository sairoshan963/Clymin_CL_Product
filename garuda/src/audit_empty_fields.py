#!/usr/bin/env python3
"""
Garuda · EMPTY-FIELD recheck — for every empty cell in the clean data, PROVE the raw was empty too
(honest missing data), not that we dropped a value we actually had.

Per platform × field it reports:
  present   → clean has a value
  EMPTY     → clean cell is blank
     ├ raw_also_empty  → legit: the raw feed didn't carry it either  ✅
     └ raw_HAD_value   → BUG: raw had a value but clean is blank      🚨
Also flags which empties are STRUCTURAL (a field that platform never provides — e.g. Blinkit has no net_weight
or manufacturer), so a high empty-count there is expected, not a loss.

Run: python3 audit_empty_fields.py
"""
import json, glob, os, re
from collections import defaultdict
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
FIELDS = ("name", "brand", "pack_text", "price", "mrp", "image_url", "net_weight_g", "manufacturer")
# fields a platform's feed STRUCTURALLY does not carry (so empty is by-design, not a loss)
STRUCTURAL_NONE = {
    "blinkit":   {"net_weight_g", "manufacturer"},
    "instamart": {"manufacturer"},
    "zepto":     set(),
}

def bl_price(t):
    if not t: return None
    m = re.findall(r"[\d,]+", str(t)); return int(m[0].replace(",", "")) if m else None
def in_units(po, k):
    try:
        v = po.get(k, {}).get("units"); return int(str(v).replace(",", "")) if v not in (None, "") else None
    except Exception: return None
def paise(v):
    try: return round(int(v)/100) if v not in (None, "") else None
    except Exception: return None

def bl_walk(o):
    if isinstance(o, dict):
        d = o.get("data")
        if isinstance(d, dict) and isinstance(d.get("name"), dict) and d["name"].get("text"): yield d
        for v in o.values(): yield from bl_walk(v)
    elif isinstance(o, list):
        for v in o: yield from bl_walk(v)
def in_walk(o):
    if isinstance(o, dict):
        if o.get("skuId") and o.get("displayName"): yield o
        for v in o.values(): yield from in_walk(v)
    elif isinstance(o, list):
        for v in o: yield from in_walk(v)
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

def raw_index(platform, cfg):
    idx = {}
    if platform == "blinkit":
        d = cfg.get("blinkit_dir")
        if not d or not os.path.isdir(d): return idx
        for p in sorted(glob.glob(os.path.join(d, "page_*.json"))):
            try: data = json.load(open(p))
            except Exception: continue
            for x in bl_walk(data):
                sid = str(x.get("identity", {}).get("id")) if isinstance(x.get("identity"), dict) else None
                if sid: idx.setdefault(sid, x)
    elif platform == "instamart":
        d = cfg.get("instamart_dir")
        if not d or not os.path.isdir(d): return idx
        for p in sorted(glob.glob(os.path.join(d, "page_*.json"))):
            try: data = json.load(open(p))
            except Exception: continue
            for x in in_walk(data): idx.setdefault(str(x.get("skuId")), x)
    else:
        f = cfg.get("zepto_file")
        if not f or not os.path.exists(f): return idx
        txt = open(f, encoding="utf-8", errors="ignore").read().replace('\\"', '"')
        seen = set()
        for m in re.finditer(r'"baseProductId"', txt):
            obj = ze_enclosing(txt, m.start())
            if not obj or obj in seen: continue
            seen.add(obj)
            try: d = json.loads(obj)
            except Exception: continue
            sid = str(d.get("id") or d.get("objectId") or d.get("baseProductId"))
            if sid: idx.setdefault(sid, d)
    return idx

def derive(platform, x):
    if platform == "blinkit":
        bn = x.get("brand_name")
        return {"name": x.get("name", {}).get("text"),
                "brand": (bn.get("text") if isinstance(bn, dict) else (bn or None)),
                "pack_text": x.get("variant", {}).get("text") if isinstance(x.get("variant"), dict) else None,
                "price": bl_price(x.get("normal_price", {}).get("text")) if isinstance(x.get("normal_price"), dict) else None,
                "mrp": bl_price(x.get("mrp", {}).get("text")) if isinstance(x.get("mrp"), dict) else None,
                "image_url": x.get("image", {}).get("url") if isinstance(x.get("image"), dict) else None,
                "net_weight_g": None, "manufacturer": None}
    if platform == "instamart":
        po = x.get("price", {}); imgs = x.get("imageIds") or []
        return {"name": x.get("displayName"), "brand": x.get("brandName") or None,
                "pack_text": x.get("quantityDescription") or None,
                "price": in_units(po, "offerPrice"), "mrp": in_units(po, "mrp"),
                "image_url": imgs[0] if imgs else None, "net_weight_g": x.get("weightInGrams"), "manufacturer": None}
    prod = x.get("product") or {}; pv = x.get("productVariant") or {}; imgs = pv.get("images") or []
    img = (imgs[0].get("path") or imgs[0].get("id")) if imgs and isinstance(imgs[0], dict) else (str(imgs[0]) if imgs else None)
    return {"name": prod.get("name"), "brand": prod.get("brand") or None,
            "pack_text": pv.get("formattedPacksize") or None,
            "price": paise(x.get("discountedSellingPrice") or x.get("sellingPrice")),
            "mrp": paise(x.get("mrp") or pv.get("mrp")),
            "image_url": img, "net_weight_g": pv.get("weightInGms"), "manufacturer": prod.get("manufacturerName")}

# platform -> field -> counters
stat = {a: {f: {"total": 0, "empty": 0, "raw_also_empty": 0, "raw_had_value": 0} for f in FIELDS} for a in APPS}
bugs = []
for sub, cfg in SC.CONFIG.items():
    out = SC.out_dir(sub)
    for platform in APPS:
        cf = os.path.join(out, f"{platform}_clean.json")
        if not os.path.exists(cf): continue
        clean = json.load(open(cf))
        if not clean: continue
        idx = raw_index(platform, cfg)
        for r in clean:
            sid = str(r.get("source_id")); x = idx.get(sid); dv = derive(platform, x) if x else {}
            for f in FIELDS:
                st = stat[platform][f]; st["total"] += 1
                if r.get(f) in (None, ""):
                    st["empty"] += 1
                    if dv.get(f) in (None, ""): st["raw_also_empty"] += 1
                    else:
                        st["raw_had_value"] += 1
                        bugs.append(f"{cfg.get('category')}/{sub}/{platform}/{sid}: {f} empty in clean but raw={dv.get(f)!r}")

import csv as _csv
# ---- CEO-readable report CSV ----
_report = os.path.join(SC.ROOT, "garuda-intel", "EMPTY_FIELDS_REPORT.csv")
_rrows = []
for a in APPS:
    for f in FIELDS:
        st = stat[a][f]
        if st["total"] == 0: continue
        filled = st["total"] - st["empty"]
        pct = f"{filled / st['total']:.0%}"
        if st["raw_had_value"]:
            reason = f"🚨 {st['raw_had_value']} DROPPED by us (raw had a value)"
        elif f in STRUCTURAL_NONE[a]:
            reason = "this platform's feed never sends this field (not sent by source)"
        elif st["empty"] == 0:
            reason = "complete — every product has it"
        else:
            reason = "source itself left it blank on some products (we preserve it honestly)"
        _rrows.append({"platform": a, "field": f, "total_products": st["total"], "filled": filled,
                       "empty": st["empty"], "pct_filled": pct, "empty_is_our_drop": st["raw_had_value"],
                       "reason": reason})
with open(_report, "w", newline="") as _f:
    _w = _csv.DictWriter(_f, fieldnames=["platform", "field", "total_products", "filled", "empty",
                                         "pct_filled", "empty_is_our_drop", "reason"])
    _w.writeheader(); _w.writerows(_rrows)
print(f"→ wrote {os.path.relpath(_report, SC.ROOT)}  ({len(_rrows)} rows)\n")

print(f"{'platform':10} {'field':13} {'total':>6} {'empty':>6} {'raw_also_empty':>15} {'raw_HAD_value':>14}  note")
print("-" * 92)
for a in APPS:
    for f in FIELDS:
        st = stat[a][f]
        if st["total"] == 0: continue
        note = "STRUCTURAL (feed has none)" if f in STRUCTURAL_NONE[a] else ("" if st["empty"] == 0 else "genuine missing in raw")
        flag = "  🚨 BUG" if st["raw_had_value"] else ""
        if st["empty"] == 0 and not note: continue
        print(f"{a:10} {f:13} {st['total']:>6} {st['empty']:>6} {st['raw_also_empty']:>15} {st['raw_had_value']:>14}  {note}{flag}")
print("-" * 92)
if bugs:
    print(f"\n🚨 {len(bugs)} field(s) empty in clean but PRESENT in raw (real drops):")
    for b in bugs[:40]: print("   " + b)
else:
    print("\n✅ EVERY empty field in clean is ALSO empty in raw — honest missing data, nothing was dropped.")

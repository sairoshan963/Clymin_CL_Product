#!/usr/bin/env python3
"""
Shared loader for all MATCH-based use cases (UC1/UC2/UC4/UC5/UC11...).
ONE place builds the list of CERTIFIED MATCHED products (from _shown_groups.json) with
cly_id + location + per-app {price, mrp, in_stock}, so each UC file stays THIN (just its own metric).
Fix the plumbing here once instead of copy-pasting it into every uc_*.py.
(Brand-level use cases like UC7 use raw listings, not matches, so they don't use this.)
"""
import json, os, csv
import subcategories as SC


# ─────────────────────────────────────────────────────────────────────────────────────────────
# SEGMENT JOIN — ONE place, so a key-convention change (e.g. the seg_key re-key) is fixed here for
# EVERY use case at once, never copy-pasted into each uc_*.py (that's how uc_packsize silently broke:
# it joined by cly_id after _segments were re-keyed to seg_key → 0 rows). All segment-using UCs MUST
# use load_segments()/segment_of() + call assert_segment_coverage() so a broken join FAILS LOUD.
def load_segments(catdir, subs):
    """Load _segments_<sub>.json for a category → {key: seg}. Keys are seg_key (content-based) in current
    files; older files used cly_id. segment_of() handles both, so callers don't care which."""
    seg = {}
    for sub in subs:
        f = os.path.join(catdir, f"_segments_{sub}.json")
        if os.path.exists(f):
            for c in json.load(open(f)):
                seg[c["id"]] = c
    return seg

def segment_of(pr, seg):
    """THE canonical product→segment lookup: seg_key first (current), cly_id fallback (older files)."""
    return seg.get(pr.get("seg_key")) or seg.get(pr.get("cly_id"))

def assert_segment_coverage(products, seg, where, min_frac=0.2):
    """Silent-0 guard: if segments EXIST but almost none join, the key convention broke — FAIL LOUD
    instead of shipping 0 rows. (min_frac low on purpose: many products legitimately have no segment;
    but ~0% when segments exist = a join bug, e.g. seg_key vs cly_id.)"""
    if not seg or not products:
        return
    hit = sum(1 for pr in products if segment_of(pr, seg))
    frac = hit / len(products)
    if frac < min_frac:
        raise SystemExit(
            f"[{where}] SEGMENT JOIN BROKEN — only {hit}/{len(products)} products ({frac:.0%}) matched a "
            f"segment though {len(seg)} segments exist. The _segments files are keyed differently than the "
            f"lookup (seg_key vs cly_id). Fix uc_common.segment_of — do NOT ship 0 rows silently.")


def load(category=None):
    CATEGORY = category or os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
    # SINGLE SOURCE OF TRUTH: the corrected master DB is now the DEFAULT source (migration cut over
    # after review). Set GARUDA_USE_DB=0 to force the legacy JSON path; auto-falls-back if the DB isn't built.
    if os.environ.get("GARUDA_USE_DB", "1") != "0":
        import uc_db_source
        if uc_db_source.available():
            return uc_db_source.load_db(CATEGORY, mode="matched")
    SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
    PINCODE = SC.PINCODE; CITY = SC.CITY
    SNAPSHOT_DATE = SC.SNAPSHOT.split("@")[-1] if "@" in SC.SNAPSHOT else SC.SNAPSHOT
    # UNIT from Yash's sheet per category (never assumed) — code REFUSES an unconfigured category.
    _UCFG = json.load(open(os.path.join(SC.ROOT, "garuda-veda", "usecase-config.json")))["categories"]
    if CATEGORY not in _UCFG:
        raise SystemExit(f"[usecase-config] '{CATEGORY}' is NOT configured. READ its Yash sheet, then add its "
                         f"benchmark_unit + unit_mult to garuda-veda/usecase-config.json BEFORE building its use cases.")
    CATDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY); os.makedirs(CATDIR, exist_ok=True)
    EXCL = scope_excludes(CATDIR)   # products AI-confirmed out-of-category — skip everywhere

    products = []
    mid_seen = {}   # CLY master_id -> count (suffix -2,-3… so each shown product gets a UNIQUE cly_id)
    seen_src = set()   # (platform, source_id) already emitted — a listing scraped under 2 shelves must be
                       # counted ONCE (load_all has this guard; load() was missing it → cross-shelf double-count)
    for sub in SUBS:
        D = SC.out_dir(sub)
        sg = os.path.join(D, "_shown_groups.json")
        if not os.path.exists(sg): continue
        idx = {}
        for p in ("blinkit", "instamart", "zepto"):
            f = os.path.join(D, f"{p}_clean.json")
            if os.path.exists(f):
                for r in json.load(open(f)):
                    if (r.get("name") or "").strip().lower() in EXCL: continue   # scope filter
                    idx[(p, str(r["source_id"]))] = r
        # flavour + sugar live in normalized.json (needed for same-flavour + same-sugar rival matching in UC1)
        flav = {}; sug = {}; umeas = {}
        nj = os.path.join(D, "normalized.json")
        if os.path.exists(nj):
            for r in json.load(open(nj)):
                flav[(r["platform"], str(r["source_id"]))] = r.get("flavour")
                sug[(r["platform"], str(r["source_id"]))] = r.get("sugar")
                umeas[(r["platform"], str(r["source_id"]))] = measure_from_unit(r.get("qty_unit"))
        qty = {}; brand_of = {}; mid_of = {}; pack_of = {}; unit_of = {}
        for m in json.load(open(os.path.join(D, "mapped.json"))):
            # MULTIPACK FIX: master carries single-unit size (qty_ml_or_g) + pack_count separately.
            # For ₹/unit we need TOTAL volume = unit × count (a 6×250ml = 1500ml, not 250ml).
            # qty_ml_or_g stays single-unit for MATCHING (untouched); we only fix the use-case size here.
            us = m.get("qty_ml_or_g"); pc = m.get("pack_count") or 1
            total = us * pc if us else None
            b = (m.get("brand") or "").strip(); mid = m.get("master_id")
            for p, e in m["matches"].items():
                k = (p, str(e["source_id"])); qty[k] = total; unit_of[k] = us; pack_of[k] = pc; brand_of[k] = b; mid_of[k] = mid
            for e in m.get("extras", []):
                k = (e["platform"], str(e["source_id"])); qty[k] = total; unit_of[k] = us; pack_of[k] = pc; brand_of[k] = b; mid_of[k] = mid

        for g in json.load(open(sg)):
            gk = [(p, str(sid)) for p, sid in g]
            if any(k in seen_src for k in gk):   # this listing already emitted under another shelf → skip the dup
                continue
            seen_src.update(gk)
            recs = [(p, str(sid), idx.get((p, str(sid)), {})) for p, sid in g]
            name = next((r.get("name") for _, _, r in recs if r.get("name")), "")
            q = next((qty.get((p, sid)) for p, sid, _ in recs if qty.get((p, sid))), None)     # TOTAL volume
            pc = next((pack_of.get((p, sid)) for p, sid, _ in recs if pack_of.get((p, sid))), 1)
            us = next((unit_of.get((p, sid)) for p, sid, _ in recs if unit_of.get((p, sid))), None)
            brand = next((brand_of.get((p, sid)) for p, sid, _ in recs if brand_of.get((p, sid))), "")
            flavour = next((flav.get((p, sid)) for p, sid, _ in recs if flav.get((p, sid))), "regular")
            _sr = next((sug.get((p, sid)) for p, sid, _ in recs if sug.get((p, sid))), "regular")
            sugar = "sugar-free" if _sr in ("zero", "diet", "light") else "regular"   # regular ≠ zero/diet/light
            _nm = (name or "").lower()   # NAME override — a labelled no-added-sugar SKU must NOT read as regular
            if any(k in _nm for k in ("no added sugar", "no sugar", "unsweetened", "without sugar", "sugar free", "sugar-free", "zero sugar")):
                sugar = "sugar-free"
            _mid = next((mid_of.get((p, sid)) for p, sid, _ in recs if mid_of.get((p, sid))), None)
            cly_id = None
            if _mid:
                n = mid_seen.get(_mid, 0); mid_seen[_mid] = n + 1
                cly_id = _mid if n == 0 else f"{_mid}-{n+1}"
            # per-app view: first record for the app, but prefer one that carries a price
            apps = {}
            for p, sid, r in recs:
                price = r.get("price"); stock = r.get("in_stock", True)
                if p not in apps or (price and apps[p]["price"] is None):
                    apps[p] = {"price": price, "mrp": r.get("mrp"), "in_stock": stock}
            detail = [{"app": p, "name": (r.get("name") or "")[:55],
                       "size": (r.get("pack_text") or r.get("net_weight_g")),
                       "mrp": r.get("mrp"), "price": r.get("price")} for p, _, r in recs]
            products.append({
                "cly_id": cly_id, "pincode": PINCODE, "city": CITY, "snapshot_date": SNAPSHOT_DATE,
                "subcategory": sub, "brand": brand, "product": name[:60], "flavour": flavour, "sugar": sugar,
                "measure": next((umeas.get((p, sid)) for p, sid, _ in recs if umeas.get((p, sid))), None),
                "pack_size": q,                      # TOTAL volume (unit × count) — correct for ₹/unit
                "unit_size": us, "pack_count": pc, "is_multipack": pc > 1,
                "pack_mismatch": pack_mismatch(detail),   # per-app pack counts differ → cross-app gap is a pack artifact
                "apps": apps, "detail": detail,
            })
    return {
        "category": CATEGORY, "subs": SUBS, "unit_label": _UCFG[CATEGORY]["benchmark_unit"],
        "measure": measure_of(_UCFG[CATEGORY]["benchmark_unit"]),
        "unit_mult": _UCFG[CATEGORY]["unit_mult"], "size_bands": _UCFG[CATEGORY].get("size_bands", []),
        "subcat_units": _UCFG[CATEGORY].get("subcat_units", {}),   # per-subcat unit overrides (mixed-unit categories, e.g. tea-coffee)
        "per_product_unit_subcats": _UCFG[CATEGORY].get("per_product_unit_subcats", []),   # subcats priced per-product by qty_unit (cold-drinks powders)
        "catdir": CATDIR,
        "pincode": PINCODE, "city": CITY, "snapshot_date": SNAPSHOT_DATE, "products": products,
    }

def load_all(category=None):
    """PER-PLATFORM loader — uses EVERY in-stock listing, not just cross-app certified matches.
    For a same-app benchmark a single-app product is still a valid competitor, so requiring a cross-app
    match (as load() does) was dropping ~75% of the data we already have. Here we build a product identity
    from (subcategory, brand, flavour, total-size, pack) — same brand+flavour+size IS the same product for
    a per-platform rival comparison — and dedupe within each app to its cheapest in-stock offer. UC2/UC4/UC5
    (which compare the SAME product across apps) still use load()'s certified matches; only UC1 uses this."""
    CATEGORY = category or os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
    if os.environ.get("GARUDA_USE_DB", "1") != "0":   # DB is the default source now (see load()); GARUDA_USE_DB=0 = legacy JSON
        import uc_db_source
        if uc_db_source.available():
            return uc_db_source.load_db(CATEGORY, mode="all")
    SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
    PINCODE = SC.PINCODE; CITY = SC.CITY
    SNAPSHOT_DATE = SC.SNAPSHOT.split("@")[-1] if "@" in SC.SNAPSHOT else SC.SNAPSHOT
    _UCFG = json.load(open(os.path.join(SC.ROOT, "garuda-veda", "usecase-config.json")))["categories"]
    if CATEGORY not in _UCFG:
        raise SystemExit(f"[usecase-config] '{CATEGORY}' is NOT configured.")
    CATDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY); os.makedirs(CATDIR, exist_ok=True)
    EXCL = scope_excludes(CATDIR)   # products AI-confirmed out-of-category (non-beverage etc.) — skip everywhere
    PPU_SUBS = set(_UCFG[CATEGORY].get("per_product_unit_subcats", []))   # split rival groups by form (g vs ml) here

    groups = {}   # identity key -> product dict
    seen_src = set()   # (app, source_id) already consumed — guards the cloned-catalog data bug where a
                       # platform's whole catalog was copied into every subcategory folder (chips/biscuits
                       # Instamart). First subcategory wins; later clones skipped → no over-count. No-op for
                       # clean data (a source_id lives in exactly one subcategory). See audit uc7-instamart-clone.
    for sub in SUBS:
        D = SC.out_dir(sub)
        norm = {}
        nj = os.path.join(D, "normalized.json")
        if os.path.exists(nj):
            for r in json.load(open(nj)):
                norm[(r["platform"], str(r["source_id"]))] = r
        else:                                              # WARN — no size tags → this subcat gets silently skipped (audit P1#13)
            print(f"⚠️  [load_all] no normalized.json for '{sub}' → its products lack size and will be DROPPED. Run normalize/flavour first.")
        for p in ("blinkit", "instamart", "zepto"):
            f = os.path.join(D, f"{p}_clean.json")
            if not os.path.exists(f): continue
            for r in json.load(open(f)):
                if (r.get("name") or "").strip().lower() in EXCL: continue   # scope filter: drop out-of-category
                sid = (p, str(r.get("source_id")))
                if sid in seen_src: continue          # cloned-catalog dup → count once (first subcat wins)
                seen_src.add(sid)
                if not r.get("in_stock"): continue
                price = r.get("price")
                if not price or price <= 0: continue
                nr = norm.get((p, str(r["source_id"])), {})
                us = nr.get("qty_ml_or_g"); pc = nr.get("pack_count") or 1
                if not us: continue
                total = us * pc
                brand = (r.get("brand") or "").strip()
                flavour = nr.get("flavour") or "regular"
                _sr = nr.get("sugar") or "regular"
                sugar = "sugar-free" if _sr in ("zero", "diet", "light") else "regular"
                _nm = (r.get("name") or "").lower()
                if any(k in _nm for k in ("no added sugar", "no sugar", "unsweetened", "without sugar", "sugar free", "sugar-free", "zero sugar")):
                    sugar = "sugar-free"
                key = (sub, brand.lower(), flavour, sugar, total, pc)
                if sub in PPU_SUBS: key = key + (measure_from_unit(nr.get("qty_unit")),)   # form-split only where flagged
                g = groups.get(key)
                if g is None:
                    g = groups[key] = {
                        "cly_id": f"ALL-{len(groups)+1:05d}", "pincode": PINCODE, "city": CITY,
                        # content fingerprint for the SEGMENT join (stable — can't rot like the positional cly_id)
                        "seg_key": f"{sub}|{brand.lower()}|{total}|{pc}|{flavour}|{sugar}",
                        "snapshot_date": SNAPSHOT_DATE, "subcategory": sub, "brand": brand,
                        "product": (r.get("name") or "")[:60], "flavour": flavour, "sugar": sugar,
                        "measure": measure_from_unit(nr.get("qty_unit")),
                        "pack_size": total, "unit_size": us, "pack_count": pc, "is_multipack": pc > 1,
                        "apps": {}, "detail": [],
                    }
                # keep the CHEAPEST in-stock offer per app (dedupe within-app duplicates/variants)
                cur = g["apps"].get(p)
                if cur is None or (cur["price"] is None) or (price < cur["price"]):
                    g["apps"][p] = {"price": price, "mrp": r.get("mrp"), "in_stock": True}
                g["detail"].append({"app": p, "name": (r.get("name") or "")[:55],
                                    "size": r.get("pack_text"), "mrp": r.get("mrp"), "price": price})
    products = list(groups.values())
    return {
        "category": CATEGORY, "subs": SUBS, "unit_label": _UCFG[CATEGORY]["benchmark_unit"],
        "measure": measure_of(_UCFG[CATEGORY]["benchmark_unit"]),
        "unit_mult": _UCFG[CATEGORY]["unit_mult"], "size_bands": _UCFG[CATEGORY].get("size_bands", []),
        "subcat_units": _UCFG[CATEGORY].get("subcat_units", {}),   # per-subcat unit overrides (mixed-unit categories, e.g. tea-coffee)
        "per_product_unit_subcats": _UCFG[CATEGORY].get("per_product_unit_subcats", []),
        "catdir": CATDIR, "pincode": PINCODE, "city": CITY, "snapshot_date": SNAPSHOT_DATE, "products": products,
    }

import re as _re
_UNIT_RE = r"ml|l|ltr|litre|g|gm|kg"
def _packnum(name):
    """Pack COUNT from a name, robust to BOTH notations (2026-07-14 fix): 'pack of N', 'N x <size>' (count-first),
    and '<size> x N' (size-first). Previously only count-first parsed → '300 ml x 4' read as 1 → false pack-mismatch
    vs '4 x 300 ml' (same pack, different word order) — which hid real cross-app price gaps in UC2/UC5."""
    n = (name or "").lower()
    m = _re.search(r"pack of\s*(\d+)", n);                            _ = m and 0
    if m: return int(m.group(1))
    m = _re.search(r"(\d+)\s*[x×]\s*\d+\s*(?:" + _UNIT_RE + r")\b", n)   # "4 x 300 ml"  → count first
    if m: return int(m.group(1))
    m = _re.search(r"(?:" + _UNIT_RE + r")\s*[x×]\s*(\d+)", n)           # "300 ml x 4"  → count last
    if m: return int(m.group(1))
    m = _re.search(r"(\d+)\s*[x×]\s*\d", n)                              # generic "N x M"
    if m: return int(m.group(1))
    return 1
def pack_mismatch(detail):
    """True if a matched group's per-app product names imply DIFFERENT pack counts (e.g. an 8-pack on Blinkit
    matched to a single on Zepto) → the cross-app price gap is a pack artifact, not a real difference."""
    # read pack from NAME + pack_text (size): one app may put "Pack of 4" in the name, another "300 ml x 4" in pack_text
    packs = {d["app"]: _packnum(f"{d.get('name','')} {d.get('size','')}") for d in (detail or [])}
    return len(set(packs.values())) > 1

def scope_excludes(catdir):
    """Set of lowercased product NAMES AI-confirmed out-of-category (non-beverage etc.), from _scope.json.
    Applied at load time so EVERY use case reads only in-scope products (fix once, clean everywhere)."""
    p = os.path.join(catdir, "_scope.json")
    if not os.path.exists(p): return set()
    return set(json.load(open(p)).get("exclude_name_lower", {}).keys())

_AICHK = None
def ai_verdict(uc, cat, cly_id):
    """AI honesty-check verdict for a flagged row (real / artifact / unsure / ''). Shared by UC2/UC4/UC5.
    Verdicts produced by the verify pass, keyed by md5(uc+cat+cly_id) in garuda-intel/_smalluc_verdicts.json."""
    global _AICHK
    if _AICHK is None:
        import hashlib as _h  # noqa
        p = os.path.join(SC.ROOT, "garuda-intel", "_smalluc_verdicts.json")
        _AICHK = json.load(open(p)) if os.path.exists(p) else {}
    import hashlib
    k = hashlib.md5((uc + cat + str(cly_id)).encode()).hexdigest()[:12]
    return _AICHK.get(k, {}).get("verdict", "")

_AICHK2 = None
def ai_verdict2(uc, cat, cly_id):
    """SECOND (skeptic) judge verdict for UC2/4/5 rows — from garuda-intel/_smalluc_verdicts2.json."""
    global _AICHK2
    if _AICHK2 is None:
        p = os.path.join(SC.ROOT, "garuda-intel", "_smalluc_verdicts2.json")
        _AICHK2 = json.load(open(p)) if os.path.exists(p) else {}
    import hashlib
    k = hashlib.md5((uc + cat + str(cly_id)).encode()).hexdigest()[:12]
    return _AICHK2.get(k, {}).get("verdict", "")

def ai_status2(v1, v2):
    """Combine two judges into a double-verify status. v1=judge#1 (legit/real/bad-match/artifact/unsure/''),
    v2=judge#2 (real/hold/false/''). Shown-as-trusted needs BOTH to agree it's real."""
    if v1 in ("bad-match", "artifact") or v2 == "false":
        return "artifact"                       # either judge flags it bad → hold/flag
    good1 = v1 in ("legit", "real"); good2 = v2 == "real"
    if good1 and good2:
        return "double-verified"                # both agree → trusted
    if good1:
        return "verify-1judge"                  # judge#1 ok, judge#2 couldn't confirm → show but caveat
    return v1 or ""

def measure_of(unit_label):
    """The base measure a size is counted in — derived from the category's benchmark_unit
    (litre/ml → 'ml' for volume; 100g/kg/g → 'g' for weight). Category rule, not per-product."""
    return "ml" if "l" in (unit_label or "").lower() else "g"

def unit_for(ctx, subcat):
    """Resolve the benchmark unit for a SUBCATEGORY (handles mixed-unit categories like tea-coffee, where
    powders are ₹/100g but ready-to-drink is ₹/litre). Returns (unit_label, unit_mult, measure, size_bands).
    Falls back to the category default when the subcat has no override."""
    o = ctx.get("subcat_units", {}).get(subcat)
    if o:
        return o["benchmark_unit"], o["unit_mult"], measure_of(o["benchmark_unit"]), o.get("size_bands", ctx["size_bands"])
    return ctx["unit_label"], ctx["unit_mult"], ctx["measure"], ctx["size_bands"]

def measure_from_unit(u):
    """A product's physical measure from its own qty_unit: grams→'g' (weight), millilitres→'ml' (volume)."""
    u = (u or "").strip().lower()
    if u in ("g", "gm", "gram", "grams", "kg"): return "g"
    if u in ("ml", "l", "ltr", "litre", "liter"): return "ml"
    return None

def unit_for_product(ctx, subcat, measure):
    """Per-PRODUCT unit — for categories flagged `per_product_unit` (mixed powder/liquid in one subcategory,
    e.g. cold-drinks instant-drink-mixes), price each product by its OWN form: grams→₹/100g, ml→₹/litre.
    Other categories keep curated per-subcat units (unit_for) untouched — they were verified correct and their
    qty_unit can be noisy, so we don't let a stray unit flip them. Returns (label, mult, measure, size_bands)."""
    label, mult, meas, bands = unit_for(ctx, subcat)
    if subcat not in ctx.get("per_product_unit_subcats", []):
        return label, mult, meas, bands
    if measure == "g" and meas != "g":   return "100g", 100, "g", bands
    if measure == "ml" and meas != "ml": return "litre", 1000, "ml", bands
    return label, mult, meas, bands

def size_band(size, cuts):
    """Bucket a total pack size into a like-for-like band label from tunable cutpoints."""
    if not size: return "?"
    lo = 0
    for c in cuts:
        if size < c: return f"{lo}-{c}"
        lo = c
    return f"{lo}+"

def price_view(pr):
    """valid = apps priced (>0) AND in-stock; oos = listed apps that are out-of-stock or priceless."""
    valid = {}; oos = []
    for a, d in pr["apps"].items():
        if d["price"] and d["price"] > 0 and d["in_stock"]: valid[a] = d["price"]
        else: oos.append(a)
    return valid, oos

def write_csv(catdir, name, cols, rows):
    with open(os.path.join(catdir, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

# ---- AI-verify LAYER helpers (shared, so no per-UC duplication) ----
# Policy: rules do the math; AI judges only the ANOMALOUS rows. Each UC detects its own "weird" rows
# and dumps them to _<uc>_verify.json for the AI judge (same pattern as UC2's _biggap_verify.json).
def dump_verify(catdir, uc, flagged):
    json.dump(flagged, open(os.path.join(catdir, f"_{uc}_verify.json"), "w"), indent=1, ensure_ascii=False, default=str)
    return len(flagged)

def mad_outliers(items, valfn, k=3.5):
    """Robust, DATA-DERIVED outlier flag (median + MAD) — no magic threshold. Needs >=5 points."""
    xs = [x for x in items if valfn(x) is not None]
    if len(xs) < 5: return []
    vals = sorted(valfn(x) for x in xs); med = vals[len(vals) // 2]
    devs = sorted(abs(valfn(x) - med) for x in xs); mad = devs[len(devs) // 2] or 1
    return [x for x in xs if abs(valfn(x) - med) > k * mad]

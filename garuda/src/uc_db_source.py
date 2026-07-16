#!/usr/bin/env python3
"""
DB-backed source for the use-case loaders (the migration to a single source of truth).

Reads the CORRECTED master-DB export (garuda-db/data/*.csv) — which already has name-aware
listing ownership, over-grouping quarantine (held), cross-subcat identity merge, cross-shelf
dedup, and per-product measure — and returns the SAME product-dict shape uc_common.load()/
load_all() produce, so the UCs inherit every correctness fix WITHOUT re-deriving identity.

mode="matched"  → only status='matched' products (the cross-app certified set; ~ load())
mode="all"      → matched + single (per-platform benchmark set; ~ load_all()), held/unsure excluded.

Enable via env GARUDA_USE_DB=1 (uc_common routes to this). Off by default until reviewed.
"""
import os, csv
import subcategories as SC

DATA = os.path.join(SC.ROOT, "garuda-db", "data")


def _rows(name):
    p = os.path.join(DATA, name)
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []


def _num(x):
    try:
        if x in (None, ""): return None
        v = float(x)
        return int(v) if v == int(v) else v      # whole numbers as int (₹60 not ₹60.0)
    except (TypeError, ValueError): return None


def available():
    return os.path.exists(os.path.join(DATA, "products.csv"))


def load_db(category, mode="matched"):
    import json
    from uc_common import pack_mismatch    # lazy (uc_common calls us) — used for the pack-artifact guard
    _UCFG = json.load(open(os.path.join(SC.ROOT, "garuda-veda", "usecase-config.json")))["categories"]
    if category not in _UCFG:
        raise SystemExit(f"[usecase-config] '{category}' not configured.")
    PINCODE = SC.PINCODE; CITY = SC.CITY
    SNAPSHOT_DATE = SC.SNAPSHOT.split("@")[-1] if "@" in SC.SNAPSHOT else SC.SNAPSHOT
    CATDIR = os.path.join(SC.ROOT, "garuda-intel", category)

    cat_of = {r["id"]: (r["category"], r["subcategory"]) for r in _rows("categories.csv")}
    brand_of = {r["id"]: r["brand"] for r in _rows("brands.csv")}
    seg_of = {r["id"]: r["segment_type"] for r in _rows("segments.csv")}
    plat_of = {r["id"]: r["platform"] for r in _rows("platforms.csv")}

    # observations by lst_id at the latest snapshot
    obs_rows = _rows("observations.csv")
    latest = max((r["snapshot_date"] for r in obs_rows), default=SNAPSHOT_DATE)
    obs = {r["lst_id"]: r for r in obs_rows if r["snapshot_date"] == latest}

    # pack_text per listing (from normalized) — needed for pack_mismatch + per-app pack columns
    packtext = {r["lst_id"]: r.get("pack_text") for r in _rows("normalized.csv") if r.get("lst_id")}

    # listings by product
    lst_by_cly = {}
    for l in _rows("listings.csv"):
        lst_by_cly.setdefault(l["cly_id"], []).append(l)

    want = {"matched"} if mode == "matched" else {"matched", "single"}
    products = []
    for p in _rows("products.csv"):
        cat, sub = cat_of.get(p["category_id"], ("", ""))
        if cat != category:
            continue
        lsts = lst_by_cly.get(p["cly_id"], [])
        status = (lsts[0]["status"] if lsts else "")   # uniform per product
        if status not in want:
            continue
        us = int(p["qty_ml_or_g"]) if p.get("qty_ml_or_g") not in (None, "") else None
        pc = int(p["pack_count"]) if p.get("pack_count") not in (None, "") else 1
        total = us * pc if us else None
        apps, detail = {}, []
        for l in lsts:
            plat = plat_of.get(l["platform_id"], l["platform_id"])
            o = obs.get(l["lst_id"], {})
            price = _num(o.get("price")); mrp = _num(o.get("mrp"))
            instock = (o.get("in_stock") in ("t", "true", "True", "1"))
            if plat not in apps or (price and apps[plat]["price"] is None):
                apps[plat] = {"price": price, "mrp": mrp, "in_stock": instock}
            detail.append({"app": plat, "name": (l.get("listing_name") or "")[:55],
                           "size": packtext.get(l["lst_id"]), "mrp": mrp, "price": price})   # pack_text (was None)
        # sugar: field check + the NAME override (unsweetened/no-added-sugar) — matches uc_common.load()
        _sr = (p.get("sugar") or "").lower()
        sugar = "sugar-free" if _sr in ("zero", "diet", "light") else "regular"
        _dn = (p.get("display_name") or "").lower()
        if any(k in _dn for k in ("no added sugar", "no sugar", "unsweetened", "without sugar", "sugar free", "sugar-free", "zero sugar")):
            sugar = "sugar-free"
        products.append({
            "cly_id": p["cly_id"], "pincode": PINCODE, "city": CITY, "snapshot_date": latest,
            "subcategory": sub, "brand": brand_of.get(p["brand_id"], ""), "product": p["display_name"][:60],
            "flavour": p.get("flavour") or "regular", "sugar": sugar, "measure": p.get("measure") or None,
            "seg_key": f'{sub}|{(brand_of.get(p["brand_id"],"") or "").lower()}|{total}|{pc}|{p.get("flavour") or "regular"}|{sugar}',
            "segment_db": seg_of.get(p["segment_id"], ""),   # segment straight from the corrected DB
            "pack_size": total, "unit_size": us, "pack_count": pc, "is_multipack": pc > 1,
            "pack_mismatch": pack_mismatch(detail),   # apps list different pack sizes → cross-app gap is a pack artifact
            "apps": apps, "detail": detail, "status": status,
        })

    return {
        "category": category, "subs": sorted({p["subcategory"] for p in products}),
        "unit_label": _UCFG[category]["benchmark_unit"],
        "measure": ("ml" if "l" in _UCFG[category]["benchmark_unit"].lower() else "g"),
        "unit_mult": _UCFG[category]["unit_mult"], "size_bands": _UCFG[category].get("size_bands", []),
        "subcat_units": _UCFG[category].get("subcat_units", {}),
        "per_product_unit_subcats": _UCFG[category].get("per_product_unit_subcats", []),
        "catdir": CATDIR, "pincode": PINCODE, "city": CITY, "snapshot_date": latest, "products": products,
        "_source": "master-db",
    }

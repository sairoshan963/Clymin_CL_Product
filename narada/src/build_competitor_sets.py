#!/usr/bin/env python3
"""
BUILD COMPETITOR-SETS (the rival map) — persist "who competes with whom" into the veda so it's REMEMBERED
knowledge, not recomputed every run. Derives, per category → subcategory → segment, the set of rival brands
(the brands present in that segment). Written to narada-veda/data/competitor-sets.json as `overrides`, marked
`_confirmed: false` (a human/veda-agent confirms; until then the engine's default 'same-subcategory' still applies).
Re-runnable: a tool the veda-agent runs each snapshot to grow the rival map.
Run: python3 build_competitor_sets.py   (all categories with segments)
"""
import os, json, glob
from collections import defaultdict
import subcategories as SC

ROOT = SC.ROOT
VEDA = os.path.join(ROOT, "narada-veda")
CATS = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def canon_map(cat):
    p = os.path.join(ROOT, "narada-intel", cat, "_brand_aliases.json")
    a = {k.lower(): v for k, v in json.load(open(p)).items()} if os.path.exists(p) else {}
    return lambda raw: a.get((raw or "").strip().lower(), (raw or "").strip())

# id -> brand from clean data (via source_id) is complex; simplest: read segments (id,type) + map id->brand
# through the same load the UCs use. We use load_all to get cly_id -> (brand, subcat).
from uc_common import load_all

overrides = {}
for cat in CATS:
    catdir = os.path.join(ROOT, "narada-intel", cat)
    if not glob.glob(os.path.join(catdir, "_segments_*.json")):
        continue
    os.environ["NARADA_CATEGORY"] = cat
    import importlib, uc_common
    importlib.reload(uc_common)
    ctx = uc_common.load_all()
    canon = canon_map(cat)
    id_info = {p["cly_id"]: (canon(p["brand"]), p["subcategory"]) for p in ctx["products"]}
    # segment membership: (subcat, segment_type) -> {brands}
    seg_brands = defaultdict(set)
    for f in glob.glob(os.path.join(catdir, "_segments_*.json")):
        for c in json.load(open(f)):
            if c.get("type") == "exclude":
                continue
            info = id_info.get(c["id"])
            if not info:
                continue
            brand, sub = info
            if brand:
                seg_brands[(sub, c["type"])].add(brand)
    segs = {}
    for (sub, seg), brands in sorted(seg_brands.items()):
        if len(brands) >= 2:                                  # a competitive set needs >=2 brands
            segs[f"{sub}::{seg}"] = sorted(brands)
    if segs:
        overrides[cat] = {"_source": "derived from verified _segments (build_competitor_sets.py)",
                          "_confirmed": False, "segments": segs}

p = os.path.join(VEDA, "data", "competitor-sets.json")
doc = json.load(open(p))
doc["overrides"] = overrides
json.dump(doc, open(p, "w"), indent=1, ensure_ascii=False)
n = sum(len(v["segments"]) for v in overrides.values())
print(f"competitor-sets.json: {n} rival segments across {len(overrides)} categories written (pending confirm).")
for cat, v in overrides.items():
    print(f"   {cat}: {len(v['segments'])} segments")

#!/usr/bin/env python3
"""
UC7 brand-normalization PREP (step 1 of prep -> AI -> apply).
Problem: each app spells a brand its own way ("Coca-Cola" / "Coca Cola" / "Coke Zero" / "Coca-cola US"),
so exact-text grouping scatters one brand into many keys and under-counts share-of-shelf.
This dumps every DISTINCT raw brand string in the category (with per-app counts + sample product names)
so an AI agent can cluster spellings/sub-lines into ONE canonical consumer brand.
Output: garuda-intel/<category>/_brand_norm_input.json   (AI reads this -> writes _brand_aliases.json)
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc7_brand_prep.py
"""
import json, os
from collections import defaultdict
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
SUBS = [k for k, v in SC.CONFIG.items() if v.get("category") == CATEGORY]
PLATS = ("blinkit", "instamart", "zepto")

agg = {}  # raw_lower -> {"raw_seen": set, "per_app": {p:n}, "total": n, "samples": [names]}
for sub in SUBS:
    D = SC.out_dir(sub)
    for p in PLATS:
        f = os.path.join(D, f"{p}_clean.json")
        if not os.path.exists(f): continue
        for r in json.load(open(f)):
            raw = (r.get("brand") or "").strip()
            key = raw.lower()
            if not key or key == "(unknown)": key = "(unbranded/unknown)"
            a = agg.setdefault(key, {"raw_seen": set(), "per_app": defaultdict(int), "total": 0, "samples": []})
            if raw: a["raw_seen"].add(raw)
            a["per_app"][p] += 1; a["total"] += 1
            nm = (r.get("name") or "").strip()
            if nm and len(a["samples"]) < 3 and nm not in a["samples"]: a["samples"].append(nm[:70])

out = [{
    "raw_brand": k,
    "raw_variants": sorted(v["raw_seen"]),
    "total": v["total"],
    "per_app": dict(v["per_app"]),
    "sample_products": v["samples"],
} for k, v in agg.items()]
out.sort(key=lambda x: -x["total"])

CATDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY); os.makedirs(CATDIR, exist_ok=True)
with open(os.path.join(CATDIR, "_brand_norm_input.json"), "w") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print(f"[{CATEGORY}] brand-prep: {len(out)} distinct raw brand strings -> _brand_norm_input.json")

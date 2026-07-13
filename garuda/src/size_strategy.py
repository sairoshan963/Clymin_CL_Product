#!/usr/bin/env python3
"""
SIZE-STRATEGY (runs BEFORE UC1) — DATA-DERIVED standard pack sizes, PER SUBCATEGORY (no hardcode, no web).
Roshan: "each subcategory has its OWN size world" — a soft-drink (200/750/2000ml), an energy can (250/355ml),
a concentrate (700ml) and instant-mix sachets are totally different, so a category-level band is too coarse.
We DERIVE each subcategory's real pack sizes from ALL in-stock listings (load_all) and write them nested in
garuda-veda/uc_rules.json → size_standards[category][subcategory]. UC1 snaps rivals to the SAME subcat standard.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 size_strategy.py  (populates every subcategory of that category)
"""
import json, os
from collections import Counter, defaultdict
from uc_common import load_all

MIN_COUNT = 3        # a "standard" size must appear >= this many times in the SUBCATEGORY (a real pack, not noise)
MERGE_TOL = 0.08     # two standards within 8% are the same pack (scrape noise: 250 vs 255) → merge

def derive_standards(sizes):
    cnt = Counter(s for s in sizes if s)
    cands = sorted(s for s, n in cnt.items() if n >= MIN_COUNT)
    stds = []
    for s in cands:
        if stds and (s - stds[-1]) / stds[-1] <= MERGE_TOL:
            if cnt[s] > cnt[stds[-1]]: stds[-1] = s
        else:
            stds.append(s)
    return stds

ctx = load_all()
CAT = ctx["category"]
bysub = defaultdict(list)
for pr in ctx["products"]:
    if pr.get("unit_size"): bysub[pr["subcategory"]].append(int(pr["unit_size"]))
    if pr.get("pack_size"): bysub[pr["subcategory"]].append(int(pr["pack_size"]))

RULES = os.path.normpath(os.path.join(ctx["catdir"], "..", "..", "garuda-veda", "uc_rules.json"))
R = json.load(open(RULES))
ss = R.setdefault("size_standards", {})
# migrate any old flat list to nested form (back-compat) then write per-subcategory
if isinstance(ss.get(CAT), list):
    ss[CAT] = {"_all": ss[CAT]}
cat_ss = ss.setdefault(CAT, {})
all_sizes = []
for sub, sizes in bysub.items():
    stds = derive_standards(sizes)
    cat_ss[sub] = stds
    all_sizes += sizes
cat_ss["_all"] = derive_standards(all_sizes)          # category-wide union (fallback for the certified path)
json.dump(R, open(RULES, "w"), indent=2)
print(f"[{CAT}] derived per-subcategory standard sizes → uc_rules.json:")
for sub in sorted(bysub):
    print(f"   {sub[:24]:25} {' · '.join(str(s) for s in cat_ss[sub])}")

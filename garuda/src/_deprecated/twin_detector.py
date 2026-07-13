#!/usr/bin/env python3
"""
Garuda · VERIFY — the "twin detector" (Step 1, category-independent).
Common sense: an app never lists the EXACT same SKU twice. So if a match GROUP contains
2+ listings from the SAME platform, those are "twins" that must differ in a HIDDEN way
(bottle vs tetra, jar vs carton, promo pack). → flag them: don't blindly show as one match;
send to vision / hold. No per-category rules — pure logic, works everywhere.
Run: python3 twin_detector.py
"""
import json, os
from collections import Counter
import subcategories as SC

SUBS = ["soft-drinks","energy-drinks","fruit-juices","cold-coffee-iced-tea","soda-mixers",
        "hydration-drinks","water-ice-cubes","mango-drinks","coconut-water","instant-drink-mixes","plant-milk"]

total_groups = twin_groups = 0
flagged = []
for sub in SUBS:
    D = SC.out_dir(sub)
    sg = os.path.join(D, "_shown_groups.json")
    if not os.path.exists(sg): continue
    idx = {}
    for p in ("blinkit","instamart","zepto"):
        f = os.path.join(D, f"{p}_clean.json")
        if os.path.exists(f):
            for r in json.load(open(f)): idx[(p, str(r["source_id"]))] = r
    for g in json.load(open(sg)):
        total_groups += 1
        per_plat = Counter(p for p, _ in g)
        if any(c >= 2 for c in per_plat.values()):        # SAME platform appears 2+ times = twins
            twin_groups += 1
            rows = []
            for p, sid in g:
                r = idx.get((p, str(sid)), {})
                rows.append((p, r.get("name","")[:44], r.get("pack_text") or r.get("net_weight_g"), r.get("mrp")))
            flagged.append((sub, rows))

print(f"shown match groups checked : {total_groups}")
print(f"TWIN groups flagged (same platform 2+ times → hidden difference) : {twin_groups}")
print(f"→ these should go to VISION / HOLD, not shown blindly as one match.\n")
for sub, rows in flagged[:20]:
    print(f"  [{sub}]")
    for p, nm, pk, mrp in rows:
        print(f"     {p:9} | {nm:44} | {pk} | MRP {mrp}")
    print()

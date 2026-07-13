#!/usr/bin/env python3
"""
Narada · Recall Scanner (diagnostic).
Finds CROSS-PLATFORM products that look like the SAME item but did NOT match —
the recall leak behind single_platform.csv. Blocks by (size, pack), requires high
name similarity + same zero/regular signature, and flags pairs whose brands DIFFER
or are missing. Output = candidate brand-alias fixes for veda (human/AI reviews
before applying — precision-first). Does NOT change matches; it only reports.

Run: NARADA_SUBCAT=<sub> python3 narada/src/recall_scan.py   (or loop all subcats)
"""
import json, os, csv, sys
from difflib import SequenceMatcher
from collections import defaultdict, Counter
import subcategories as SC

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)

_ZERO = ("zero", "sugar free", "sugar-free", "no sugar", "diet", "lite", "light")
def zero_sig(name):
    n = (name or "").lower()
    return any(t in n for t in _ZERO)

items = json.load(open(os.path.join(OUT, "normalized.json")))
# only look at products that ended up SOLO (not already in a x-platform match)
masters = json.load(open(os.path.join(OUT, "mapped.json")))
solo_ids = set()
for m in masters:
    if m["n_platforms"] == 1:
        solo_ids.add(str(m["matches"][m["platforms"][0]]["source_id"]))
solo = [it for it in items if str(it["source_id"]) in solo_ids]

blocks = defaultdict(list)
for it in solo:
    blocks[(it["qty_ml_or_g"], it["pack_count"])].append(it)

cands = []
for key, grp in blocks.items():
    for i in range(len(grp)):
        for j in range(i + 1, len(grp)):
            a, b = grp[i], grp[j]
            if a["platform"] == b["platform"]:
                continue
            if zero_sig(a["norm_name"]) != zero_sig(b["norm_name"]):
                continue                                   # don't pair zero with regular
            sim = SequenceMatcher(None, a["norm_name"], b["norm_name"]).ratio()
            ba, bb = a.get("norm_brand"), b.get("norm_brand")
            if sim >= 0.55 and (ba != bb):                 # look-alike but brands differ/missing
                cands.append((round(sim, 2), a["platform"], ba, a["norm_name"],
                              b["platform"], bb, b["norm_name"]))
cands.sort(reverse=True)

with open(os.path.join(OUT, "recall_candidates.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name_sim", "plat_a", "brand_a", "name_a", "plat_b", "brand_b", "name_b"])
    w.writerows(cands)

# aggregate brand-pair signals (the alias fixes to make)
pairs = Counter()
for sim, pa, ba, na, pb, bb, nb in cands:
    pairs[(str(ba), str(bb))] += 1
print(f"\n### {TARGET}: {len(cands)} recall candidates ###")
for (ba, bb), n in pairs.most_common(12):
    print(f"  {n:2}×  '{ba}'  ~  '{bb}'")

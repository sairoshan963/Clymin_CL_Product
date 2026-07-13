#!/usr/bin/env python3
"""
Garuda · Human Review Queue (auto-generated OUTPUT).
The ONE place a human checks after every pipeline run: consolidates every held /
uncertain match across ALL subcategories into a single prioritized list — the cases
AI couldn't be sure of. Each row has everything needed to decide in seconds (names,
prices, images, links) + a blank human_decision column.

Runs ONCE over all subcategories.  Out: garuda-intel/HUMAN_REVIEW.csv
"""
import json, os, csv
import subcategories as SC

def categorize(reason):
    r = (reason or "").lower()
    if "price" in r or "disagree" in r or "₹" in r:
        return 1, "PRICE-GAP — same product? confirm real discount vs size/pack mix-up"
    if "not ai-certified" in r or "safe default" in r or "held back" in r:
        return 2, "UNSURE — AI couldn't confirm; quick SAME / DIFFERENT"
    return 3, "LIKELY DIFFERENT — confirm we should keep it out"

rows = []
for sub in SC.CONFIG:
    OUT = SC.out_dir(sub)
    nr = os.path.join(OUT, "needs_review.csv")
    if not os.path.exists(nr):
        continue
    for r in csv.DictReader(open(nr)):
        pr, cat = categorize(r.get("reason", ""))
        rows.append([pr, cat, sub, r["master_id"], r.get("display_name", ""),
                     r.get("blinkit", ""), r.get("instamart", ""), r.get("zepto", ""),
                     r.get("reason", ""), "",   # human_decision (blank)
                     r.get("blinkit_img", ""), r.get("instamart_img", ""), r.get("zepto_img", ""),
                     r.get("blinkit_link", ""), r.get("instamart_link", ""), r.get("zepto_link", "")])

rows.sort(key=lambda x: (x[0], x[2]))   # priority, then subcategory
path = os.path.join(SC.ROOT, "garuda-intel", "HUMAN_REVIEW.csv")
with open(path, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["priority", "what_to_check", "subcategory", "master_id", "product",
                "blinkit", "instamart", "zepto", "why_held", "human_decision(SAME/DIFF)",
                "blinkit_img", "instamart_img", "zepto_img", "blinkit_link", "instamart_link", "zepto_link"])
    w.writerows(rows)

from collections import Counter
c = Counter(x[1].split(" —")[0] for x in rows)
print(f"Human Review Queue: {len(rows)} items → garuda-intel/HUMAN_REVIEW.csv")
for k, n in sorted(c.items()):
    print(f"  {n:3}  {k}")

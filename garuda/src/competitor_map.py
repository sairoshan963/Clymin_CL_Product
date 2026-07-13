#!/usr/bin/env python3
"""
Garuda · Competitor mapping (P1 — Yash) — flavour-level competitor sets.
"Your product [this flavour, this size] competes with THESE brands."
Groups products by (flavour · size · sugar) within a subcategory; DIFFERENT brands in the
same group = competitors. Uses the Part-2 ID card (flavour/size/sugar) directly.

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/competitor_map.py
Out: garuda-intel/<subcat>/competitors.csv
"""
import json, os, csv
from collections import defaultdict
import subcategories as SC

sub = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
OUT = SC.out_dir(sub)
d = json.load(open(os.path.join(OUT, "normalized.json")))

# size-band: round to a tolerance so 745/750/755ml group together
def band(q):
    return round(q / 50) * 50 if q else None

# competitor group key = flavour + size-band + sugar (same "shelf slot")
groups = defaultdict(list)
for r in d:
    q = r.get("qty_ml_or_g")
    if not r.get("norm_brand") or not q:
        continue
    key = (r.get("flavour") or "regular", band(q), r.get("sugar") or "regular", r.get("pack_count") or 1)
    groups[key].append(r)

# cheapest product per brand within each group (the brand's "front-runner")
rows = []
for (flav, sz, sugar, pack), prods in groups.items():
    bybrand = defaultdict(list)
    for r in prods:
        bybrand[r["norm_brand"]].append(r)
    brands = sorted(bybrand)
    if len(brands) < 2:          # need 2+ brands to be a competitor set
        continue
    for b in brands:
        mine = min(bybrand[b], key=lambda r: r.get("price") or 9e9)
        competitors = []
        for ob in brands:
            if ob == b: continue
            c = min(bybrand[ob], key=lambda r: r.get("price") or 9e9)
            competitors.append(f"{ob} (₹{c.get('price')})")
        rows.append({
            "brand": b, "your_product": (mine.get("name") or "")[:46],
            "flavour": flav, "size": f"{sz}ml", "sugar": sugar, "pack": pack,
            "your_price": mine.get("price"),
            "n_competitors": len(competitors),
            "competitors": " · ".join(competitors),
        })

rows.sort(key=lambda r: (-r["n_competitors"], r["flavour"]))
cols = ["brand", "your_product", "flavour", "size", "sugar", "pack", "your_price", "n_competitors", "competitors"]
with open(os.path.join(OUT, "competitors.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

print(f"competitor map [{sub}]: {len(rows)} products with a competitor set  → competitors.csv\n")
print("--- sample: 'your product → competitors' ---")
for r in rows[:12]:
    print(f"  {r['brand']:<12} {r['flavour']:<8} {r['size']:>6} {r['sugar'][:4]:<4} ₹{str(r['your_price']):<4}"
          f"  → {r['competitors'][:60]}")

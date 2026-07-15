#!/usr/bin/env python3
"""
Garuda · COUNTS-BY-CATEGORY — one sheet: every category → its subcategories → per-platform product counts,
a per-category total, and a grand-total-per-platform row at the end.

Since raw==clean is proven by audit_raw_to_clean.py, these clean counts ARE the raw counts (how much data per
shelf per app). Regenerate whenever a category or raw data changes.
Writes garuda-intel/COUNTS_BY_CATEGORY.csv.  Run: python3 counts_by_category.py
"""
import json, os, csv
import subcategories as SC

ROOT = SC.ROOT
APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def n(p): return len(json.load(open(p))) if os.path.exists(p) else 0

rows = []; gbl = gin = gze = 0
for cat in cats:
    subs = sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat)
    cbl = cin = cze = 0
    for sub in subs:
        d = SC.out_dir(sub)
        bl = n(os.path.join(d, "blinkit_clean.json")); ins = n(os.path.join(d, "instamart_clean.json")); ze = n(os.path.join(d, "zepto_clean.json"))
        rows.append(dict(category=cat, subcategory=sub, blinkit=bl, instamart=ins, zepto=ze, total=bl + ins + ze))
        cbl += bl; cin += ins; cze += ze
    rows.append(dict(category=cat, subcategory="— category TOTAL —", blinkit=cbl, instamart=cin, zepto=cze, total=cbl + cin + cze))
    gbl += cbl; gin += cin; gze += cze
rows.append(dict(category="ALL CATEGORIES", subcategory="═ GRAND TOTAL (per platform) ═",
                 blinkit=gbl, instamart=gin, zepto=gze, total=gbl + gin + gze))

out = os.path.join(ROOT, "garuda-intel", "COUNTS_BY_CATEGORY.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["category", "subcategory", "blinkit", "instamart", "zepto", "total"])
    w.writeheader(); w.writerows(rows)

cur = None
for r in rows:
    if r["category"] != cur:
        cur = r["category"]; print(f"\n═══ {cur} ═══")
    star = "▶ " if "TOTAL" in r["subcategory"] else "  "
    print(f"{star}{r['subcategory'][:28]:28} BL={r['blinkit']:>5} IN={r['instamart']:>5} ZE={r['zepto']:>5} TOTAL={r['total']:>6}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}")

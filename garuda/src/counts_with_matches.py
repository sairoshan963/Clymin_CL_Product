#!/usr/bin/env python3
"""
Garuda · COUNTS + MATCHES — extends counts_by_category per category → subcategory → per-platform listing counts:
  matched → products MATCHED across apps (certified, double-verified = len of _shown_groups.json)
  unsure  → cross-app pairs HELD because the price gap across apps was too large to trust (flag "prices disagree")
  single  → products found on only ONE app (no counterpart to match to → explains a low `matched`)
Category-total + grand-total rows included.

Writes garuda-intel/COUNTS_WITH_MATCHES.csv.  Run: python3 counts_with_matches.py
"""
import json, os, csv
import subcategories as SC

ROOT = SC.ROOT
APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})

def n(p): return len(json.load(open(p))) if os.path.exists(p) else 0
def load(p): return json.load(open(p)) if os.path.exists(p) else []

rows = []; gbl = gin = gze = gm = gu = gs = 0
for cat in cats:
    subs = sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat)
    cbl = cin = cze = cm = cu = cs = 0
    for sub in subs:
        d = SC.out_dir(sub)
        bl = n(os.path.join(d, "blinkit_clean.json")); ins = n(os.path.join(d, "instamart_clean.json")); ze = n(os.path.join(d, "zepto_clean.json"))
        matched = n(os.path.join(d, "_shown_groups.json"))
        mapped = load(os.path.join(d, "mapped.json"))
        unsure = sum(1 for m in mapped if m.get("n_platforms", 0) >= 2 and "prices disagree" in (m.get("flag_reason") or ""))
        single = sum(1 for m in mapped if m.get("n_platforms", 0) == 1)
        rows.append(dict(category=cat, subcategory=sub, blinkit=bl, instamart=ins, zepto=ze,
                         total_listings=bl + ins + ze, matched=matched, unsure=unsure, single=single))
        cbl += bl; cin += ins; cze += ze; cm += matched; cu += unsure; cs += single
    rows.append(dict(category=cat, subcategory="— category TOTAL —", blinkit=cbl, instamart=cin, zepto=cze,
                     total_listings=cbl + cin + cze, matched=cm, unsure=cu, single=cs))
    gbl += cbl; gin += cin; gze += cze; gm += cm; gu += cu; gs += cs
rows.append(dict(category="ALL CATEGORIES", subcategory="═ GRAND TOTAL ═", blinkit=gbl, instamart=gin, zepto=gze,
                 total_listings=gbl + gin + gze, matched=gm, unsure=gu, single=gs))

out = os.path.join(ROOT, "garuda-intel", "COUNTS_WITH_MATCHES.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["category", "subcategory", "blinkit", "instamart", "zepto",
                                      "total_listings", "matched", "unsure", "single"])
    w.writeheader(); w.writerows(rows)

cur = None
for r in rows:
    if r["category"] != cur:
        cur = r["category"]; print(f"\n═══ {cur} ═══")
    star = "▶ " if "TOTAL" in r["subcategory"] else "  "
    print(f"{star}{r['subcategory'][:26]:26} BL={r['blinkit']:>5} IN={r['instamart']:>5} ZE={r['zepto']:>5} "
          f"total={r['total_listings']:>6} matched={r['matched']:>4} unsure={r['unsure']:>3} single={r['single']:>5}")
print(f"\n→ wrote {os.path.relpath(out, ROOT)}")

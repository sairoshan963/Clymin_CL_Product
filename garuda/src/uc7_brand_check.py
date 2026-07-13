#!/usr/bin/env python3
"""
UC7 drift ALARM (phantom-0 detector) — the ONE guard that keeps brand-drift from reaching the client.
Runs right AFTER brand-normalization, BEFORE UC7 is trusted.
Smell it catches: a BIG brand (many listings) that shows on only ONE app -> likely a naming twin still
hiding under a different spelling on the other apps (exactly how Coca-Cola showed IN=0/ZE=0 = a bug, not
real absence). It does NOT change any number — it just YELLS + lists suspects to route to the AI.
Soft warn, not a gate: some brands genuinely are single-app, so precision-first = flag for a look.
Threshold is DATA-DERIVED (90th percentile of listing counts, per category) — no magic number.
Run: GARUDA_CATEGORY=cold-drinks-juices python3 uc7_brand_check.py
"""
import json, os, csv
import subcategories as SC

CATEGORY = os.environ.get("GARUDA_CATEGORY", "cold-drinks-juices")
CATDIR = os.path.join(SC.ROOT, "garuda-intel", CATEGORY)
CSVP = os.path.join(CATDIR, "UC7_SHARE_OF_SHELF.csv")
if not os.path.exists(CSVP):
    raise SystemExit(f"[alarm] {CSVP} not found — run uc7_shelf.py first.")

rows = list(csv.DictReader(open(CSVP)))
def pctl(vals, p):
    if not vals: return 0
    s = sorted(vals); k = (len(s) - 1) * p / 100
    lo = int(k); hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)

# aggregate each brand ACROSS the whole category (a brand can sit in different subcats on different apps;
# the true phantom-0 smell = big brand missing from an app across EVERYTHING — like Coca-Cola was IN=0/ZE=0)
from collections import defaultdict
agg = defaultdict(lambda: {"blinkit":0,"instamart":0,"zepto":0})
for r in rows:
    if r["brand"] == "(unbranded/unknown)": continue
    for a in ("blinkit","instamart","zepto"): agg[r["brand"]][a] += int(r[f"{a}_skus"])

brand_tot = {b: sum(v.values()) for b, v in agg.items()}
THRESH = pctl(list(brand_tot.values()), 90)   # "big" = top-decile brand, adapts per category

suspects = []
for b, v in agg.items():
    present = sum(1 for a in ("blinkit","instamart","zepto") if v[a] > 0)
    tot = brand_tot[b]
    if present == 1 and tot >= THRESH:   # BIG brand, only ONE app across the whole category -> phantom-0 smell
        only_app = next(a for a in ("blinkit","instamart","zepto") if v[a] > 0)
        suspects.append({"brand": b, "total_skus": tot, "only_on": only_app,
                         "reason": f"{tot} listings but only on {only_app} across the whole category — check for a naming twin"})

suspects.sort(key=lambda x: -x["total_skus"])
with open(os.path.join(CATDIR, "_brand_drift_flags.json"), "w") as f:
    json.dump(suspects, f, indent=2, ensure_ascii=False)

print(f"[{CATEGORY}] 🔔 drift alarm: threshold={THRESH:.0f} listings · {len(suspects)} suspect(s) to eyeball/route-to-AI")
for s in suspects[:12]:
    print(f"    ⚠️  {s['brand'][:22]:24} {s['total_skus']:>3} listings, only on {s['only_on']}")
if not suspects:
    print("    ✅ no phantom-0 smell — no big brand hiding on a single app.")

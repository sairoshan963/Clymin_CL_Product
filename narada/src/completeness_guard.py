#!/usr/bin/env python3
"""
Narada · Completeness Guard (detect & report only)
Re-checks EMPTY fields: for each field, compares fill-rate across platforms.
A field that's ~0% on one platform but populated on others = a red flag for an
EXTRACTION GAP (a field that exists in the raw but we didn't pull) — exactly the
class of bug that hid Blinkit's brand_name. Reports; a human/agent verifies vs raw.
Runs as cheap code. Grow the checked-field list as needed.
"""
import json, os

import subcategories as SC
ROOT = SC.ROOT
TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)

FIELDS = ["name", "brand", "pack_text", "price", "mrp", "in_stock", "image_url"]
PLATFORMS = ["blinkit", "instamart", "zepto"]

fill = {}   # platform -> field -> pct filled
counts = {}
for p in PLATFORMS:
    path = os.path.join(OUT, f"{p}_clean.json")
    if not os.path.exists(path):
        continue
    rows = json.load(open(path))
    counts[p] = len(rows)
    fill[p] = {}
    for f in FIELDS:
        filled = sum(1 for r in rows if r.get(f) not in (None, "", False) or (f == "in_stock" and r.get(f) is not None))
        fill[p][f] = round(filled / len(rows) * 100) if rows else 0

print("="*70)
print(f"NARADA · COMPLETENESS GUARD — {TARGET}")
print("="*70)
print(f"{'field':<12}" + "".join(f"{p[:9]:>11}" for p in PLATFORMS))
for f in FIELDS:
    print(f"{f:<12}" + "".join(f"{str(fill.get(p,{}).get(f,'-'))+'%':>11}" for p in PLATFORMS))

# flag: a field ~0% on one platform but >50% on another = likely extraction gap
flags = []
for f in FIELDS:
    vals = {p: fill[p][f] for p in fill}
    if not vals:
        continue
    lo = min(vals.values()); hi = max(vals.values())
    if lo <= 5 and hi >= 50:
        low_plats = [p for p, v in vals.items() if v <= 5]
        flags.append((f, low_plats, hi))

print("\n" + "-"*70)
if flags:
    print("🚩 POSSIBLE EXTRACTION GAPS (field empty on one platform, present on others):")
    for f, lp, hi in flags:
        print(f"   - '{f}' is ~0% on {lp} but {hi}% elsewhere → CHECK the raw data:")
        print(f"       likely the field EXISTS in raw but the extractor doesn't pull it (see MAP-006).")
    print("\n(Guard reports only — verify against raw, fix the extractor, add a regression check.)")
else:
    print("✅ No cross-platform fill anomalies — no obvious extraction gaps.")
    print("   (Fields legitimately empty on ALL platforms, or filled everywhere, are not flagged.)")

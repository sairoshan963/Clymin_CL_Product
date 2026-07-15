#!/usr/bin/env python3
"""
Regression guard: no CLY id may cover more than one distinct product name.
(The over-merge bug: empty `variant` let different products share one CLY.)
Exits non-zero if any over-merge reappears. Run after any mapping/id change.
"""
import json, glob, re, sys
from collections import defaultdict

def core(nm):
    return re.sub(r"\s+", " ", re.sub(r"\s*·.*$", "", (nm or "").lower())).strip()

cly = defaultdict(set)
for mf in glob.glob("garuda-intel/*/*/mapped.json"):
    for m in json.load(open(mf)):
        cly[m["master_id"]].add(core(m.get("display_name")))

bad = {c: v for c, v in cly.items() if len(v) > 1}
if bad:
    print(f"❌ OVER-MERGE regression: {len(bad)} CLY ids cover >1 distinct product")
    for c, v in list(bad.items())[:10]:
        print(f"   {c}: {sorted(v)}")
    sys.exit(1)
print(f"✅ no over-merge — {len(cly)} CLY ids, each one distinct product")

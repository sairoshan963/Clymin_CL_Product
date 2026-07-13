#!/usr/bin/env python3
"""
Garuda · VERIFY stage — part 1 of 3: PREP the judge queue.
For a subcategory, extract every cross-platform master (2+ apps) as a numbered
evidence block the AI-judge reads. Writes:
  <scratch>/judge_<subcat>.txt   — human/agent-readable numbered pairs (paste into the judge)
  <scratch>/judge_map_<subcat>.json — {index: master_id}  (so verdicts map back to masters)

The AI-judge (agents/match-judge-agent.md) reads ONLY this evidence — no bias from ids/confidence.
Run:  GARUDA_SUBCAT=soft-drinks python3 judge_prep.py <scratch_dir>
"""
import json, os, sys
import subcategories as SC

SUB, C = SC.cfg()
OUT = SC.out_dir(SUB)
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else OUT

# index raw clean records → full evidence (pack/mrp/price) per (platform, source_id)
idx = {}
for p in ("blinkit", "instamart", "zepto"):
    f = os.path.join(OUT, f"{p}_clean.json")
    if os.path.exists(f):
        for r in json.load(open(f)):
            idx[(p, str(r["source_id"]))] = r

masters = [m for m in json.load(open(os.path.join(OUT, "mapped.json"))) if m["n_platforms"] >= 2]

lines, mp = [], {}
for i, m in enumerate(masters, 1):
    mp[str(i)] = m["master_id"]
    sides = []
    for p, e in m["matches"].items():
        r = idx.get((p, str(e["source_id"])), {})
        sides.append((p, r.get("name") or e.get("name"), r.get("pack_text") or r.get("net_weight_g"),
                      e.get("mrp") or r.get("mrp"), e.get("price")))
    for e in m.get("extras", []):
        r = idx.get((e["platform"], str(e["source_id"])), {})
        sides.append((e["platform"], r.get("name"), r.get("pack_text") or r.get("net_weight_g"),
                      r.get("mrp"), r.get("price")))
    parts = " | ".join(f'{p}="{n}" {pk}, MRP {mr}, ₹{pr}' for p, n, pk, mr, pr in sides)
    lines.append(f"PAIR {i}: {parts}")

os.makedirs(SCRATCH, exist_ok=True)
open(os.path.join(SCRATCH, f"judge_{SUB}.txt"), "w").write("\n".join(lines))
json.dump(mp, open(os.path.join(SCRATCH, f"judge_map_{SUB}.json"), "w"))
print(f"{SUB}: {len(masters)} pairs → judge_{SUB}.txt")

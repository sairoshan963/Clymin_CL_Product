#!/usr/bin/env python3
"""
Garuda · VERIFY stage — SPLIT prep (Option 2).
The judge no longer just accepts/rejects a cluster — for the HELD (over-merged) clusters
it SPLITS them into same-product sub-groups, recovering the real matches trapped inside.

This prep dumps ONLY the held clusters (those NOT already both-judge-SAME), with each
member listing given a local label (a, b, c…) so the judge can group them.
Writes:
  <scratch>/split_<subcat>.txt        — numbered clusters, each item labelled a/b/c…
  <scratch>/splitmap_<subcat>.json    — {cluster_idx: {label: [platform, source_id]}}
Run:  GARUDA_SUBCAT=energy-drinks python3 judge_prep_split.py <scratch>
"""
import json, os, sys, string
import subcategories as SC

SUB, _ = SC.cfg()
OUT = SC.out_dir(SUB)
SCRATCH = sys.argv[1] if len(sys.argv) > 1 else OUT

idx = {}
for p in ("blinkit", "instamart", "zepto"):
    f = os.path.join(OUT, f"{p}_clean.json")
    if os.path.exists(f):
        for r in json.load(open(f)):
            idx[(p, str(r["source_id"]))] = r

masters = [m for m in json.load(open(os.path.join(OUT, "mapped.json"))) if m["n_platforms"] >= 2]
cert = set(json.load(open(os.path.join(OUT, "_judge_certified.json")))) if os.path.exists(os.path.join(OUT, "_judge_certified.json")) else set()
held = [m for m in masters if m["master_id"] not in cert]

lines, mp = [], {}
c = 0
for m in held:
    items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
    items += [(e["platform"], str(e["source_id"])) for e in m.get("extras", [])]
    if len(items) < 2:
        continue
    c += 1
    mp[str(c)] = {}
    lines.append(f"CLUSTER {c}:")
    for k, (p, sid) in enumerate(items):
        lab = string.ascii_lowercase[k] if k < 26 else f"z{k}"
        mp[str(c)][lab] = [p, sid]
        r = idx.get((p, sid), {})
        lines.append(f'  {lab}) {p} "{r.get("name","")}" | {r.get("pack_text") or r.get("net_weight_g")} | MRP {r.get("mrp")} | ₹{r.get("price")}')
    lines.append("")

os.makedirs(SCRATCH, exist_ok=True)
open(os.path.join(SCRATCH, f"split_{SUB}.txt"), "w").write("\n".join(lines))
json.dump(mp, open(os.path.join(SCRATCH, f"splitmap_{SUB}.json"), "w"))
items_total = sum(len(v) for v in mp.values())
print(f"{SUB}: held clusters={c}, items={items_total}")

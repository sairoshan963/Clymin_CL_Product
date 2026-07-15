#!/usr/bin/env python3
"""
Garuda · Accuracy scoreboard (ALL subcategories) — the steering wheel.
Grades Garuda against every ground-truth answer key that exists, aggregates, and
checks the ACCEPTANCE BAR:  PRECISION (shown) >= 99%  ·  RECALL >= 70%.
Run: python3 garuda/tests/score_all.py
"""
import json, os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import subcategories as SC

HERE = os.path.dirname(__file__)
P_BAR, R_BAR = 99.0, 70.0

def score(sub):
    gt_path = os.path.join(HERE, f"ground_truth_{sub.replace('-','_')}.json")
    if not os.path.exists(gt_path):
        return None
    OUT = SC.out_dir(sub)
    gt = json.load(open(gt_path))
    masters = json.load(open(os.path.join(OUT, "mapped.json")))
    # PRECISION-ON-SHOWN: two items are "engine says same" only if they're in the same
    # CERTIFIED master (what we actually show). Held/uncertain clusters are NOT counted as
    # a match (we withheld them) — a held true-match becomes a RECALL miss, not a precision hit.
    # CERTIFIED = what we ACTUALLY SHOW = _shown_groups.json (current judge-split + recall pipeline), NOT the
    # stale verified.csv (old ai_verify pipeline, which under-counted → fake-low recall). Fix 2026-07-14.
    sgp = os.path.join(OUT, "_shown_groups.json")
    shown = json.load(open(sgp)) if os.path.exists(sgp) else []
    cluster = {}
    present = set()   # every item that was extracted (exists in any master) — for skip
    for m in masters:
        for p, e in m["matches"].items():
            present.add((p, str(e["source_id"])))
        for e in m.get("extras", []):
            present.add((e["platform"], str(e["source_id"])))
    for gi, grp in enumerate(shown):
        for p, sid in grp:
            cluster[(p, str(sid))] = f"g{gi}"
    TP = FP = FN = TN = skip = 0
    for pr in gt["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"]))
        b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in present or b not in present:
            skip += 1; continue
        es = (a in cluster and b in cluster and cluster[a] == cluster[b]); truth = pr["same"]
        if truth and es: TP += 1
        elif truth and not es: FN += 1
        elif not truth and es: FP += 1
        else: TN += 1
    return {"TP": TP, "FP": FP, "FN": FN, "TN": TN, "skip": skip,
            "prec": (TP / (TP + FP) * 100) if (TP + FP) else None,
            "rec": (TP / (TP + FN) * 100) if (TP + FN) else None}

print("=" * 72)
print("GARUDA · ACCURACY SCOREBOARD   (bar: precision ≥99% · recall ≥70%)")
print("=" * 72)
tot = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
have = 0
for sub in SC.CONFIG:
    s = score(sub)
    if s is None:
        print(f"  {sub:22}  — no gold set yet")
        continue
    have += 1
    for k in tot: tot[k] += s[k]
    pr = f"{s['prec']:.0f}%" if s['prec'] is not None else "—"
    rc = f"{s['rec']:.0f}%" if s['rec'] is not None else "—"
    flag = "✅" if (s['prec'] is None or s['prec'] >= P_BAR) and (s['rec'] is None or s['rec'] >= R_BAR) else "⚠️"
    print(f"  {sub:22}  precision {pr:>4}  recall {rc:>4}  (n={s['TP']+s['FP']+s['FN']+s['TN']})  {flag}")

print("-" * 72)
if have:
    P = tot["TP"] / (tot["TP"] + tot["FP"]) * 100 if (tot["TP"] + tot["FP"]) else 100
    R = tot["TP"] / (tot["TP"] + tot["FN"]) * 100 if (tot["TP"] + tot["FN"]) else 100
    n = sum(tot.values())
    print(f"  OVERALL   precision {P:.1f}%   recall {R:.1f}%   ({n} labeled pairs, {have}/{len(SC.CONFIG)} subcats)")
    ok = P >= P_BAR and R >= R_BAR
    print(f"  {'✅ MEETS THE BAR — shippable' if ok else '⚠️ below bar — see flags above'}"
          f"   [precision {'≥' if P>=P_BAR else '<'}99%, recall {'≥' if R>=R_BAR else '<'}70%]")
else:
    print("  No gold sets labeled yet. Fill garuda-intel/_goldset/*.csv → build_goldset.py convert")
print("=" * 72)

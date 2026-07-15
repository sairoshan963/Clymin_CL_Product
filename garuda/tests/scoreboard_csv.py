#!/usr/bin/env python3
"""
Garuda · SCOREBOARD → CSV + recall-miss diagnosis.
Writes garuda-intel/SCOREBOARD.csv (per subcategory: precision, recall, TP/FP/FN, n) and, for every recall MISS
(a truly-same pair the engine didn't show as one certified match), diagnoses WHY:
  held-not-certified → the pair IS grouped in a master, but the master wasn't certified (held: price-gap / judge)
  rule-didnt-group   → the two items landed in DIFFERENT masters (the matcher never put them together)
Prints a per-subcat reason tally so we can see what's dragging recall down.
Run: python3 garuda/tests/scoreboard_csv.py
"""
import json, os, csv, sys
from collections import Counter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import subcategories as SC

HERE = os.path.dirname(__file__)
P_BAR, R_BAR = 99.0, 70.0

def analyze(sub):
    gt_path = os.path.join(HERE, f"ground_truth_{sub.replace('-','_')}.json")
    if not os.path.exists(gt_path): return None
    OUT = SC.out_dir(sub)
    gt = json.load(open(gt_path))
    masters = json.load(open(os.path.join(OUT, "mapped.json")))
    # CERTIFIED = what we ACTUALLY SHOW = _shown_groups.json (the current judge-split + recall pipeline),
    # NOT the stale verified.csv (old ai_verify pipeline). Two items are "engine says same" iff they sit in
    # the SAME shown group. (Fix 2026-07-14 — verified.csv under-counted shown matches → fake-low recall.)
    sgp = os.path.join(OUT, "_shown_groups.json")
    shown = json.load(open(sgp)) if os.path.exists(sgp) else []
    item_master, cluster, present = {}, {}, set()
    for m in masters:
        items = [(p, str(e["source_id"])) for p, e in m["matches"].items()] + \
                [(e["platform"], str(e["source_id"])) for e in m.get("extras", [])]
        for it in items:
            present.add(it); item_master[it] = m["master_id"]
    for gi, grp in enumerate(shown):
        for p, sid in grp:
            cluster[(p, str(sid))] = f"g{gi}"
    TP = FP = FN = TN = 0; misses = []
    for pr in gt["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"]))
        b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in present or b not in present: continue
        es = (a in cluster and b in cluster and cluster[a] == cluster[b]); truth = pr["same"]
        if truth and es: TP += 1
        elif truth and not es:
            FN += 1
            if item_master.get(a) == item_master.get(b):     # rule DID group them into one master
                if a in cluster and b in cluster:
                    reason = "split-in-verify"               # both shown, but verify split into different groups
                else:
                    reason = "held-not-shown"                # master held / not shown (price-gap or judge)
            else:
                reason = "rule-didnt-group"                  # matcher never put them together
            misses.append((a, b, reason))
        elif not truth and es: FP += 1
        else: TN += 1
    prec = (TP / (TP + FP) * 100) if (TP + FP) else None
    rec = (TP / (TP + FN) * 100) if (TP + FN) else None
    return dict(TP=TP, FP=FP, FN=FN, TN=TN, prec=prec, rec=rec, misses=misses)

rows = []
miss_reasons = Counter()
tot = Counter()
print(f"{'subcategory':24} {'prec':>5} {'recall':>7} {'TP':>3} {'FP':>3} {'FN':>3}  recall-miss reasons")
print("-" * 84)
for sub, v in SC.CONFIG.items():
    s = analyze(sub)
    if s is None:
        rows.append(dict(category=v.get("category", ""), subcategory=sub, precision="", recall="",
                         TP="", FP="", FN="", n="", gold_set="no", status="no gold set"))
        continue
    for k in ("TP", "FP", "FN", "TN"): tot[k] += s[k]
    rc = Counter(r for _, _, r in s["misses"]); miss_reasons.update(rc)
    prec = f"{s['prec']:.0f}%" if s['prec'] is not None else "—"
    rec = f"{s['rec']:.0f}%" if s['rec'] is not None else "—"
    n = s["TP"] + s["FP"] + s["FN"] + s["TN"]
    status = "✅" if (s['prec'] is None or s['prec'] >= P_BAR) and (s['rec'] is None or s['rec'] >= R_BAR) else "⚠️ below bar"
    rows.append(dict(category=v.get("category", ""), subcategory=sub, precision=prec, recall=rec,
                     TP=s["TP"], FP=s["FP"], FN=s["FN"], n=n, gold_set="yes", status=status))
    rtxt = " · ".join(f"{k}={c}" for k, c in rc.items()) if rc else "—"
    print(f"{sub:24} {prec:>5} {rec:>7} {s['TP']:>3} {s['FP']:>3} {s['FN']:>3}  {rtxt}")

P = tot["TP"] / (tot["TP"] + tot["FP"]) * 100 if (tot["TP"] + tot["FP"]) else 100
R = tot["TP"] / (tot["TP"] + tot["FN"]) * 100 if (tot["TP"] + tot["FN"]) else 100
rows.append(dict(category="OVERALL", subcategory="(measured subcats)", precision=f"{P:.1f}%", recall=f"{R:.1f}%",
                 TP=tot["TP"], FP=tot["FP"], FN=tot["FN"], n=sum(tot.values()), gold_set="", status=""))
out = os.path.join(SC.ROOT, "garuda-intel", "SCOREBOARD.csv")
FIELDS = ["category", "subcategory", "precision", "recall", "TP", "FP", "FN", "n", "gold_set", "status"]
LEGEND = [
    ["LEGEND — how to read this scoreboard (matching = 'are these 2 listings the same product?')"],
    ["TP = True Positive", "engine said SAME and they ARE same  → correct match ✅"],
    ["FP = False Positive", "engine said SAME but they are DIFFERENT  → wrong match ❌ (hurts precision)"],
    ["FN = False Negative", "engine said NOT same but they ARE same  → missed match ❌ (hurts recall)"],
    ["TN = True Negative", "engine said NOT same and they are different  → correct reject ✅ (not shown here)"],
    ["Precision = TP / (TP + FP)", "of the matches we SHOWED — how many were correct"],
    ["Recall = TP / (TP + FN)", "of ALL the real matches — how many the engine CAUGHT"],
    ["n = TP + FP + FN + TN", "total labelled pairs scored for that subcategory"],
    ["bar", "precision >= 99%  ·  recall >= 70%"],
    [],
]
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    for lr in LEGEND: w.writerow(lr)
    w.writerow(FIELDS)
    for r in rows: w.writerow([r.get(k, "") for k in FIELDS])
print("-" * 84)
print(f"OVERALL  precision {P:.1f}%  recall {R:.1f}%   (measured on {sum(1 for r in rows if r['gold_set']=='yes')} subcats — cold-drinks only)")
print(f"WHY RECALL DROPS (all misses): {dict(miss_reasons)}")
print(f"→ wrote {os.path.relpath(out, SC.ROOT)}")

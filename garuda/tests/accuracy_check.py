#!/usr/bin/env python3
"""
Garuda · Accuracy Check (precision + recall) — measures the engine vs a human
ground-truth "answer key". Counts BOTH rule matches AND AI recoveries as "engine
says same". Reports PRECISION (of pairs engine calls same, % truly same) and
RECALL (of truly-same pairs, % the engine caught). Run AFTER pipeline + ai_recover.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import subcategories as SC

TARGET, _C = SC.cfg()
OUT = SC.out_dir(TARGET)
GT = os.path.join(os.path.dirname(__file__), f"ground_truth_{TARGET.replace('-','_')}.json")
if not os.path.exists(GT):
    print(f"No ground-truth for {TARGET} yet ({GT})"); sys.exit(0)

gt = json.load(open(GT))
masters = json.load(open(os.path.join(OUT, "mapped.json")))
recovered = []
rp = os.path.join(OUT, "recovered_pairs.json")
if os.path.exists(rp):
    recovered = json.load(open(rp))

# cluster map: (platform, source_id) -> cluster key. Same cluster = engine says "same product".
cluster = {}
for m in masters:
    key = ("m", m["master_id"])
    for p, e in m["matches"].items():
        cluster[(p, str(e["source_id"]))] = key
    for e in m.get("extras", []):
        cluster[(e["platform"], str(e["source_id"]))] = key
for i, grp in enumerate(recovered):            # recoveries override into a shared cluster
    for p, s in grp:
        cluster[(p, str(s))] = ("r", i)

def engine_same(a, b):
    ca, cb = cluster.get(a), cluster.get(b)
    return ca is not None and ca == cb

TP = FP = FN = TN = 0
notfound = []
print("="*72)
print(f"GARUDA · ACCURACY (precision+recall) — {TARGET} ({len(gt['pairs'])} labeled pairs)")
print("="*72)
for pr in gt["pairs"]:
    a = (pr["a"]["platform"], str(pr["a"]["source_id"]))
    b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
    if a not in cluster or b not in cluster:
        notfound.append(pr["note"]); continue
    es = engine_same(a, b); truth = pr["same"]
    if truth and es: TP += 1
    elif truth and not es: FN += 1; print(f"  ❌ MISSED  | {pr['note']}")
    elif not truth and es: FP += 1; print(f"  ❌ WRONG   | {pr['note']}")
    else: TN += 1
prec = round(TP/(TP+FP)*100, 1) if (TP+FP) else 100.0
rec  = round(TP/(TP+FN)*100, 1) if (TP+FN) else 100.0
graded = TP+FP+FN+TN
acc = round((TP+TN)/graded*100, 1) if graded else 0
print("-"*72)
print(f"graded pairs: {graded}   (same={TP+FN}, different={FP+TN})")
print(f"PRECISION (engine 'same' that are truly same): {prec}%   [wrong matches FP={FP}]")
print(f"RECALL    (truly-same pairs the engine caught): {rec}%   [missed FN={FN}]")
print(f"overall accuracy: {acc}%   (TP={TP} TN={TN} FP={FP} FN={FN})")
if notfound: print(f"not found (fix GT ids): {len(notfound)}")
print("\nRead: PRECISION = 'is what I show correct' · RECALL = 'did I catch all matches'")

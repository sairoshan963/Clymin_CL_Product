#!/usr/bin/env python3
"""
Narada · score the SPLIT result (_shown_groups.json) vs answer keys.
A shown group = a set of listings the engine claims are the same product.
Two products are predicted-same iff they sit in the same shown group.
Run: python3 score_split.py
"""
import json, os, csv
import subcategories as SC

SUBS = ["soft-drinks","energy-drinks","fruit-juices","cold-coffee-iced-tea","soda-mixers",
        "hydration-drinks","water-ice-cubes","mango-drinks","coconut-water","instant-drink-mixes","plant-milk"]
HERE = os.path.dirname(__file__)

def score(sub):
    gt = os.path.join(HERE, "..", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    sg = os.path.join(SC.out_dir(sub), "_shown_groups.json")
    if not os.path.exists(gt): return None
    groups = json.load(open(sg)) if os.path.exists(sg) else []
    cl, pres = {}, set()
    for gi, grp in enumerate(groups):
        for p, sid in grp:
            cl[(p, str(sid))] = gi; pres.add((p, str(sid)))
    TP = FP = FN = 0
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in pres or b not in pres: continue
        es = (a in cl and b in cl and cl[a] == cl[b])
        if pr["same"] and es: TP += 1
        elif pr["same"]: FN += 1
        elif es: FP += 1
    return {"P": round(TP/(TP+FP)*100) if TP+FP else None,
            "R": round(TP/(TP+FN)*100) if TP+FN else None,
            "shown": len(groups), "TP": TP, "FP": FP, "FN": FN}

T = F = N = 0
print("NARADA · SPLIT (judge groups blobs) vs answer keys")
print("-"*60)
for s in SUBS:
    r = score(s)
    if not r:
        print(f"  {s:22} —"); continue
    T += r["TP"]; F += r["FP"]; N += r["FN"]
    tag = "100% precision ✓" if r["P"] == 100 else ""
    print(f"  {s:22} P {str(r['P'])+'%':>5}  R {str(r['R'])+'%':>5}  groups {r['shown']:>3}  {tag}")
oP = round(T/(T+F)*100) if T+F else 0
oR = round(T/(T+N)*100) if T+N else 0
print("-"*60)
print(f"  {'OVERALL':22} P {str(oP)+'%':>5}  R {str(oR)+'%':>5}   (TP {T} · FP {F} · FN {N})")

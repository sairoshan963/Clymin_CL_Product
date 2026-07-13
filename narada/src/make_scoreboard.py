#!/usr/bin/env python3
"""
Narada · Part 5 — SCOREBOARD (saves the score to a file).
Grades each subcategory's SHOWN matches (verified.csv) against its answer key, saves
precision/recall per subcategory + overall to narada-intel/SCOREBOARD.csv (+ prints it).
Robust: skips subcategories with no data / no answer key (no crash).

Run: python3 narada/src/make_scoreboard.py
"""
import json, os, csv, datetime
import subcategories as SC

ROOT = SC.ROOT
HERE = os.path.dirname(__file__)

def score(sub):
    gt = os.path.join(HERE, "..", "tests", f"ground_truth_{sub.replace('-','_')}.json")
    mp = os.path.join(SC.out_dir(sub), "mapped.json")
    vp = os.path.join(SC.out_dir(sub), "verified.csv")
    if not (os.path.exists(gt) and os.path.exists(mp)):
        return None
    masters = json.load(open(mp))
    cert = {r["master_id"] for r in csv.DictReader(open(vp))} if os.path.exists(vp) else set()
    cl, pres = {}, set()
    for m in masters:
        for p, e in m["matches"].items():
            pres.add((p, str(e["source_id"])))
            if m["master_id"] in cert: cl[(p, str(e["source_id"]))] = m["master_id"]
        for e in m.get("extras", []):
            pres.add((e["platform"], str(e["source_id"])))
            if m["master_id"] in cert: cl[(e["platform"], str(e["source_id"]))] = m["master_id"]
    TP = FP = FN = 0
    for pr in json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in pres or b not in pres: continue
        es = (a in cl and b in cl and cl[a] == cl[b])
        if pr["same"] and es: TP += 1
        elif pr["same"]: FN += 1
        elif es: FP += 1
    shown = len(cert)
    return {
        "precision": round(TP / (TP + FP) * 100) if (TP + FP) else None,
        "recall": round(TP / (TP + FN) * 100) if (TP + FN) else None,
        "matches_shown": shown, "TP": TP, "FP": FP, "FN": FN,
    }

rows = []
T = F = N = 0
for sub in SC.CONFIG:
    s = score(sub)
    if not s:
        rows.append({"subcategory": sub, "precision": "—", "recall": "—", "matches_shown": 0, "note": "no data/answer-key"})
        continue
    T += s["TP"]; F += s["FP"]; N += s["FN"]
    rows.append({"subcategory": sub,
                 "precision": f"{s['precision']}%" if s["precision"] is not None else "—",
                 "recall": f"{s['recall']}%" if s["recall"] is not None else "—",
                 "matches_shown": s["matches_shown"],
                 "note": ("100% precision ✓" if s["precision"] == 100 else "")})

oP = round(T / (T + F) * 100) if (T + F) else 0
oR = round(T / (T + N) * 100) if (T + N) else 0
today = datetime.date.today().isoformat()
rows.append({"subcategory": "OVERALL", "precision": f"{oP}%", "recall": f"{oR}%",
             "matches_shown": sum(r["matches_shown"] for r in rows), "note": f"precision-first · {today}"})

out = os.path.join(ROOT, "narada-intel", "SCOREBOARD.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["subcategory", "precision", "recall", "matches_shown", "note"])
    w.writeheader(); w.writerows(rows)

print(f"NARADA · SCOREBOARD  (saved → narada-intel/SCOREBOARD.csv)  {today}")
print("-" * 60)
for r in rows:
    print(f"  {r['subcategory']:22} P {str(r['precision']):>5}  R {str(r['recall']):>5}  shown {r['matches_shown']:>3}  {r['note']}")

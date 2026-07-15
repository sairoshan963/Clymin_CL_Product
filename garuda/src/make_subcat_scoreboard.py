#!/usr/bin/env python3
"""
Garuda · PER-SUBCATEGORY SCOREBOARD — one row per subcategory with the Stage-4 counts + accuracy.
Columns: listings per app + total · matched · unsure · other_held · single · precision · recall (where a gold set exists).
Writes garuda-intel/SUBCATEGORY_SCOREBOARD.csv (with a legend on top). Run: python3 make_subcat_scoreboard.py
"""
import json, os, csv
import subcategories as SC

HERE = os.path.dirname(__file__)
GT_DIR = os.path.join(HERE, "..", "tests")
APPS = ("blinkit", "instamart", "zepto")
cats = sorted({v.get("category") for v in SC.CONFIG.values() if v.get("category")})
def load(p): return json.load(open(p)) if os.path.exists(p) else []
def n(p): d = load(p); return len(d) if isinstance(d, list) else 0

def accuracy(sub, d):
    """precision/recall vs the human gold set (if one exists), measured against _shown_groups."""
    gt = os.path.join(GT_DIR, f"ground_truth_{sub.replace('-','_')}.json")
    if not os.path.exists(gt): return ("", "")
    masters = load(os.path.join(d, "mapped.json"))
    present = set()
    for m in masters:
        for p, e in m["matches"].items(): present.add((p, str(e["source_id"])))
        for e in m.get("extras", []): present.add((e["platform"], str(e["source_id"])))
    cluster = {}
    for gi, g in enumerate(load(os.path.join(d, "_shown_groups.json"))):
        for p, sid in g: cluster[(p, str(sid))] = gi
    TP = FP = FN = 0
    for pr in load(gt).get("pairs", []) if isinstance(load(gt), dict) else json.load(open(gt))["pairs"]:
        a = (pr["a"]["platform"], str(pr["a"]["source_id"])); b = (pr["b"]["platform"], str(pr["b"]["source_id"]))
        if a not in present or b not in present: continue
        es = a in cluster and b in cluster and cluster[a] == cluster[b]
        if pr["same"] and es: TP += 1
        elif pr["same"] and not es: FN += 1
        elif not pr["same"] and es: FP += 1
    prec = f"{TP/(TP+FP)*100:.0f}%" if (TP + FP) else ""
    rec = f"{TP/(TP+FN)*100:.0f}%" if (TP + FN) else ""
    return (prec, rec)

rows = []
for cat in cats:
    for sub in sorted(s for s, v in SC.CONFIG.items() if v.get("category") == cat):
        d = SC.out_dir(sub)
        bl, ins, ze = (n(os.path.join(d, f"{a}_clean.json")) for a in APPS)
        total = bl + ins + ze
        if total == 0: continue
        masters = load(os.path.join(d, "mapped.json"))
        shown = set()
        for g in load(os.path.join(d, "_shown_groups.json")):
            for p, sid in g: shown.add((p, str(sid)))
        matched = n(os.path.join(d, "_shown_groups.json"))
        unsure = other = single = 0
        for m in masters:
            items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
            if m.get("n_platforms", 0) == 1: single += 1
            elif all(it in shown for it in items): continue
            elif "prices disagree" in (m.get("flag_reason") or ""): unsure += 1
            else: other += 1
        prec, rec = accuracy(sub, d)
        rows.append(dict(category=cat, subcategory=sub, blinkit=bl, instamart=ins, zepto=ze, total=total,
                         matched=matched, unsure=unsure, other_held=other, single=single,
                         precision=prec, recall=rec, gold_set=("yes" if prec or rec else "no")))

out = os.path.join(SC.ROOT, "garuda-intel", "SUBCATEGORY_SCOREBOARD.csv")
FIELDS = ["category", "subcategory", "blinkit", "instamart", "zepto", "total",
          "matched", "unsure", "other_held", "single", "precision", "recall", "gold_set"]
LEGEND = [
    ["PER-SUBCATEGORY SCOREBOARD — Stage-4 counts + accuracy"],
    ["matched", "certified cross-app matches (products)"],
    ["unsure", "held on a big price gap"],
    ["other_held", "judge-held (over-merged / likely different)"],
    ["single", "on one app only (no cross-app twin)"],
    ["precision", "of matches shown, % correct (only where a gold set exists)"],
    ["recall", "of true matches, % caught (only where a gold set exists)"],
    [],
]
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    for lr in LEGEND: w.writerow(lr)
    w.writerow(FIELDS)
    for r in rows: w.writerow([r.get(k, "") for k in FIELDS])

print(f"{'category':20} {'subcategory':24} {'tot':>5} {'match':>5} {'unsure':>6} {'other':>5} {'single':>6} {'prec':>5} {'rec':>5}")
for r in rows:
    print(f"{r['category'][:20]:20} {r['subcategory'][:24]:24} {r['total']:>5} {r['matched']:>5} {r['unsure']:>6} {r['other_held']:>5} {r['single']:>6} {r['precision']:>5} {r['recall']:>5}")
tm = sum(r["matched"] for r in rows)
print(f"\n{len(rows)} subcategories · total matched = {tm} → {os.path.relpath(out, SC.ROOT)}")

#!/usr/bin/env python3
"""
Garuda · 3-CHECK RESULT CSV — how each held pair was resolved by the AI judges + picture + gold set.
Reads the judge/vision verdicts (scratch) + rebuilds the held pairs (same order) and writes
garuda-intel/HELD_3CHECK_RESULT.csv: one row per held pair with every check's verdict and the final outcome.
Run: python3 make_3check_csv.py
"""
import json, os, csv
import subcategories as SC

APPS = ("blinkit", "instamart", "zepto")
S = "/tmp/claude-1000/-home-roshan-Music-ClyminCI-product/63bb9905-4861-4eb8-9e45-5db4a83bb00c/scratchpad"
NEUTRAL = json.load(open(os.path.join(S, "held_judge_neutral.json")))
SKEPTIC = json.load(open(os.path.join(S, "held_judge_skeptic.json")))
VISION = json.load(open(os.path.join(S, "held_judge_vision.json"))) if os.path.exists(os.path.join(S, "held_judge_vision.json")) else {}
GOLD_PULLED = {"8": "gold set: Red Bull 6-pack vs 12-pack — different pack count"}
def load(p): return json.load(open(p)) if os.path.exists(p) else []

def outcome(i, nv, sv, vv, gold):
    if nv == "SAME" and sv == "SAME":
        if gold: return "split (gold-set override)"
        if vv == "SAME": return "recover→match"
        if vv in ("DIFFERENT", "UNSURE"): return "split (picture caught)"
        return "recover→match"
    if nv == "DIFFERENT" and sv == "DIFFERENT": return "split→single"
    return "hold (judges disagree/unsure)"

COLS = ["category", "subcategory", "bucket", "products", "apps",
        "judge_neutral", "judge_skeptic", "picture_check", "gold_set", "final_outcome", "note"]
from collections import Counter
allrows = []; idn = 0; nfiles = 0
for sub, v in SC.CONFIG.items():
    if not v.get("category"): continue
    d = SC.out_dir(sub)
    idx = {}
    for a in APPS:
        for r in load(os.path.join(d, f"{a}_clean.json")): idx[(a, str(r["source_id"]))] = r
    # pre-recovery shown set → id alignment with the verdict files
    bak = os.path.join(d, "_shown_groups.json.pre_recover2")
    src = bak if os.path.exists(bak) else os.path.join(d, "_shown_groups.json")
    shown = set()
    for g in load(src):
        for p, sid in g: shown.add((p, str(sid)))
    sub_rows = []
    for m in load(os.path.join(d, "mapped.json")):
        if m.get("n_platforms", 0) < 2: continue
        items = [(p, str(e["source_id"])) for p, e in m["matches"].items()]
        if all(it in shown for it in items): continue
        i = str(idn); idn += 1
        nv = NEUTRAL.get(i, {}).get("verdict", ""); sv = SKEPTIC.get(i, {}).get("verdict", "")
        vv = VISION.get(i, {}).get("verdict", ""); gold = GOLD_PULLED.get(i, "")
        bucket = "price-gap" if "prices disagree" in (m.get("flag_reason") or "") else "other-held"
        names = " | ".join((idx.get((p, sid), {}) or {}).get("name", "") for p, sid in items)
        sub_rows.append(dict(category=v["category"], subcategory=sub, bucket=bucket, products=names,
                             apps="+".join(p for p, _ in items),
                             judge_neutral=nv, judge_skeptic=sv, picture_check=vv or "—",
                             gold_set=("DIFFERENT" if gold else "—"),
                             final_outcome=outcome(i, nv, sv, vv, gold),
                             note=VISION.get(i, {}).get("reason", "") or NEUTRAL.get(i, {}).get("reason", "")))
    if sub_rows:                                            # write per-subcat, next to clean/normalized/mapped
        with open(os.path.join(d, "HELD_3CHECK.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(sub_rows)
        nfiles += 1; allrows += sub_rows
# also a combined copy at the root for convenience
with open(os.path.join(SC.ROOT, "garuda-intel", "HELD_3CHECK_RESULT.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
    w.writerows(sorted(allrows, key=lambda r: r["final_outcome"]))
c = Counter(r["final_outcome"] for r in allrows)
print(f"{len(allrows)} held pairs → HELD_3CHECK.csv in {nfiles} subcats (+ combined at root)")
for k, n in c.most_common(): print(f"   {n:3}  {k}")

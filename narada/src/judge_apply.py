#!/usr/bin/env python3
"""
Narada · VERIFY stage — part 3 of 3: APPLY the judges' verdicts.
Reads the TWO independent judges' verdict files + the index→master_id map, and
certifies a master ONLY when BOTH judges said SAME (double-verify). Writes
<subcat>/_judge_certified.json — the list ai_verify.py reads to mark SHOWN.

Verdict file format (one line per pair, as the judge returns):
  PAIR <n>: <SAME|DIFFERENT|UNSURE> | confidence | reason
Run:  NARADA_SUBCAT=soft-drinks python3 judge_apply.py <scratch>/neutral.txt <scratch>/adversary.txt <scratch>
"""
import json, os, re, sys
import subcategories as SC

SUB, _ = SC.cfg()
OUT = SC.out_dir(SUB)
neutral_f, adver_f = sys.argv[1], sys.argv[2]
SCRATCH = sys.argv[3] if len(sys.argv) > 3 else OUT

def parse(path):
    v = {}
    for ln in open(path):
        mt = re.match(r"\s*PAIR\s+(\d+)\s*:\s*(SAME|DIFFERENT|UNSURE)", ln, re.I)
        if mt:
            v[mt.group(1)] = mt.group(2).upper()
    return v

n, a = parse(neutral_f), parse(adver_f)
mp = json.load(open(os.path.join(SCRATCH, f"judge_map_{SUB}.json")))

certified = [mp[i] for i in mp if n.get(i) == "SAME" and a.get(i) == "SAME"]
json.dump(certified, open(os.path.join(OUT, "_judge_certified.json"), "w"))

agree_same = len(certified)
disagree = sum(1 for i in mp if n.get(i) != a.get(i))
print(f"{SUB}: {len(mp)} pairs · both-SAME={agree_same} · judges-disagreed={disagree} (held)")

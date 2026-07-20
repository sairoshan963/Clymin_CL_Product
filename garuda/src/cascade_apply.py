#!/usr/bin/env python3
"""
Garuda · Stage 5 (HELD GATE) — part 3 of 3: APPLY the 3 checks' verdicts.

Reads the THREE independent checks (fresh agent · web · vision) and resolves each held case by
MAJORITY (2-of-3). Three honest outcomes:
  2+ SAME       → MATCHED   → _cascade_matched.json  (a/b pairs; mapper applies via union-find)
  2+ DIFFERENT  → SINGLE    → _cascade_single.json   (counterpart resolved → mapper can earn 'single')
  still split   → HUMAN     → _cascade_human.json

'single' is not stamped here — resolving the counterpart just RELEASES the mapper's earned-single.
Verdict file format (one line per case):  HELD <n>: <SAME|DIFFERENT|UNSURE> | conf | reason
Run:  GARUDA_SUBCAT=soft-drinks python3 cascade_apply.py <agent.txt> <web.txt> <vision.txt> <scratch>
"""
import json, os, re, sys
import subcategories as SC

SUB, _ = SC.cfg()
OUT = SC.out_dir(SUB)
agent_f, web_f, vision_f = sys.argv[1], sys.argv[2], sys.argv[3]
SCRATCH = sys.argv[4] if len(sys.argv) > 4 else OUT


def parse(path):
    v = {}
    if path and os.path.exists(path):
        for ln in open(path):
            mt = re.match(r"\s*HELD\s+(\d+)\s*:\s*(SAME|DIFFERENT|UNSURE)", ln, re.I)
            if mt:
                v[mt.group(1)] = mt.group(2).upper()
    return v


checks = [parse(agent_f), parse(web_f), parse(vision_f)]
mp = json.load(open(os.path.join(SCRATCH, f"cascade_map_{SUB}.json")))

matched, single, human = [], [], []
for i, meta in mp.items():
    votes = [c.get(i) for c in checks]
    same = votes.count("SAME")
    diff = votes.count("DIFFERENT")
    pair = {"a": meta["a"], "b": meta["b"]}
    if same >= 2:
        matched.append(pair)
    elif diff >= 2:
        single.append({**pair, "votes": votes})
    else:
        human.append({**pair, "why": meta.get("why"), "votes": votes})

json.dump(matched, open(os.path.join(OUT, "_cascade_matched.json"), "w"), indent=2)
json.dump(single, open(os.path.join(OUT, "_cascade_single.json"), "w"), indent=2)
json.dump(human, open(os.path.join(OUT, "_cascade_human.json"), "w"), indent=2)
print(f"{SUB}: {len(mp)} held → matched={len(matched)} · single(released)={len(single)} · human={len(human)}")

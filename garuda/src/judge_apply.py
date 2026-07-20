#!/usr/bin/env python3
"""
Garuda · VERIFY stage (stage 4) — part 3 of 3: APPLY the two judges' verdicts.

Reads the TWO independent judges' verdict files + the origin-tagged map, and routes every
pair into ONE of THREE honest buckets (double-verify: a decision needs BOTH judges to agree):

  both SAME       → confirmed
        TEXT  → the mapper's merge is CERTIFIED        → _judge_certified.json  (master_ids)
        IMAGE → a NEW cross-app match to apply         → _image_confirmed.json  (pairs to union)
  both DIFFERENT  → not the same product
        TEXT  → the mapper OVER-MERGED → flag to split → _judge_split.json
        IMAGE → look-alike correctly REJECTED          (dropped; each side stays its own product)
  DISAGREE/UNSURE → the hard pile                       → _review_queue.json  → STAGE 5 cascade

'single' is NOT decided here — it is assigned by the mapper at product level (already earned-guarded).
A both-DIFFERENT IMAGE verdict simply means no new merge; a resolved counterpart lets the mapper's
'single' become earned on the next build.

Verdict file format (one line per pair, as the judge returns):
  PAIR <n>: <SAME|DIFFERENT|UNSURE> | confidence | reason
Run:  GARUDA_SUBCAT=soft-drinks python3 judge_apply.py <scratch>/neutral.txt <scratch>/adversary.txt <scratch>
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

# rules-certain auto-tier (conf ≥0.90) — certified WITHOUT a judge (token discipline)
_auto_path = os.path.join(OUT, "_auto_certified.json")
auto_certified = json.load(open(_auto_path)) if os.path.exists(_auto_path) else []

certified = list(auto_certified)   # TEXT both-SAME + auto-tier → master_ids (backward-compatible)
image_confirmed = []  # IMAGE both-SAME → new merges to apply
split_flag = []       # TEXT both-DIFFERENT → mapper over-merged
review = []           # disagree/unsure → stage 5

for i, meta in mp.items():
    nv, av = n.get(i), a.get(i)
    origin, ref = meta["origin"], meta["ref"]
    if nv == "SAME" and av == "SAME":
        (certified.append(ref) if origin == "TEXT" else image_confirmed.append(ref))
    elif nv == "DIFFERENT" and av == "DIFFERENT":
        if origin == "TEXT":
            split_flag.append(ref)          # IMAGE both-DIFFERENT = look-alike rejected → nothing to save
    else:
        review.append({"pair": i, "origin": origin, "ref": ref, "neutral": nv, "adversary": av})

json.dump(certified, open(os.path.join(OUT, "_judge_certified.json"), "w"), indent=2)
json.dump(image_confirmed, open(os.path.join(OUT, "_image_confirmed.json"), "w"), indent=2)
json.dump(split_flag, open(os.path.join(OUT, "_judge_split.json"), "w"), indent=2)
json.dump(review, open(os.path.join(OUT, "_review_queue.json"), "w"), indent=2)

n_img = sum(1 for v in mp.values() if v["origin"] == "IMAGE")
print(f"{SUB}: {len(mp)} judged (TEXT-sliver={len(mp)-n_img} · IMAGE={n_img}) + auto-tier={len(auto_certified)}")
print(f"  ✅ certified (auto-tier + TEXT both-SAME): {len(certified)}")
print(f"  ➕ image-confirmed (new merges)    : {len(image_confirmed)}")
print(f"  ✂️  over-merge flag (TEXT both-DIFF): {len(split_flag)}")
print(f"  🔵 → stage-5 review (disagree)     : {len(review)}")

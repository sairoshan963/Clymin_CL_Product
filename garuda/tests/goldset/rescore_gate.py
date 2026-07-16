#!/usr/bin/env python3
"""
Garuda · Mapper flavour-gate regression scorer.
Scores the mapper's same/different decisions on a GOLD set of 124 "flipped" cross-app pairs — pairs the
distinctive-token gate (mapper.py same_product) SPLIT that the old vocab-only mapper had merged. Each was
labelled SAME/DIFF by a 318-agent adversarial review (garuda/tests/goldset/flipped_pairs_labeled.json).

  gold=DIFF, still split  → CORRECT (different products, old engine wrongly bundled them)
  gold=SAME, still split  → OVER-SPLIT (a real match the gate broke)  ← drive this to 0
  gold=DIFF, now merged    → OVER-MERGE (precision regression)          ← must stay 0

Run after any mapper/veda change + a mapper re-run:  python3 garuda/tests/goldset/rescore_gate.py
Baseline @ v1.1 gate (2026-07-16): over-split 8/124, over-merge 0, correct 113. (v1 was 10; contrast-based
multi-variant + oats/oatmeal synonym fixed 2.) Of the 8: ~3 are DIFFERENT sizes (gold lenient, correct to
split per the size rule), ~2 measurement noise, ~3 edge cases — pushing lower re-introduced over-MERGE.
"""
import json, os, glob, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
pairs = json.load(open(os.path.join(HERE, "flipped_pairs_labeled.json")))

subdir = {os.path.basename(os.path.dirname(mf)): os.path.dirname(mf)
          for mf in glob.glob(os.path.join(ROOT, "garuda-intel", "*", "*", "mapped.json"))}

_cache = {}
def build(sub):
    if sub in _cache:
        return _cache[sub]
    d = subdir.get(sub); idx = {}; sid2mid = {}
    if d:
        for p in ("blinkit", "instamart", "zepto"):
            f = os.path.join(d, f"{p}_clean.json")
            if os.path.exists(f):
                for r in json.load(open(f)):
                    idx[(p, (r.get("name") or "").strip().lower())] = str(r["source_id"])
        for m in json.load(open(os.path.join(d, "mapped.json"))):
            for p, e in m.get("matches", {}).items():
                sid2mid[(p, str(e["source_id"]))] = m["master_id"]
            for ex in m.get("extras", []):
                sid2mid[(ex["platform"], str(ex["source_id"]))] = m["master_id"]
    _cache[sub] = (idx, sid2mid); return _cache[sub]

over_split = over_merge = correct_split = missing = 0
for p in pairs:
    if p["gold"] not in ("SAME", "DIFF"):
        continue
    idx, sid2mid = build(p["sub"])
    def mid(tag):
        app, name = tag.split(":", 1)
        sid = idx.get((app, name.strip().lower()))
        return sid2mid.get((app, sid)) if sid else None
    ma, mb = mid(p["a"]), mid(p["b"])
    if ma is None or mb is None:
        missing += 1; continue
    split = ma != mb
    if p["gold"] == "SAME" and split:  over_split += 1
    elif p["gold"] == "DIFF" and not split:  over_merge += 1
    elif p["gold"] == "DIFF" and split:  correct_split += 1

print(f"OVER-SPLIT (gold=SAME, split)  : {over_split}   (want 0)")
print(f"OVER-MERGE (gold=DIFF, merged) : {over_merge}   (must be 0)")
print(f"CORRECT-SPLIT (gold=DIFF, split): {correct_split}")
print(f"unresolved name-lookups        : {missing}")
sys.exit(1 if over_merge > 0 else 0)

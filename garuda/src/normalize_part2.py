#!/usr/bin/env python3
"""
Garuda · Part 2 runner (repeatable) — bakes the whole hybrid normalize into ONE command.
No more manual hand-steps: this runs the full Part-2 chain and reports card health.

  2a ROUGH+FULL normalize (rules)  → normalizer.py
  2b LEARN vocab (data reveals words) → bootstrap_vocab.py   [classify = LLM hook, see note]
  2c re-normalize with learned vocab
  2d REVIEW (red-flag scan)         → review_scan.py         [deep check = LLM hook]
  MEASURE cards → confidence breakdown + flagged list

LLM hooks (classify discovered words / deep-review conflicts) run as an AI pass — currently Claude
as the reviewer (no paid API). The STRUCTURE is repeatable; only the AI judgement is the hook.

Run: GARUDA_SUBCAT=soft-drinks python3 garuda/src/normalize_part2.py
"""
import json, os, subprocess, sys
import subcategories as SC

sub = os.environ.get("GARUDA_SUBCAT", "soft-drinks")
SRC = os.path.dirname(__file__)
env = {**os.environ, "GARUDA_SUBCAT": sub}

def run(script):
    r = subprocess.run([sys.executable, os.path.join(SRC, script)], env=env, capture_output=True)
    if r.returncode != 0:                                  # surface crashes — don't report a failed step as success (audit P1#18)
        print(f"❌ [{script}] FAILED (exit {r.returncode}):\n{(r.stderr or b'').decode()[:400]}")
        raise SystemExit(f"Part-2 step {script} crashed for {sub} — fix before trusting downstream output.")

print(f"=== PART 2 (normalize) — {sub} ===")
run("normalizer.py")          # 2a+2c: rules build the full ID card (uses learned veda)
run("bootstrap_vocab.py")     # 2b: DATA reveals distinguishing words (classify = LLM hook)
run("review_scan.py")         # 2d: red-flag scan (deep review = LLM hook)

# ---- MEASURE the cards (#4: know Part 2's own health) ----
d = json.load(open(os.path.join(SC.out_dir(sub), "normalized.json")))
from collections import Counter
conf = Counter(r.get("card_confidence") for r in d)
flagged = [r for r in d if r.get("card_confidence") != "high"]
print(f"\ncards: {len(d)}   confidence: {dict(conf)}")
print(f"flagged (not high): {len(flagged)}  → these get a closer look, not blindly passed")
for r in flagged[:12]:
    print(f"   FLAG [{r.get('card_confidence')}] {(r.get('name') or '')[:44]:44} {r.get('card_flags')}")
disc = os.path.join(SC.out_dir(sub), "_discovered_words.json")
if os.path.exists(disc):
    print(f"\nself-learned vocab candidates: {len(json.load(open(disc)))} words discovered from the data")
print("\nnote: LLM hooks (classify discovered words / deep-review) run as an AI pass (Claude for now).")

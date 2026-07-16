# Mapper over-grouping fix — status & resume plan (2026-07-16)

## PROCESS GUARDS NOW IN PLACE (so today's confusion can't repeat)
Run the whole engine→DB chain with ONE command — deterministic, fail-fast, ends in a reconciliation report:
```
  ./garuda-db/build_all.sh            # build DB from current engine output + all guards
  ./garuda-db/build_all.sh --remap    # ALSO re-run the mapping engine for every subcategory first
```
It runs: build → load → integrity guard (`check_no_overmerge.py`) → **gold precision gate**
(`garuda/tests/goldset/rescore_gate.py`, over-merge MUST be 0) → **engine↔DB reconciliation**
(`garuda-db/reconcile_engine_db.py`). The reconciliation prints the number AND explains every gap, e.g.
`engine 499 cross-app = DB matched 443 + unsure 14 + 29 pending-cert (± dedupe)`, and HARD-FAILS on
listing loss or "DB matched > engine" (invented matches). This is the guard that would have prevented the
"where did the matches go?" scare — the number can no longer surprise or hide. Certification (`_shown_groups`
AI regen) is the only step not auto-run (needs the judge); the reconciliation reports how many matches are
"pending certification" so it's always visible.



## Why
The master DB was holding/re-clustering "over-grouped" blobs (one "Cornitos" bundling 12 flavours, one
"Red Bull" bundling regular/pink/yellow). Root cause was traced to the **engine**, not the DB:
`mapper.py`'s `same_product` flavour gate used a fixed, drink-centric veda vocab (50 flavours) that can't
see chips/coffee/tea flavours (peri, tikka, jalapeno, vietnamese, hazelnut…). When it couldn't see the
flavour, it MERGED different flavours → blobs. Fix belongs in the brain, so the DB can be a faithful mirror.

## v1 gate (LOCKED, this session)
`mapper.py` `same_product` now adds a **data-driven distinctive-token gate** (no hardcoded flavour list):
- `_distinctive(it)` = a listing's RARE name tokens (df < 0.6 in the subcat, not brand/size/stopword),
  i.e. its flavour/variant words; generic format words (nachos, chips, coffee) are excluded.
- Split if **each side has a distinctive token the other lacks** (`_uniq_tokens` is fuzzy — substring or
  ≥0.82 char-ratio — so `krackjack`≈`krack jack`, `salty`≈`salt` are NOT treated as different).
- Plus the existing "one side blank flavour on a multi-variant brand → don't merge" branch, generalized.

## Measured against a GOLD set (the disciplined path)
Built a 124-pair gold set = every cross-app pair the new gate SPLIT that the old mapper had MERGED
("flipped-to-split"), each labelled SAME/DIFF by a 318-agent adversarial review.
Harness: `garuda/tests/goldset/flipped_pairs_labeled.json` + `rescore_gate.py` (run after any change).

**v1 result:** master-level blobs **126 → 14** · over-MERGE **0/124** (precision safe) ·
correct-split **113/124** · over-SPLIT **10/124 (8%)** (the recall cost).

**v1.1 (tuned against the gold set, precision held at 0 over-merge, blobs 14):** over-SPLIT **10 → 8**.
Two principled fixes: (a) a brand is "multi-variant" (blank-name branch) only if it has CONTRASTING
variants — two products each with a distinctive token the other lacks (`_brand_multivariant`), so noise
words like Frooti "refreshing" no longer force a split; (b) `_distinctive` canonicalizes veda synonyms
(added `oatmeal→oat`). Of the residual 8: ~3 are genuinely DIFFERENT sizes (Cornitos 65≠55, Act II 50≠47 —
correctly separate per the size rule; the gold labeller was lenient on size), ~2 are name-lookup/probe
noise, ~3 are edge cases (e.g. Thums Up "cola" vs "can" descriptor) where every further change tried
re-introduced over-MERGE. So ~4% is the safe recall floor for the gate alone; deeper gains need normalizer
size fixes + the veda synonym list growing, not a riskier gate.

## Count-recovery pass (2026-07-16, no-AI, precision-safe)
Scanned for MISSED matches (same brand+size+pack, near-identical name, different apps, in separate masters).
Found a recall bug: packaging/marketing clutter words ("bottle", "refreshing", "flavoured"…) were treated as
distinctive variant tokens → the blank-name branch wrongly split identical products (e.g. Frooti Mango 1.2L
blinkit vs instamart, where instamart just adds "bottle"). Fix = extend `_STOPW` with the engine's own
golden-title clutter list (kept "can" — a real SKU axis). Plus veda synonyms `oatmeal→oat`, `zeera→jeera`.
Result: **cross-app masters 479 → 499** (+20 real matches recovered), gold still over-merge **0**, blobs **14**.
Matched candidates now **~481** (499 − 18 price-unsure). Remaining near-identical misses (~10) are diverse
small classes (cola/can descriptor, punctuation) + several are CORRECT splits (Bisleri Vedica≠Bisleri).

## Held / unsure 3-gate review (2026-07-16) — DECISION: keep 443, no hand-edits
Ran the Stage-4 gates (AI-judgment + web + picture-to-picture) on the 9 held + 14 unsure.
Findings: the held pile is HEALTHY — ~5 are real matches (Pepsi Zero 6-pack, Amul Kaju Katli [both
picture-confirmed same], Karachi Jeera=Zeera, Real Mosambi, Tetley) that are only held because they are NEW
matches (recovered by the recent fixes) not yet in the stale `_shown_groups` certified set; ~4 are correctly
held (Maaza & Frooti = single 1.5L bottle vs 10×150ml tetrapak CASE — picture gate caught the format
difference; Red Bull 4-pack = Zepto lists it twice). Unsure pile is mostly real matches with promo pricing;
only Lipton Clear Green Tea is a genuine mis-match (25 vs 50 vs 100 bags) and it is already parked (not shown).
DECISION (Roshan): **keep matched at 443, do NOT hand-promote** (per-product promotion = hardcode, against
the rules; +5 is ~1%). The proper promotion is a SYSTEMATIC `_shown_groups` re-certification of the whole new
engine (one AI pass) — deferred to its own focused session, not a hand-edit. 443 stays the quoted number.

## The 10 over-splits — root-caused (the resume backlog)
- **6 gate edge cases:** the "blank-name" branch over-fires on SINGLE-flavour brands (Frooti mango,
  Tata Gold Care) where one app uses a shorter/generic name + one-off noise words inflate the
  variant count; plus 1 synonym (`oats`≈`oatmeal`) fuzzy-ratio misses.
- **4 size/normalizer:** e.g. Unibic "150g" (75g×2) vs "1000g" — different size BLOCKS, never compared;
  a NORMALIZER size-parse issue, not the gate.

## Resume steps (after the AI session-limit reset — needs the judge stage)
1. **Kill the 6 gate over-splits (measure with `rescore_gate.py`, target over-split→~0, over-merge=0):**
   - add `oats`↔`oatmeal` (and any confirmed synonyms) to veda `flavour_synonyms`;
   - make the blank-name branch require a RECURRING variant (not one-off noise) without regressing
     Red Bull regular≠yellow (blobs must stay ~14, not climb — min-df≥2 was tried and REGRESSED blobs 14→19, so not that);
   - the 4 size cases → normalizer size-parse fix (separate), or accept as different SKUs.
2. **Regenerate `_shown_groups`** per subcat (the 2-judge AI split stage) now that masters are clean —
   most multi-platform masters are auto-certified, far fewer held clusters to judge.
3. **Revert the DB-build re-clustering** (Phase C2 in `garuda-db/build_master_db.py`) so the DB is a
   FAITHFUL mirror of the corrected engine — matching logic lives only in the engine now.
4. Rebuild DB + run `check_no_overmerge.py`; regenerate COUNTS + reconcile + verdict pages.
5. Encode the gate + gold harness as a standing regression test (CI): `rescore_gate.py` must show
   over-merge=0 and over-split not increasing.

## State of the tree right now
- `mapper.py` = v1 gate (locked). `mapped.json` (40 subcats) regenerated with v1.
- Originals backed up at `<scratchpad>/mapped_backup/` (76 files).
- DB **not** rebuilt from the new engine output yet (still has the DB-level re-clustering from earlier) —
  inconsistent mid-pipeline; the fully-verified DB-level fallback is matched 420 / held 26.
- Nothing committed. Gold harness committed-ready in `garuda/tests/goldset/`.

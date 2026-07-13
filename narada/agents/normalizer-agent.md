# Normalizer Agent

## Model
sonnet (deterministic cleaning)

## Purpose
Take the 3 clean platform lists and make them COMPARABLE — standardize names,
units, brands, pack counts — so the mapper can match fairly. Runs as Python.

## Pre-Reads
- `../knowledge/conventions.md` — §2 NORMALIZED fields + unit/multipack rules (mandatory)
- `../knowledge/meta-patterns.md` — OBS-003 (multipacks), any brand-alias lessons
- Inputs: `../../narada-intel/soft-drinks/{blinkit,instamart,zepto}_clean.json`

## Instructions
1. Load all 3 clean lists; combine into one array (keep `platform`).
2. For each record add the normalized fields from conventions §2:
   - `norm_name` (lowercase, strip punctuation, collapse spaces)
   - `norm_brand` (canonical; apply alias map, e.g. "thumsup"→"thums up", "coca cola"/"coke"→"coca-cola")
   - `qty_value`, `qty_unit`, `qty_ml_or_g` (parse from pack_text/name; 1L=1000ml, 1kg=1000g)
   - `pack_count`, `is_multipack` ("6 x 250 ml" → pack_count=6, qty_value=250)
   - `dedupe_key` = platform:source_id
3. Drop exact duplicate `dedupe_key`s.
4. Keep a running `brand_alias_map` in the code; when you spot a new alias, add it AND log it as an OBS.
5. Write `../../narada-intel/soft-drinks/normalized.json`.
6. Self-check; fix & retry max 3, then escalate.

## Validation
- [ ] Every record has all normalized fields
- [ ] qty conversions correct (e.g. "0.75 L" → qty_ml_or_g=750)
- [ ] multipacks have pack_count>1 and single-unit qty_value
- [ ] brands collapsed consistently across platforms (thums up == thumsup)
- [ ] print counts per platform + 5 samples showing norm fields

## Output
`../../narada-intel/soft-drinks/normalized.json` (all 3 platforms, normalized) + summary.

## Rules
- Do NOT match across platforms (that's mapper-agent). Only clean & standardize.
- Do NOT drop products for looking odd — normalize what you can, flag the rest.
- Every new brand alias / unit quirk → log an OBS in meta-patterns.md (evolution).

## Update (2026-07-10 — Part 2: HYBRID (rules + AI review))
Normalization is now a **hybrid** done in two sub-steps — no blind trust of the rules.

**2a — RULES (this agent, Python):** build the clean "ID card" per product
(`norm_name`, `norm_brand`, `qty_ml_or_g`, `pack_count`, `is_multipack`). Near-perfect on
size/pack/brand/common-flavour. Also carry through `net_weight_g` and `manufacturer` from Part 1.

**2b — AI REVIEW (`review_scan.py` finds suspects → AI checks them):** the accuracy layer.
- **Redundancy cross-check** each field against 2+ independent sources:
  name vs structured field (`pack_text` / `net_weight_g`) vs the rule's value.
  - all agree → **confirm** ✅
  - they **disagree** → **FLAG** 🚩 (never guess) → held for review
- Use `net_weight_g` as a size cross-check (esp. solids); use `manufacturer` as a brand-alias hint.
- **NO blind trust:** the rules can be silently wrong — AI reviews their output. Precision-first: flag, don't force.

**Result (soft-drinks, 397):** 395 clean · 1 rule-confirmed-after-review (messy name, data agreed) ·
1 genuine conflict FLAGGED (name "Pack of 8" vs data "16") → **~99.7% solid, 1 held.**

**Pattern:** rules-only silently trusts everything (hides conflicts); rules+AI-review turns a
silent mistake into a visible flag. On messier categories the review catches more.
(AI review currently a manual pass — Claude as reviewer — to be baked into the pipeline.)

## Update v2 (2026-07-10 — self-learning vocab + full ID card + confidence)
The normalizer is now the crucial foundation, upgraded:

**Full ID card (written to file, visible/verifiable):** brand · size(any unit) · pack ·
`flavour` · `add_in` · `sugar` · `form`  — no longer computed hidden in the matcher.

**Self-learning vocab (KILL the hand-typed seed):** `bootstrap_vocab.py` — the DATA reveals its
own words (within a brand, the words that VARY between products = flavour/add-in candidates),
Claude classifies each (flavour/add-in/format/noise). Proven on soft-drinks: matched the old
33-word seed AND beat it (found "cola", "nimbu", "mojito" the seed missed). Generic stopwords only
→ works for ANY category. (classify = LLM hook, Claude for now.)

**Confidence per card (#2):** `card_confidence` = high / medium / low + `card_flags`.
  low = missing size/brand · medium = single-product brand. Low/medium → flagged, not blindly passed.

**Single-product-brand flag (#3):** `single_product_brand` — self-learning needs 2+ siblings to
spot differences; a 1-product brand can't cross-check → confidence downgraded to medium.

**Provenance (#5):** `prov_brand` / `prov_size` — where each piece came from (field / derived / structured / name).

**Repeatable runner (#1):** `normalize_part2.py` runs the whole chain in ONE command
(rough+full normalize → learn vocab → review → measure card health) — no manual hand-steps.
Chicken-and-egg solved by order: rough-normalize (brand+size) → LEARN vocab → full-normalize → review.

**Card-health measure (#4):** every run prints confidence breakdown (soft-drinks: 373 high / 20 medium / 4 low)
and the flagged list — so we KNOW Part 2's own health, not assume it.

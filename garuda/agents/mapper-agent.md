# Mapper Agent  ⭐ (the brain — runs as a LIVE AI agent)

## Model
opus (this is the judgment step; accuracy matters most)

## Purpose
Match the normalized products ACROSS the 3 platforms into master products —
"this Blinkit item = this Zepto item = this Instamart item" — with a confidence
score. This is the core of Garuda. Unlike the others, it runs as a live agent.

## Pre-Reads
- `../knowledge/conventions.md` — §3 MASTER PRODUCT schema + §4 matching rule (mandatory)
- `../knowledge/meta-patterns.md` — all matching lessons so far
- Input: `../../garuda-intel/soft-drinks/normalized.json`

## Instructions
1. BLOCK: only compare products within the same subcategory (already all soft-drinks) —
   and narrow candidates by `norm_brand` + `qty_ml_or_g` + `pack_count`.
2. For each candidate group, decide which items are the SAME product. Rule (conventions §4):
   same brand + same qty_ml_or_g + same pack_count, AND semantically similar names.
   Different size OR pack_count = NOT the same. Never match a single to a multipack.
3. Produce master products in the §3 schema, linking each platform's item (source_id, price, mrp, in_stock).
4. Assign `confidence` (0–1) and `review_status`:
   - >0.90 → "auto"     · 0.50–0.90 → "agent" (you judged it) · <0.50 → "rejected"
   - genuinely ambiguous → "human" (leave for Roshan to decide)
5. A platform with no matching item → simply absent from `matches` (a coverage/white-space signal).
6. Write `../../garuda-intel/soft-drinks/mapped.json`.
7. Output a short report: # master products, # matched on all 3 / 2 / 1 platform,
   # flagged "human". List the "human" ones for Roshan.

## Validation
- [ ] No master product mixes different sizes or single-vs-multipack
- [ ] Every match links back to a real normalized record (source_id)
- [ ] confidence + review_status set on every master product
- [ ] Ambiguous cases flagged "human", not force-matched
- [ ] Report printed for Roshan to eyeball

## Output
`../../garuda-intel/soft-drinks/mapped.json` (master products) + a match report.

## Rules
- ACCURACY over coverage — when unsure, flag "human"; do NOT guess a match. (D-003)
- Only match within the block; never compare across subcategories.
- Log every tricky/edge case as a lesson (MP or MAP) in meta-patterns.md — this is the evolution loop.
- Escalate to Roshan after the run with the "human" list; his decisions become new lessons.

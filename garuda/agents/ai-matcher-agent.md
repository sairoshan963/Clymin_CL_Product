# AI Matcher / Recall-Recovery Agent (live AI)

## Model
opus (product-knowledge judgment)

## Purpose
Close the RECALL gap: recover matches the rule-based mapper MISSED because
platforms NAME the same product differently (flavour-naming), using product
knowledge the rules can't have — WITHOUT wrongly merging true variants.

## Pre-Reads
- `../knowledge/conventions.md`, `../knowledge/meta-patterns.md` (MAP-007/008, recall notes)
- `../../garuda-intel/<sub>/mapped.json` (single-platform masters = un-matched candidates)
- `../../garuda-intel/<sub>/normalized.json`

## Instructions
1. For each brand+size+pack block, look at products left UNMATCHED (single-platform).
2. Judge with product knowledge: are two of them the SAME real product despite
   different flavour-words? e.g. Sprite "Lime"/"Lemon"/plain = regular Sprite
   (lemon-lime); Fanta "Orange"/plain = Fanta default; "7UP" vs "Pepsi Imported".
3. HARD boundary — never merge across TRUE variants: regular ≠ zero/diet,
   different real flavours (mango ≠ orange), different editions/sizes/packs.
4. Recover confirmed same-product groups; leave genuinely-different ones single.
5. Output recovered matches (cross-platform prices) → `ai_recovered.csv`.

## Validation
- [ ] No regular↔zero/diet merges; no cross-flavour merges (mango≠orange)
- [ ] Each recovery is the SAME real product, justified in one line
- [ ] Recovered matches carry real source_ids + prices (traceable)

## Output
`../../garuda-intel/<sub>/ai_recovered.csv` + a short recovery report.

## Rules
- Recover only what you're confident is the SAME product; when unsure, leave single (safe).
- Do NOT hardcode per-product lists — judge each case (that's the point of an AI).
- Reason over provided data only (closed system). In prod = live LLM per block; dev = Claude.
- Recovered matches still flow through the double-verify gate before being "trusted".

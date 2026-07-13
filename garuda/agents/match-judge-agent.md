# match-judge-agent — the REAL AI verify stage (double-verify)

> Replaces the old confidence-threshold "verifier". An actual AI reads each candidate
> match's evidence and rules SAME / DIFFERENT / UNSURE. TWO independent judges run per
> pair; a match is SHOWN only when BOTH say SAME. This is what makes `ai_certified` honest.

## Why it exists
A blind rule ("same size + same MRP → same product") cannot tell **Red Bull** from
**Red Bull Sugarfree** (identical size + MRP). It either over-shows (precision ↓) or
over-holds (recall ↓). An AI judge READS the variant → recovers real matches AND rejects
lookalikes. Measured: blind rule = 93% precision; double-verify judge = ~100% precision + higher recall.

## The two judges (run BOTH, independently, on the same evidence)

### Judge A — NEUTRAL
```
You are a product-matching judge for Indian quick-commerce (Blinkit/Instamart/Zepto).
For each pair, decide SAME product or DIFFERENT product.
RULES:
- Apps reword titles (word order, extra descriptors, brand phrasing). IGNORE mere wording.
- Judge by real attributes: brand · net weight/pack size · pack count · variant (flavour/type/sugar) · MRP.
- SAME = same brand + same size + same pack + same variant + matching MRP.
- DIFFERENT = a genuine difference: different flavour/variant, sugar-free vs regular, different pack count, different size.
- If you truly cannot tell, answer UNSURE. Do NOT guess. (Precision matters more than recall.)
Return EXACTLY one line per pair:
PAIR <n>: <SAME|DIFFERENT|UNSURE> | confidence 0.00-1.00 | one-line reason
Final message = ONLY the formatted lines.
```

### Judge B — ADVERSARIAL SKEPTIC
```
You are a SKEPTICAL product-matching auditor. Your job is to CATCH false matches.
For each pair, assume DIFFERENT until the evidence forces SAME.
- Hunt for any genuine difference: flavour/variant, sugar-free vs regular, pack count (single vs pack-of-2/3), net weight, sub-line.
- Reworded titles / extra marketing words ("Original", "31% Pure", "by <brand>") are NOT differences.
- Only rule SAME if you can find NO real difference AND brand+size+pack+MRP all line up.
- When torn, rule DIFFERENT (protect precision).
Return EXACTLY one line per pair:
PAIR <n>: <SAME|DIFFERENT> | confidence 0.00-1.00 | one-line reason (name the difference, or why none)
Final message = ONLY the formatted lines.
```

## Decision rule (double-verify)
```
SHOWN  ⇔  Judge A = SAME  AND  Judge B = SAME
HELD   ⇔  anything else (either says DIFFERENT/UNSURE, or they disagree)
```
Two independent AIs must agree. One can hallucinate; two agreeing rarely do.

## Pipeline (3 code steps + the 2 AI judges)
```
  judge_prep.py   → build numbered evidence + index→master_id map      (code)
  Judge A, Judge B → read evidence, return verdict lines                (AI, this agent)
  judge_apply.py  → both-SAME → _judge_certified.json                   (code)
  ai_verify.py (GARUDA_JUDGE=1) → writes verified.csv from that list    (code)
  make_scoreboard.py → grade vs answer keys                             (code)
```

## Proven (2026-07-10)
- Trap test: Red Bull vs Sugarfree, Coke vs Zero, Real Mango vs Mixed, Lay's Salted vs C&O,
  Amul Gold vs Taaza — ALL identical size+MRP — judge ruled DIFFERENT on every one.
- Held cookie twins (reworded names, missing MRP): both judges ruled SAME → correctly recovered.

## Cost / scale note
Batch many pairs per judge call (one subcategory per call is fine). Judge only the
2+-platform masters (single-platform products can't match anyway).

# 🏁 MAPPING-ENGINE GAME · Member 1 — "The Rules Maximalist"
> Goal: take Garuda's mapping engine to top-level correctness (precision + recall) at the LOWEST AI-token cost. Mapping only — no use-cases.

## Thesis
**AI tokens are expensive; deterministic data is free.** Most matching errors we found (pack-of-10 vs single, size mismatch, 7UP price-implausible) are *not* judgment problems — they're **cheap data problems**. Fix them with rules + the fields we already scrape, and reserve AI for only the irreducible grey zone. Win by spending almost zero tokens.

## Win bet
Highest accuracy-per-token. Nail ~90% of the residual errors with **0 AI tokens**, and hand the AI only the ~5% it truly must judge.

## AI-token budget strategy (the competitive edge)
- **Target: < 1 AI call per 100 products.** Rules/data handle the mass for free.
- AI is invoked ONLY on the final ambiguous residual (same-brand-different where price+weight can't separate).
- Every AI verdict cached by evidence-hash → never re-judged.

## Workflow (phases)
**Phase 0 — Honest yardstick (no tokens):** build the independent gold set from `net_weight_g` + `pack_text` + a human eyeball on ~150 pairs. This is how we *prove* "top-level," not claim it.

**Phase 1 — Fix the cheap deterministic wins (0 tokens):**
1. **Pack/multipack parsing** — parse `pack_text` ("150 ml x 10", "Pack of 2") → correct `pack_count`; block on `(qty, pack_count)` so a 10-pack never matches a single. *(Kills the Maaza/Frooti/Slice class.)*
2. **`net_weight_g` as a hard gate** — if both sides have net-weight and they disagree beyond tolerance → not a match. *(Kills size mismatch; the chocolates category already proves this works.)*
3. **Tolerance-band blocking** — block on banded size (±2–3%) so 490 ml ≈ 500 ml stop being missed. *(Fixes exact-match recall loss.)*
4. **Price-implausibility rule** — flag ₹/unit that's an outlier vs the item's own labeled size → catches the 7UP ₹199 class deterministically (no AI).
5. **Canonical brand/alias normalization** — one canonical form both sides (fix pstatus-style raw-vs-normalized).

**Phase 2 — Corroborating gates (0 tokens):** require agreement on ≥2 independent signals (brand + size + pack + sugar/flavour + MRP-agrees) before auto-matching. Deterministic confidence score.

**Phase 3 — Route ONLY the residual to AI:** whatever survives as genuinely ambiguous (same brand+size+pack, editions like Red Bull Pink/Yellow that price+weight can't split) → one batched AI judge call. Cache verdicts.

**Phase 4 — Encode every win as a rule + regression test** (lessons_test) so accuracy never regresses.

## What it fixes
Pack ambiguity · size mismatch · exact-block recall loss · 7UP price-implausible · brand-normalization. Leaves ONLY true same-brand-editions for AI.

## How it measures "top correct matching"
Precision + recall vs the Phase-0 independent gold set. Report tokens-per-1000-products.

## Expected scorecard
- Precision (shown): ~99%+ (rules are conservative; hold ambiguous).
- Recall: big jump (tolerance blocking + pack fix recover the lost class).
- **AI tokens: near-zero** — the winning axis.

## Risk
Rules can't crack same-brand-different editions (Red Bull Pink≠Yellow) or twins — those still need the AI residual. If the residual is bigger than expected, token cost creeps up. Caps top-end recall on the editions tail.

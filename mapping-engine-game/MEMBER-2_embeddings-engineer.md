# 🏁 MAPPING-ENGINE GAME · Member 2 — "The Embeddings Engineer"
> Goal: take Garuda's mapping engine to top-level correctness (precision + recall) at the LOWEST AI-token cost. Mapping only — no use-cases.

## Thesis
**The leaders (DataWeave, Intelligence Node) don't match on brittle string rules — they use embeddings + a learned scorer.** Replace the exact-match blocking and `SequenceMatcher` with **local text embeddings** (free — runs on-device, zero API tokens) for both candidate generation and similarity, and a **learned scorer** on features. The only AI-token spend is a *batched* LLM on the ambiguous residual. Win by being both the most scalable AND near-zero-token.

## Win bet
Best accuracy AND scale-readiness, with tokens near-zero because **embeddings are local (free)** and the scorer is deterministic once trained. The LLM is used batched + cached, so per-match token cost →0.

## AI-token budget strategy (the competitive edge)
- **Embeddings = LOCAL open model (sentence-transformers) → 0 API tokens.**
- **Learned scorer = deterministic → 0 tokens per match.**
- **LLM = only the grey band, BATCHED** (e.g. 50 pairs/call) + **cached by evidence-hash.**
- Target: < 1 AI call per 200 products, and it drops toward 0 as the scorer improves.

## Workflow (phases)
**Phase 0 — Honest gold set** (independent, image/weight-backed) → the yardstick + the *training labels* for the scorer.

**Phase 1 — Embedding blocking (replaces exact-match, 0 tokens):**
- Encode each product name (+ brand + size tokens) with a local embedding model.
- ANN / LSH (FAISS or pgvector — you already have Postgres!) → candidate pairs in ~linear time.
- Fixes both: recall loss from exact `(qty,pack)` blocking AND the O(n²) hot-bucket blowup.

**Phase 2 — Learned scorer (replaces the if-cascade, 0 tokens):**
- Features per candidate pair: brand-match, size-ratio, pack-match, **name-embedding cosine**, MRP-agreement, net-weight-agreement.
- Train a small model (logistic / gradient-boost) on the Phase-0 labels → calibrated match probability.
- Threshold: high → auto-match, low → reject, middle → grey band.
- One scorer for ALL categories (no per-category rules to maintain).

**Phase 3 — Batched LLM only on the grey band:** collect all grey-band pairs, send in batches, cache verdicts. This is the only token spend.

**Phase 4 — Active learning loop:** every LLM/human verdict → new training label → retrain scorer → grey band shrinks each cycle → **tokens trend toward zero over time.**

## What it fixes
Exact-block recall loss · O(n²) scale wall · brittle SequenceMatcher · brand "Coke"≠"Coca-Cola" (embeddings handle semantics) · one scorer generalizes across categories.

## How it measures "top correct matching"
Precision + recall vs the Phase-0 gold set (held-out split, not trained on). Report tokens-per-1000 + the shrinking grey-band size over active-learning rounds.

## Expected scorecard
- Precision (shown): ~99%+ (calibrated threshold + hold grey).
- Recall: highest of the three (embeddings recover naming-variant + near-size matches rules miss).
- **AI tokens: near-zero and falling** (local embeddings free; scorer free; LLM batched+cached+shrinking).
- Bonus: only approach that's also **scale-ready to millions.**

## Risk
Highest engineering effort + needs a labeled set to train the scorer (cold-start). Embeddings can still confuse same-brand-editions where names are near-identical (Red Bull Pink vs Yellow) → those fall to the grey band / need Member-3's vision. Under-trained scorer early = bigger grey band = more tokens until it learns.

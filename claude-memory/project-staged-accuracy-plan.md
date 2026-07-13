---
name: project-staged-accuracy-plan
description: "Roshan's 3-stage plan — accuracy first at small scale, then optimize speed at larger scale"
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Roshan's staged strategy for Narada ([[project-mapping-core]]):**
- **Stage 1 (NOW): less data · 100% accuracy · time is NO object.** Prove the engine is exact on a small slice. Slow is fine. Roshan will explain to Yash why Stage 1 takes time (we're proving correctness before optimizing).
- **Stage 2: more data · 100% accuracy · faster than Stage 1.** Optimize once correctness is proven.
- **Stage 3: millions of records · 100% accuracy · fast.** New/evolved algorithms for scale.
- Different algorithms per stage is expected (crawl → walk → run). Correctness first, speed later.

**Claude's opinion: this is textbook-correct** (matches "accuracy first, optimize later" + crawl/walk/run). Endorsed.

**Honest refinement on "100% accuracy":** literal 100%-perfect-forever isn't achievable by any system. What IS achievable and what "100%" should MEAN here: **100% PRECISION on what is SHOWN** — i.e., everything in verified.csv is verified correct, achieved by verifying every match AND holding back anything uncertain (the AI-certify gate). Recall (catching ALL possible matches) won't be 100% — some get held back/missed — but that's the SAFE direction (better to hold back than show wrong). Always MEASURE against ground-truth to prove the precision %. So Stage-1 goal = "everything I show is verified correct," not "infallible on everything."

**The 6 build tasks sorted into Stage-1 (now) vs Future (Roshan's call, confirmed):**
- **Stage 1 NOW (prove accuracy on small data; Claude acts as the AI by hand — no automation needed):** #2 grow ground-truth to PROVE the % (KEY task) — ✅ DONE (first pass): accuracy_check now measures PRECISION+RECALL per subcat; soft-drinks 100%/100% on 14 pairs (keep growing toward ~100 + add energy GT). #3 apply AI recall-recovery to ALL near-misses — ✅ DONE: recovered 7 real soft-drink matches (Sprite/Fanta families), energy had 0 real misses. (#4 more use-cases = optional value-add, still open.)
- **FUTURE Stage 2/3 (scale & automate):** #1 wire the AI as LIVE LLM calls (NOT needed now — Roshan's point: I act as the AI in dev, so automation is premature until scaling), #5 more categories/coverage, #6 monitoring (platform-change alarm).
- Principle: prove accuracy FIRST (Stage 1, by hand), automate LATER (Stage 2/3). Building automation before proving accuracy = wasted effort.

Current status: Stage 1, 2 subcategories (soft-drinks, energy-drinks), Bangalore 560001, hybrid engine (rules for scale + AI accuracy-checker). Ties to [[knowledge-rules-vs-ai-layers]], [[feedback-mapping-accuracy-first]], [[feedback-double-verify-matches]].

# Garuda — Constitution

> One-glance reference to everything important we've locked in.
> The principles that govern how Garuda (the Q-Commerce Competitive Intelligence
> mapping engine) is built and evolves. Owner: Roshan · reports to Yash.
> Last updated: 2026-07-10 (AI-judge verify stage — cold-drinks-juices 100%P/~99%R).

---

## ⭐ FIRST LAW — Trust is the product (accuracy over coverage)
0a. A CI product closes **crore-level deals** only on **TRUST + ACCURACY**. Clients bet real
    money/decisions on our data. Trust compounds over 1000 right calls; **ONE wrong match breaks it**.
0b. **A WRONG match costs far more than a MISSING one** (asymmetric cost). So: **DOUBT → HOLD / STOP.**
    Never show a match we cannot prove. When unsure, stay silent and grow coverage later.
0c. **Precision-first, everywhere**: judge UNSURE → hold · judges disagree → hold · double-verify (2 agree).
0d. **Never fake a number.** Report the honest LOWER score; label every shortcut out loud; the engine
    NEVER edits its own answer key (yardstick) — a human audits disputed ground-truth. (No fake-100 ever again.)
0e. Real, measured baseline (2026-07-10, AI-judge): **cold-drinks-juices = 100% precision / ~99% recall**
    (double-verified, no hardcodes; recall capped only by data gaps). See `agents/match-judge-agent.md`.

## ⭐ USE CASES & DATA (added 2026-07-11) — see `USE_CASES.md` + `AKASH_DATA_ASKS.md`
0f. **Use cases inherit trust** — every use case (the product on top of matching) runs ONLY on
    CERTIFIED matches, via WORKER (code) → CHECKER (rules) → AI-VERIFY (judgment). Output DECISIONS, not raw data.
0g. **1 use case = 1 file, PER CATEGORY, never mixed**; compare at SUBCATEGORY (like-with-like), package at CATEGORY.
0h. **Every output row tagged `pincode · city · snapshot_date`** — clients filter by location at scale.
0i. **Each category has its OWN STYLE** — units (₹/litre drinks, ₹/kg biscuits), category-specific use cases,
    and nuances. READ Yash's per-category sheet first; never copy-paste one category's style onto another.
0j. **Provable > judged** — the highest-leverage data ask is BARCODE/FSSAI/weight/mfr (makes matching a FACT
    and the answer key autonomous). See `AKASH_DATA_ASKS.md`.
0k. **Transparency travels** — strategic decisions live in PROJECT .md files (GitHub), not only Claude memory
    (which is machine-local). Mirror both.

---

## A. Project & Business
1. Building **Q-Commerce Competitive Intelligence** for FMCG brands on **Blinkit / Instamart / Zepto**.
2. Customers = **5,000+ FMCG brands** (B2B SaaS).
3. Sell **DECISIONS / insights, not raw data** ("copilot, not spreadsheet").
4. Data scraping = **another team (Akash)**; WE build the product on top.
5. Report to **Yash** (gives inputs, verifies outputs) — keep work **report-ready**.
6. It's an **evolving product** — concepts change as we learn from clients.

## B. How we work (Yash's rules)
7. **80% product / 20% code** — and the code is done **WITH agents**.
8. **Solo builder** → minimize manual work → **orchestrate agents**.
9. Reference repos (brahma / Trippy) = **READ-ONLY, learning only**.
10. Product tech stack **UNDECIDED**; engine = **Python** (per brahma split: Python for data/AI, TS for product later).

## C. Garuda — the engine
11. Named **GARUDA**; results in the separate sibling folder **`garuda-intel/`**.
12. **8 agents**: 3 extractors + normalizer + mapper + 2 guards (reconciler, match-verifier) + use-case.
13. Agent **BUILDS** all; only **MAPPING runs as a live AI agent**; the rest run as **code**.
14. brahma-style: agent-def files + `knowledge/` (conventions, decisions, meta-patterns, index, platforms/).
15. Use-cases = **ONE growing file** (many use-cases, not one agent each).
16. **Phase 1 (soft-drinks) DONE end-to-end.** ✅

## D. Core engineering principles (the "future-level" rules)
17. **MAPPING is THE core problem** — the moat / the foundation everything sits on.
18. **COUNT-INDEPENDENT** — blocking (compare only within the same bucket: category+brand+size).
19. **24/7, EVENT-DRIVEN + incremental** — new/changed data triggers it; no manual "go".
20. **ACCURACY first**, cost/time later.
21. **CLOSED SYSTEM** — provided data only; never invent, never fetch outside; every output traces to a raw record.
22. **READ-ONLY raw data** — never modify Akash's files; read raw → write to garuda-intel/.
23. **AGENT for judgment, CODE for the mechanical mass** (cheap filter + agent fleet at scale).
24. **NO per-case hardcodes at scale** — rule-tables → config; magic numbers → adaptive/data-derived (e.g. ₹25/100ml → category-relative outlier). Prototype hardcodes OK only if tagged "de-hardcode before scale".
25. **GUARDS detect & report, never silently fix** → escalate to Roshan.
26. **Bounded fix loops** (~3 tries) then human.
27. **Compounding learning = note + code fix + REGRESSION TEST** (a lesson isn't learned until all 3 exist).
28. **Knowledge = a LIBRARY**: indexed, split, retrievable, deduped, applied; measure by **COVERAGE not page-count**.
29. **TWO axes of learning**: **PLATFORM** (how each platform structures data — category-independent, predictable pipe, learn once & reuse) vs **CATEGORY** (variants/brands/content — grows per category).
30. **Human-readable CSV alongside JSON** (for eyeballing).
31. Work **subcategory-by-subcategory**; 1st subcategory = training war, later ones = mostly one-shot.

## E. Predictability (why new categories are cheap)
- Platform structure is a **predictable PIPE**; category content is the **new WATER**.
- For a new category we can predict the data FLOW/shape (fields, where products sit, quirks like Zepto paise) — only the CONTENT (brands/prices) is unknown.
- The pipe only surprises us if a platform **redesigns** → monitoring catches it → relearn once → update `platforms/<x>.md` + regression test.

## F. Learnings so far (soft-drinks)
- OBS-001..012 — platform structures, counts (Blinkit 336 / Instamart 29 / Zepto 32), granularity mismatch, diet≠zero.
- MAP-001 hyphen brand bug (FIXED+tested) · MAP-002 variant "no sugar" (FIXED+tested) · MAP-003 implausible price auto-quarantine (FIXED+tested) · MAP-004 brand-family alias (follow-up).
- Regression suite: **12/12 passing**.

## G. Where everything lives
```
  garuda/               engine: src/ + knowledge/ (+ platforms/, index, decisions,
                        meta-patterns) + tests/regression_test.py + this file
  garuda-intel/         all results & reports (by subcategory)
  MAPPING.md            the mapping deep-dive
  PROJECT_NOTES.md      project overview (for Yash)
  ../garuda-data/       raw scraped INPUT (LOCAL-ONLY, ~4GB, gitignored; from Akash) — READ-ONLY
  ../garuda-veda/       KNOWLEDGE brain (brands, flavours, precedents — git)
```
The 4 homes: **garuda-data** (input, local) · **garuda** (engine, git) · **garuda-veda** (knowledge, git) · **garuda-intel** (output).

## H. Open / next
- Pending from Yash: flat product file? priority categories? first target brand/user?
- MAP-004 brand-family alias fix (recover missed zero-sugar matches).
- Monitoring layer (detect platform redesigns) — future.
- Grow the regression test with each new subcategory.
- Next: energy-drinks (prove reuse) / more use-cases (parity, OOS) / package for Yash.

## I. Strategic principles (added through the accuracy journey — decisions D-012→D-018)
32. **HYBRID engine:** rule-based .py = the SCALE engine (fast/cheap, ~10% residual error — that's OK); AI = the ACCURACY engine on top. Rules give scale; AI gives accuracy. Never rely on rules alone for accuracy.
33. **Accuracy GATES everything:** mapping is the brain — if wrong, all downstream insights are wrong. Prove accuracy before building more.
34. **Every SHOWN row is AI-certified:** the AI verifies each match; only certified → `verified.csv` (what's shown); uncertain → `needs_review.csv` (held back). Two INDEPENDENT AI passes (confirm + refute) — one pass missed a bug (392) that an independent pass caught. "AI-certified" is measured, not a literal 100% infallible claim.
35. **AI closes BOTH precision (catch wrong matches) AND recall (recover missed matches):** rules can't do either alone (flavour/edition/brand-label nuance needs product knowledge). No per-product hardcoding — the AI judges each case.
36. **Measured, not assumed:** precision + recall are measured against a human ground-truth (`tests/ground_truth_*`, `accuracy_check.py`). Grow the ground-truth to keep the % trustworthy.
37. **Staged plan:** Stage 1 = small data · 100% (precision on shown) · time no object (NOW). Stage 2 = more data · faster. Stage 3 = millions · fast. Automation (live LLM) is a Stage-2/3 concern — in Stage 1 Claude acts as the AI by hand.
38. **PROJECT is the source of truth:** all decisions/principles/content live in the repo (`garuda/` + `PROJECT_NOTES.md`, `MAPPING.md`) → GitHub-ready, survives a laptop change. Claude-memory is machine-local and does NOT travel — never let anything critical live only there.

39. **EVERY VALUE IS A SIGNAL — never destroy it (CI's first law):** in competitive intelligence the *small* differences ARE the product (a ₹1 gap, a 2% deeper discount, one OOS day, one missing SKU). So: (a) **round for eyes, never for data** — store full precision, format only for display; (b) **a difference that exists must be visible** — show it in the unit that makes it clear (₹ for cheap items, % for scale, BOTH when unsure); (c) **no silent drops** — if a value is hidden/rounded/skipped, say why (this is why empty boxes are labeled, D-023). A rounded-to-0 or blank cell that hides a real signal is a lie. (Origin: ₹18-vs-₹20 water showed "0%" — Roshan caught it.)

## Decision log
Full append-only decision log with rationale: **`knowledge/decisions.md`** (D-001 … D-018).
Accumulated lessons: **`knowledge/meta-patterns.md`** (OBS + MAP entries). Read both before changing anything.

---
*Living document — update as principles are added and Yash's inputs arrive. This file + knowledge/ = the self-contained record (GitHub-ready).*

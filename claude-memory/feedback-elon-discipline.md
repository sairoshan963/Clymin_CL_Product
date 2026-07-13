---
name: feedback-elon-discipline
description: "Narada's decision framework = Elon Musk's 5-step engineering discipline (question → delete → simplify → measure → automate), plus our own precision-first + no-brittle-hardcode. Apply to EVERY decision."
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan chose (2026-07-10): **we follow Elon Musk's engineering discipline** as the framework for every Narada decision.

**The 5 steps — apply to every choice:**
1. **Question every requirement** — do we even need this? who said so? (e.g. "do we need web-verify?", "do we need this scoped rule?")
2. **Delete the part** — "the best part is no part." Fewest parts. A GENERAL rule beats 14 scoped hacks. Kill anything not proven needed. Every scoped rule / gate / step must justify its existence.
3. **Simplify** — e.g. 4 hard gates (brand·size·pack·variant) not "7 gates"; confirmers ≠ gates.
4. **Measure, don't assume** — run → MEASURE → fix. The number decides, never gut/guess. (caught the fake-100 and the recall drop this way.)
5. **Speed up / automate — LAST**, only after 1-4.

**Plus our own non-negotiables (layer on top):**
- **Precision-first** — never show a wrong match; when unsure, HOLD ([[feedback-double-verify-matches]]).
- **No brittle per-PRODUCT hardcodes** ([[feedback-no-silent-shortcuts]]); scoped category RULES in veda are OK but minimal/justified/last-resort ([[feedback-scoped-category-rules]]).

**Practical loop:** run a subcategory → measure → found a miss? try a GENERAL fix first → scoped rule only if a general one can't reach → keep scoped rules minimal → next. A PILE of scoped rules = smell (weak general engine → fix that).

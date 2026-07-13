---
name: feedback-each-category-own-usecase-style
description: "Each CATEGORY has its OWN STYLE of use cases — different units (₹/litre vs ₹/kg), category-specific extra use cases, and nuances; read Yash's sheet PER category, never copy-paste one category's style onto another"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

Roshan's rule (2026-07-11): **each category has its OWN STYLE of use case.** Don't build use cases identically for every category.

**The 3 ways a category's style differs:**
1. **UNITS** — price benchmark is ₹/LITRE for drinks, ₹/KG for biscuits/chips/namkeen, ₹/piece for eggs, ₹/wash for detergent, etc. Same use case, category-appropriate unit. (Yash's Cold Drinks sheet literally says "per litre".)
2. **Category-SPECIFIC use cases** beyond the shared 12 — e.g. Cold Drinks adds: Pack-size & format, Private-label threat, Seasonal assortment & price, Price-point integrity (₹5/10/20). Other categories add their own (chips→flavour-range coverage, pharma→substitute tracking, etc.). See the per-category sheet in `Q-Commerce Use Cases by Category.xlsx` (31 category sheets).
3. **NUANCES** — the competitive axis differs: chips=flavour, drinks=formulation/sugar, biscuits=type.

**How to apply:** the 12 CORE use cases are shared (same questions everywhere), BUT for each category, READ Yash's sheet for THAT category and use its exact units + its category-specific use cases + its nuances. NEVER copy-paste one category's style onto another (e.g. don't show ₹/100ml for biscuits — use ₹/kg). See [[project-usecases-layer]], [[reference-qcommerce-files]] (xlsx has 6 cols per use case: Use case | How it works | Data needed | Brand impact | Measurable impact | Target buyer).

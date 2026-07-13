---
name: project-narada-evolution-vision
description: "Narada's compounding-learning vision (day 1 → day 100) and the conditions to make it real"
metadata: 
  node_type: memory
  type: project
  originSessionId: 63bb9905-4861-4eb8-9e45-5db4a83bb00c
---

**Roshan's vision for Narada ([[project-mapping-core]]):** it will run lakhs of records from MANY locations over time, hitting different items/brands/options. Each run, from each subcategory, it must UPDATE and LEARN. Doing this from day 1 → by day 100 it has seen most possibilities, so issues become rare. Accumulated learning = the moat (same as DataWeave's "8 years of corrections").

**Claude's opinion (agreed, with conditions) — the vision is right AND is the competitive moat, IF:**
1. **"Rare issues," not "zero."** The issue curve flattens but never hits zero — new products/brands launch and platforms redesign forever. Target = rare + auto-handled, not none.
2. **Lessons must be ENCODED, not just noted.** Compounding works only if each lesson becomes (a) a code/rule change AND (b) a regression test so the bug never returns. A pile of unread meta-pattern notes doesn't compound; learning can silently regress without tests. (We already do (a) via meta-patterns.md + code fixes; ADD a regression test set.)
3. **Ongoing maintenance + MONITORING.** Platforms change their data format anytime → extractors can break. Narada needs monitoring (e.g., "extraction count dropped to 0? format changed?") — learning includes detecting breakage, not just new products.
4. **Locations = easy axis; formats/subcategories = hard axis.** New locations mostly add brands/products (vocab); logic generalizes. The real learning is new subcategories + platform-format changes.
5. **Keep a shrinking human-in-loop** for genuine novelty — that's how it keeps learning.

**CRITICAL CLARIFICATION — learning is PER-PATTERN, not per-product.** New brands/items need NO new code — they flow through the generic extract→normalize→map logic automatically (this is why it scales to lakhs). We add a rule/line ONLY for a new STRUCTURAL PATTERN: new unit format ("1 case (12 x 300 ml)"), new variant word ("caffeine free"), new brand alias ("Coke Zero"="Coca-Cola"), or a platform format change. These patterns are finite and shrink over time (day 1 = many/day; day 100 = rare). So "add new lines every time" is WRONG for products, RIGHT (occasionally) for patterns.

**KNOWLEDGE-BASE VISION (Roshan):** today ~1 page of lessons; over time expects a huge library ("100s of books, 1000s of pages"). Agreed — that accumulated knowledge is the moat. BUT its power = COVERAGE + ORGANIZATION, not page-count. As it grows, structure it (like brahma split its knowledge for context budget):
- **Split by category & platform** (e.g. `knowledge/meta-patterns/extraction/blinkit.md`, `mapping/soft-drinks.md`) with an **index.md** catalog — NOT one giant file.
- **Retrievable:** an agent reads only the ~2 relevant pages for its subcategory/platform + general rules, never the whole library (context limits).
- **Deduped:** each lesson written once, not re-learned.
- **Applied:** encoded into rules + a regression-tests/ layer, not just stored as notes.
- Measure growth by coverage (patterns/categories/platforms seen), not pages. A tidy 200-page library beats a messy 2000-page dump. (Current single meta-patterns.md is fine for Phase 1; split it once it grows.)

**TWO AXES OF LEARNING (Roshan's insight — key for cheap new categories):**
- **PLATFORM learning** = HOW each platform structures its data (Blinkit widget JSON; Instamart Swiggy Gandalf; Zepto Next.js RSC + PAISE). This is CATEGORY-INDEPENDENT → learn ONCE, reuse for EVERY category. Stored in `narada/knowledge/platforms/{blinkit,instamart,zepto}.md`. Extractors are platform-specific but category-generic (just change the folder path — should be parameterized, not hardcoded per category).
- **CATEGORY learning** = variants/brands/pack quirks specific to a category (grows per category), stored in meta-patterns (later split to `meta-patterns/mapping/<category>.md`).
- **Payoff:** a NEW category REUSES the 3 platform extractors as-is (no relearning extraction); only category mapping lessons are new. That's why new categories get cheap over time. New-category playbook is in `narada/knowledge/index.md`.
- **PREDICTABILITY (Roshan's point):** because each platform follows its own consistent structure, for any NEW category we can PREDICT the data FLOW/shape (where products sit, field names, quirks like Zepto paise) BEFORE opening it — we just can't predict the CONTENT (which brands/variants/prices). So extraction is a predictable, near-solved step per platform; only category content varies. The flow only surprises us if a platform REDESIGNS its app → monitoring catches it → relearn the platform pattern once → update platforms/<x>.md + regression test → predictable again.

**Net:** accumulate lessons → encode as rules + regression tests → monitor for breakage → shrink human-loop over time. That's how day-100 Narada becomes robust. Proven in miniature during the soft-drinks Phase-1 run (MAP-001..004, self-quarantine sanity check). See narada/knowledge/meta-patterns.md.

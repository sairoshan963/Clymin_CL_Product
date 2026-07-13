# GAPS — Self-Critique: "what don't we know yet?"  [smart feature #5]

> A periodic agent reviews narada-veda for blind spots and lists them here →
> these become the next LEARNING tasks. Append findings; tick when filled.

## Current gaps (as of 2026-07-08)
- [x] ~~Only 2 subcategories have knowledge~~ → DONE 2026-07-08: all 10 cold-drinks-juices
      subcategories now have knowledge files (build_knowledge.py auto-seeds brands + DIFFERENT
      precedents + coverage from each run; hand-enrich the "Gotchas" section over time).
- [ ] Other 26 CATEGORIES (cosmetics, snacks…) still empty → build as we map them.
- [ ] Knowledge files are auto-seeded but "Gotchas/notes" sections are still empty → enrich by hand.
- [ ] Many brands in brand-graph are LOW confidence / unconfirmed (schweppes, bindu, sting…). → confirm via more runs.
- [ ] Cosmetics/other non-drink categories not started → their `_category.md` (shade/SPF attributes) undefined.
- [ ] Ground-truth is small (14 pairs, soft-drinks only) → grow to ~100 + add energy GT to trust the accuracy %.
- [ ] Default-flavour list (Sprite lime=lemon, Fanta orange) is tiny → add more as discovered (Limca, Mirinda…).
- [ ] Price norms only for cold-drinks → add per-category norms as categories are added.
- [ ] Retrieval index (smart #6) not built → needed once veda grows large.
- [x] ~~COFFEE-FLAVOUR VOCAB missing~~ → DONE 2026-07-08: flavour vocab 11→29 (added coffee +
      fruit flavours + synonym map). Re-clustered all 10; certified 197/197 preserved via source-id
      remap (remap_certified.py). Tata Coffee recovered (+6: FrenchVanilla/BelgianChoc/SwissCaramel).
      Note: "rose" removed — false-split Rooh Afza (inconsistent naming across platforms).
- [ ] "mixed fruit"/"litchi" MULTI-WORD flavours: variant_flags matches single tokens only →
      "mixed fruit" not captured (Tropicana Mixed Fruit still collides w/ Litchi). Add phrase-matching.
- [ ] amul kool cafe alias still HELD (Amul = DIFFERENT product line — cold coffee vs flavoured milk, leave).

## How this file is used
The self-critique agent regenerates this by scanning veda for: thin/empty subcategories,
low-confidence facts, untested rules, disputed statuses. Roshan/agents pick the next task from here.

# Vision: the Expert Mapper Agent (Garuda's mapping brain, fully realized)

> Roshan's vision: a learning agent that maps like an EXPERIENCED HUMAN / an MBA
> who knows brands, their products and items deeply — so as new subcategories,
> brands and items appear, it has (or acquires) the knowledge to map them.
> Verdict: VALID & achievable. It's the culmination of Garuda's design.

## How the "expert human / MBA" is made real — 4 ingredients
1. **LLM world-knowledge** — the AI already knows a lot about real brands/products
   (Coca-Cola family, Sprite = lemon-lime, Red Bull, Monster Ultra ≠ regular). The
   "already an MBA" part — built in.
2. **The GYAN (growing knowledge base)** — brand families/aliases, flavour taxonomy
   (same vs different), pack conventions, platform personalities, category maps,
   price norms, edge cases. The "months of experience notebook" — grows as it maps.
3. **⭐ Per-subcategory RESEARCH step** — before mapping a NEW subcategory, the agent
   builds a "knowledge brief" (what brands/products/flavours/pack & price norms exist
   here) → then maps grounded in it. Exactly how an MBA "researches in mind" first.
4. **Shrinking human-in-loop** — for the genuinely novel/uncertain: flag → human
   confirms → agent learns → next time it knows.

## Honest limits (keep grounded)
- NOT literally omniscient — a brand-new, obscure, poorly-described brand → it
  reasons/flags, doesn't magically know (rare; human-loop + gyan closes it over time).
- Cost — can't run a full-knowledge LLM on millions of rows. HYBRID stays: rules do
  the mass; the expert agent does JUDGMENT (hard/new cases only).
- Not 100% forever — even an expert errs → keep measurement + double-verify.
- "Mapping agent DONE" = expert-level AND self-improving, NOT "perfect & finished."

## Plan (roadmap)
- A. Build the GYAN out of code → `knowledge/brands.md`, `flavours.md`, `price-norms.md`,
     `categories.md` (explicit, growing, agent-readable — not hardcoded in .py).
- B. AI matcher/verifier READS the gyan + uses LLM world-knowledge to judge matches.
- C. Add the CATEGORY-RESEARCH step: build a knowledge brief per new subcategory, then map.
- D. WRITE-BACK: agent appends new brands/flavours/lessons to the gyan → compounds.
- E. Shrinking human-loop + MEASUREMENT (ground-truth proves it stays >95%).

## Why it fits everything we've built
Hybrid (rules=scale, AI=accuracy) + gyan (grounding) + AI judgment (precision & recall)
+ per-category research (like an expert) + learning loop + measurement. This vision =
the mapping brain fully realized. Ties to CONSTITUTION principles 32-38, decisions.md,
and the gyan (`knowledge/`).

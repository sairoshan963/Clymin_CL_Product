# 🏁 MAPPING-ENGINE GAME · Member 3 — "The Vision & Physical-Truth Hunter"
> Goal: take Garuda's mapping engine to top-level correctness (precision + recall) at the LOWEST AI-token cost. Mapping only — no use-cases.

## Thesis
**The last ~5% of errors — the ones rules AND text can't crack — are exactly the ones a *picture* solves in one glance.** Red Bull Pink vs Yellow (identical names/size/MRP, different CAN), bottle-vs-tetra twins, single-vs-pack where text lies ("330 ml" but ₹199). These need the **physical signal**: the product image + net-weight (+ barcode where obtainable). Spend AI *surgically* — vision only on the tiny held/ambiguous pile, never on the confident mass. Win by cracking the hardest tail that the other two can't, while keeping tokens tiny through surgical targeting.

## Win bet
Highest **precision on the hard tail** (editions, twins, pack-lies) — the errors that survive rules and embeddings — at low token cost because vision touches only ~5% of products.

## AI-token budget strategy (the competitive edge)
- **Deterministic gates handle the ~90% mass → 0 tokens.**
- **Vision (multimodal LLM) ONLY on the held/unsure pile (~5–10%), BATCHED, and CACHED by image-pair-hash.**
- Vision calls are pricier per call → so the discipline is *surgical targeting*: never call vision on anything the cheap signals already resolved.
- Target: vision touches < 8% of products, once, cached forever.

## Workflow (phases)
**Phase 0 — Honest gold set using the physical signal itself** (image + net_weight eyeball on ~150 pairs). Doubles as the yardstick — and it's the strongest possible independent check because it's a clue the matcher never used.

**Phase 1 — Cheap deterministic pass (0 tokens):** pack-parse, net-weight gate, tolerance blocking, brand-normalize (same cheap wins as Member 1) → resolves the easy mass, isolates a small **held/unsure pile.**

**Phase 2 — Wire REAL vision (the empty socket), surgically:**
- For each held pair, fetch the 2 product images → one batched multimodal LLM call: *"same product? (read the pack: edition colour, flavour, pack count)."*
- This is where **Red Bull Pink↔Pink** gets confirmed and **Pink↔Yellow** gets rejected — the can *looks* different even when text is identical.
- Same for **twins** (bottle vs tetra) and **pack-lies** (the ₹199 "330 ml" that's actually a multipack — the image shows the pack).

**Phase 3 — Barcode/GTIN opportunistic (0 tokens where present):** on any platform whose detail-page/API exposes EAN/GTIN, match provably (same GTIN = same product) → those never touch vision at all.

**Phase 4 — Cache + encode:** every vision verdict cached by image-pair-hash; confirmed distinctions (Pink≠Yellow) written to veda as precedents → next run needs no call.

## What it fixes
The **hard tail the other members can't**: same-brand-editions (Pink/Yellow/Blue), twins (bottle/tetra/jar), pack-lies (text says single, price says multipack), same-look-different-flavour. Plus the strongest honest eval (physical signal).

## How it measures "top correct matching"
Precision + recall vs the Phase-0 physical gold set — with special attention to the **edition/twin subset** (where this approach should score highest). Report vision-calls-per-1000 + cache-hit rate.

## Expected scorecard
- Precision (shown): highest on the hard tail — editions/twins correctly separated, not just held.
- Recall: recovers the true edition matches (Pink↔Pink) that others must hold → highest recall on the tail.
- **AI tokens: low but not zero** — vision is pricier per call, so the bet rides entirely on *surgical* targeting (only ~5–8% of products, cached).

## Risk
Vision tokens cost more per call than text → if the held pile is larger than ~10%, token cost overruns and this loses the efficiency axis. Barcode isn't on q-commerce (only opportunistic). Over-calling vision = instant loss. Discipline of "vision ONLY on the residual" is the whole game for this member.

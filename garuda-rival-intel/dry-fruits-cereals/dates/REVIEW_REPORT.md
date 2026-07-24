# RIVAL REVIEW REPORT · dates

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **form gate is OFF (form_matters=false) — DECISION to verify** — the strict form gate is DISABLED for this shelf, yet 1 distinct forms are present: ['powder']. If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, which is the exact ghee/cooking-oil bug.
    → _confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank_
- 🟠 **grouping vs engine (POC-grade check)** — ours 123 · engine 0 (diff 123)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=False · trust_clip_form=True · size_band=±19% · price_tier<=3.25x (size rungs [20, 40, 45, 60, 180, 200, 250, 350, 400, 500])
- ✅ **price tier cutoff** — 3.25x · 8 cross-tier held out · 2 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 123 products = matched 94 + uncontested 28 + held 0 | cross-tier pairs kept VISIBLE: 8
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 28 products claimed uncontested (23% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 147, 'medium': 25} · 25 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/123 products whose norm_brand's first word isn't in the name

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
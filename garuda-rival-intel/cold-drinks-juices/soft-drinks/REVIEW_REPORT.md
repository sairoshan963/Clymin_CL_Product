# RIVAL REVIEW REPORT · soft-drinks

Independent correctness audit (stage 6) — read this BEFORE reviewing. 1 high · 0 medium.

## Deterministic audit (encoded rules + decisions)

- 🔴 **no false 'only you' (uncontested reconciled vs cross-tier)** — 4 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
    → _a product can't be 'only you' AND a cross-tier rival at once — e.g. Coca-Cola Light Soft Drink, Coca-Cola Plus Soft Drink, Fanta Premium Lemon Lime Soft Drink_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±16% · price_tier<=3.50x (size rungs [160, 180, 200, 225, 250, 300, 320, 330, 400, 500, 600, 750, 1000, 1250, 2000, 2250])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'can']
- ✅ **price tier cutoff** — 3.50x · 14 cross-tier held out · 2 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 347 products = matched 97 + uncontested 250 + held 0 | cross-tier pairs kept VISIBLE: 14
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 250 products claimed uncontested (72% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 373, 'medium': 23, 'low': 1} · 24 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 1/347 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **grouping vs engine (POC-grade check)** — ours 347 · engine 349 (diff 2)

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
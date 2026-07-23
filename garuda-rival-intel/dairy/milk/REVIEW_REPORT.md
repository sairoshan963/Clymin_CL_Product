# RIVAL REVIEW REPORT · milk

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 4 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. amul taaza toned milk; nandini goodlife toned milk; nandini goodlife toned milk_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 100, 'medium': 23, 'low': 8} · 31 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±15% · price_tier<=2.50x (size rungs [65, 200, 250, 450, 500, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'pouch', 'tetra']
- ✅ **price tier cutoff** — 2.50x · 6 cross-tier held out · 0 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 88 products = matched 51 + uncontested 36 + held 0 | cross-tier pairs kept VISIBLE: 6
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 36 products claimed uncontested (41% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 0/88 products whose norm_brand's first word isn't in the name
- ✅ **grouping vs engine (POC-grade check)** — ours 88 · engine 85 (diff 3)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
# RIVAL REVIEW REPORT · cooking-oil

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 48 cross-tier pairs, but 22 (46%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 2 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. max care cold pressed virgin c; sundrop refined sunflower oil_
- 🟠 **grouping vs engine (POC-grade check)** — ours 368 · engine 382 (diff 14)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±19% · price_tier<=2.50x (size rungs [100, 200, 250, 500, 730, 750, 800, 810, 820, 825, 840, 850, 870, 900, 910, 930, 1000, 1740, 2000, 2730, 3000, 4125, 4250, 4350, 4550, 5000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'can', 'jar', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 368 products = matched 293 + uncontested 52 + held 23 | cross-tier pairs kept VISIBLE: 48
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 52 products claimed uncontested (14% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 463, 'medium': 17, 'low': 2} · 19 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 3/368 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 97% resolved · high-water 97%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
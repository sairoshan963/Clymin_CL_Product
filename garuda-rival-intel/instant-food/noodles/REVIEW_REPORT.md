# RIVAL REVIEW REPORT · noodles

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 4 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 50 cross-tier pairs, but 36 (72%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 1 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. maggi masala cuppa noodles_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 174, 'medium': 227, 'low': 3} · 230 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 324 · engine 372 (diff 48)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±14% · price_tier<=2.50x (size rungs [45, 55, 56, 60, 66, 67, 68, 69, 70, 72, 73, 75, 76, 79, 80, 85, 90, 92, 94, 95, 99, 100, 110, 112, 120, 125, 130, 135, 137, 140, 150, 180, 200, 240, 248, 250, 256, 270, 280, 284, 290, 299, 300, 304, 350, 360, 390, 400, 420, 560, 600, 840])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'cup', 'pouch']
- ✅ **no silent drops (every product bucketed)** — 324 products = matched 195 + uncontested 118 + held 1 | cross-tier pairs kept VISIBLE: 50
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 118 products claimed uncontested (36% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/324 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
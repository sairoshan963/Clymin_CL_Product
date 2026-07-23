# RIVAL REVIEW REPORT · cookies

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.00x dropped 76 cross-tier pairs, but 36 (47%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 174, 'medium': 140, 'low': 23} · 163 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 302 · engine 316 (diff 14)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±22% · price_tier<=2.00x (size rungs [12, 30, 34, 40, 45, 50, 55, 60, 68, 70, 75, 80, 83, 86, 90, 100, 105, 112, 113, 120, 125, 128, 140, 150, 160, 167, 170, 180, 200, 225, 250, 300, 396, 400, 444, 450, 488, 526, 562, 827, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 302 products = matched 106 + uncontested 145 + held 24 | cross-tier pairs kept VISIBLE: 76
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 145 products claimed uncontested (48% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/302 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 96% resolved · high-water 96%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
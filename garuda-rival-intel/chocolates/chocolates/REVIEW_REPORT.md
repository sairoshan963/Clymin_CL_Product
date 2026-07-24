# RIVAL REVIEW REPORT · chocolates

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 4 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 3.50x dropped 44 cross-tier pairs, but 18 (41%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 3 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. cadbury dairy milk fruit & nut; cadbury dairy milk chocolate b; cadbury dairy milk crackle cho_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 271, 'medium': 96, 'low': 8} · 104 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 333 · engine 313 (diff 20)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±14% · price_tier<=3.50x (size rungs [15, 16, 17, 20, 23, 24, 25, 26, 28, 30, 32, 34, 35, 36, 38, 40, 42, 43, 45, 46, 48, 50, 51, 52, 54, 56, 58, 60, 65, 70, 75, 78, 80, 90, 100, 104, 110, 112, 116, 125, 131, 134, 135, 140, 144, 150, 180, 200, 320, 400, 500])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bar', 'box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 333 products = matched 134 + uncontested 183 + held 6 | cross-tier pairs kept VISIBLE: 44
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 183 products claimed uncontested (55% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 4/333 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
# RIVAL REVIEW REPORT · chips-wafers

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 72 cross-tier pairs, but 22 (31%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 247, 'medium': 197, 'low': 72} · 269 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 458 · engine 478 (diff 20)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±15% · price_tier<=2.50x (size rungs [25, 30, 33, 40, 43, 45, 46, 48, 50, 51, 52, 53, 54, 55, 57, 58, 60, 64, 65, 70, 72, 75, 79, 80, 82, 84, 85, 88, 89, 90, 95, 100, 102, 104, 107, 113, 117, 120, 125, 135, 139, 140, 141, 143, 150, 170, 180, 250, 450])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'can', 'pouch']
- ✅ **no silent drops (every product bucketed)** — 458 products = matched 205 + uncontested 234 + held 4 | cross-tier pairs kept VISIBLE: 72
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 234 products claimed uncontested (51% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/458 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 99% resolved · high-water 99%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
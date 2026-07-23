# RIVAL REVIEW REPORT · tea

Independent correctness audit (stage 6) — read this BEFORE reviewing. 1 high · 1 medium.

## Deterministic audit (encoded rules + decisions)

- 🔴 **under-grouping (same name+size+pack split into >1 product)** — 5 exact duplicates (same name+size+pack) exist as >1 product; 2 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. brooke bond red label tea; brooke bond red label tea - pa; brooke bond red label tea - pa_
- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.80x dropped 62 cross-tier pairs, but 24 (39%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±12% · price_tier<=2.80x (size rungs [3, 4, 10, 12, 14, 15, 18, 25, 50, 100, 150, 200, 250, 500, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 174 products = matched 123 + uncontested 48 + held 0 | cross-tier pairs kept VISIBLE: 62
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 48 products claimed uncontested (28% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 196, 'medium': 26, 'low': 4} · 30 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/174 products whose norm_brand's first word isn't in the name
- ✅ **grouping vs engine (POC-grade check)** — ours 174 · engine 173 (diff 1)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
# RIVAL REVIEW REPORT · ghee

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 2 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.50x dropped 86 cross-tier pairs, but 46 (53%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 6 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. aashirvaad svasti pure cow ghe; akshayakalpa organic cow ghee; godrej jersey cow ghee (hasuvi_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±13% · price_tier<=2.50x (size rungs [10, 100, 195, 200, 250, 300, 350, 450, 490, 500, 700, 750, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['carton', 'jar', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 185 products = matched 146 + uncontested 39 + held 0 | cross-tier pairs kept VISIBLE: 86
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 39 products claimed uncontested (21% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 232, 'medium': 2} · 2 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/185 products whose norm_brand's first word isn't in the name
- ✅ **grouping vs engine (POC-grade check)** — ours 185 · engine 188 (diff 3)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
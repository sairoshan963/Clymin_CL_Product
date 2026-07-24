# RIVAL REVIEW REPORT · rice

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **form gate is OFF (form_matters=false) — DECISION to verify** — the strict form gate is DISABLED for this shelf, yet 0 distinct forms are present: []. If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, which is the exact ghee/cooking-oil bug.
    → _confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank_
- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.63x dropped 20 cross-tier pairs, but 18 (90%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **grouping vs engine (POC-grade check)** — ours 198 · engine 0 (diff 198)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=False · trust_clip_form=True · size_band=±20% · price_tier<=2.63x (size rungs [200, 334, 400, 500, 1000, 2000, 5000, 10000, 26000, 30000])
- ✅ **no silent drops (every product bucketed)** — 198 products = matched 165 + uncontested 31 + held 0 | cross-tier pairs kept VISIBLE: 20
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 31 products claimed uncontested (16% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 292, 'medium': 11, 'low': 9} · 20 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 1/198 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
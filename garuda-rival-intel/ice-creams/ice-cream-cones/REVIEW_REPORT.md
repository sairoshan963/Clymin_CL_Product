# RIVAL REVIEW REPORT · ice-cream-cones

Independent correctness audit (stage 6) — read this BEFORE reviewing. 1 high · 4 medium.

## Deterministic audit (encoded rules + decisions)

- 🔴 **under-grouping (same name+size+pack split into >1 product)** — 5 exact duplicates (same name+size+pack) exist as >1 product; 4 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. amul gold tricone butterscotch; dairy day blackcurrant frozen ; kwality wall's cornetto butter_
- 🟠 **form gate is OFF (form_matters=false) — DECISION to verify** — the strict form gate is DISABLED for this shelf, yet 1 distinct forms are present: ['can']. If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, which is the exact ghee/cooking-oil bug.
    → _confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank_
- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.56x dropped 38 cross-tier pairs, but 38 (100%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 183, 'medium': 31, 'low': 4} · 35 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 166 · engine 0 (diff 166)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=False · trust_clip_form=True · size_band=±17% · price_tier<=2.56x (size rungs [40, 50, 100, 105, 110, 120, 130, 135])
- ✅ **no silent drops (every product bucketed)** — 166 products = matched 132 + uncontested 29 + held 0 | cross-tier pairs kept VISIBLE: 38
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 29 products claimed uncontested (17% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 0/166 products whose norm_brand's first word isn't in the name

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
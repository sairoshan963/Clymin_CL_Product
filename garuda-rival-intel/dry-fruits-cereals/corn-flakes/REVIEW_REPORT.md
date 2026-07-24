# RIVAL REVIEW REPORT · corn-flakes

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **form gate is OFF (form_matters=false) — DECISION to verify** — the strict form gate is DISABLED for this shelf, yet 0 distinct forms are present: []. If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, which is the exact ghee/cooking-oil bug.
    → _confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank_
- 🟠 **price tier cutoff — borderline drops** — price cutoff 3.02x dropped 4 cross-tier pairs, but 4 (100%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **grouping vs engine (POC-grade check)** — ours 87 · engine 0 (diff 87)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=False · trust_clip_form=True · size_band=±20% · price_tier<=3.02x (size rungs [7, 102, 150, 168, 200, 250, 275, 285, 300, 375, 385, 440, 450, 455, 475, 500, 850, 935, 1000, 1150])
- ✅ **no silent drops (every product bucketed)** — 87 products = matched 51 + uncontested 34 + held 0 | cross-tier pairs kept VISIBLE: 4
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 34 products claimed uncontested (39% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 119, 'medium': 3, 'low': 1} · 4 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 0/87 products whose norm_brand's first word isn't in the name

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
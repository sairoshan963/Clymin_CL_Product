# RIVAL REVIEW REPORT · jam-spreads

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **form gate is OFF (form_matters=false) — DECISION to verify** — the strict form gate is DISABLED for this shelf, yet 0 distinct forms are present: []. If pack shape separates products (a different SKU at a different price — e.g. bottle vs pouch), this MIXES them, which is the exact ghee/cooking-oil bug.
    → _confirm pack shape is genuinely NOT competitive here; if it IS, set form_matters=TRUE and RESOLVE the form (CLIP+vision) — never leave it off because form is blank_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 164, 'medium': 42, 'low': 6} · 48 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 169 · engine 0 (diff 169)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=False · trust_clip_form=True · size_band=±16% · price_tier<=3.50x (size rungs [28, 52, 85, 90, 100, 125, 150, 160, 180, 200, 220, 225, 230, 240, 245, 250, 284, 300, 340, 350, 370, 400, 430, 450, 500, 750, 800])
- ✅ **price tier cutoff** — 3.50x · 10 cross-tier held out · 2 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 169 products = matched 71 + uncontested 92 + held 0 | cross-tier pairs kept VISIBLE: 10
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 92 products claimed uncontested (54% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 0/169 products whose norm_brand's first word isn't in the name

## AI review
- PENDING — spawn the AI review agent over `review_packet.json`, save its JSON to `review_ai.json`, then run `stage6_review.py ingest`.
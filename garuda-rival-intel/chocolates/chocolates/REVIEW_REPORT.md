# RIVAL REVIEW REPORT · chocolates

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 4 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 3.50x dropped 40 cross-tier pairs, but 16 (40%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 3 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. cadbury dairy milk fruit & nut; cadbury dairy milk chocolate b; cadbury dairy milk crackle cho_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 271, 'medium': 96, 'low': 8} · 104 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 333 · engine 313 (diff 20)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±14% · price_tier<=3.50x (size rungs [15, 16, 17, 20, 23, 24, 25, 26, 28, 30, 32, 34, 35, 36, 38, 40, 42, 43, 45, 46, 48, 50, 51, 52, 54, 56, 58, 60, 65, 70, 75, 78, 80, 90, 100, 104, 110, 112, 116, 125, 131, 134, 135, 140, 144, 150, 180, 200, 320, 400, 500])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bar', 'box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 333 products = matched 134 + uncontested 185 + held 6 | cross-tier pairs kept VISIBLE: 40
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 185 products claimed uncontested (56% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 4/333 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review (thinks like skeptical Yash)

- 🔴 **KitKat is shown as a rival of KitKat (brand competing with itself)** — rivals_matched.csv contains 12 KitKat-vs-KitKat pairs, e.g. 'Nestle Kitkat 4 Fingers Choco Coated Wafer Chocolate Bar' vs 'Nestle KitKat 4F Choco Wafer Bar (Product May Vary)', and vs 'Nestle KitKat Chunky Wafer Chocolate'. 11 of the 12 involve the 'KitKat 4F (Product May Vary)' listing, which is the SAME product as KitKat 4 Finger (a mapping/dedup miss), so the engine claims a product competes with itself - the 'Munch vs Munch' absurdity a client spots instantly. Root cause is upstream brand normalization: KitKat was split into FOUR norm_brand values ('kit-kat', 'kitkat', 'nestle kitkat', 'nestle'), so the 'must be a DIFFERENT brand' rival rule never fires. IMPORTANT: the review_packet's sample_rival_pairs are clean and do NOT show this - the sample masks a defect that IS present in the full matched output a client would see.
    → _Fix at the ROOT in the mapping/normalizer engine (not the rival consumer): canonicalize all KitKat surface forms (kit-kat / kitkat / nestle kitkat / bare nestle) to one norm_brand so the different-brand exclusion catches them, and dedup 'KitKat 4F (Product May Vary)' into KitKat 4 Finger. Add a gate guard that fails if any matched pair shares a brand token. Re-run before any stakeholder sees this._
- 🟠 **82 rival pairs are between two products of the SAME parent company (portfolio, not competition)** — rivals_matched.csv has 82 same_company=true pairs (Nestle 74, Mondelez 6, Ferrero 2): e.g. Cadbury 5 Star vs Cadbury Fuse (both Mondelez), KitKat vs Munch (both Nestle), Kinder Bueno vs Hanuta (both Ferrero). Brands differ so the rule technically passes, but a CI client tracking 'who competes with MY 5 Star' would be surprised to see their own stablemate Fuse flagged as a competitor - that reads as internal cannibalization, not rivalry. (The Nestle 74 is inflated by the KitKat brand-split bug above; the 5 Star-vs-Fuse / Kinder-vs-Hanuta cases are the genuine design question.)
    → _Confirm with Yash whether same-parent-company substitutes should be excluded from 'rivals' or shown in a separate 'portfolio/cannibalization' bucket. This is a segmentation/business call - surface and get the label decision, do not silently patch._
- 🟠 **Obscure 'Choc Coin' novelty acts as a repeat rival hub against premium Dairy Milk Silk** — 'Choc Coin Silver Milk Chocolate Candy' appears as the rival in 3 sample pairs, all against premium Silk variants (Ganache, Bubbly, Mousse @ Rs100). Its data row: brand='choc coin', company=BLANK (enrichment could not identify a maker), type=milk_chocolate, flavour=plain, form='bar', 50g, Rs150. The name ('Coin', 'Silver', 'Candy') strongly reads as a foil-wrapped novelty/gifting coin, not a bar - a different product type and occasion from a premium smooth Silk. A Silk brand manager would not accept an unbranded chocolate coin as a competitor. Relevant because trust_clip_form=true, so a wrong form label propagates directly into rivals.
    → _Audit Choc Coin's form/type label (verify against the image) - a 'Coin/Candy' should not be classed as 'bar'. Also treat a blank company as a confidence signal to distrust. Once re-typed, these premium-Silk pairs should drop out._
- 🟠 **price_ratio of 3.5 pairs very different budgets at the premium end** — Decision price_ratio=3.5 lets a bar up to 3.5x the price still count as a same-tier rival. Matched example: Lindt Extra Creamy Dark 80g @ Rs599 vs Didier & Frank 50% Dark @ Rs199 (ratio ~3.0, passes) - a Rs400 absolute gap that does not represent the same-budget shopper a price tier is meant to proxy. The cross-tier holdouts are all >=3.77 and correctly rejected, so only the ~2.5x-3.5x grey zone is affected; both example bars are premium dark so it is defensible here.
    → _Have Yash confirm 3.5x is the right same-tier ceiling for chocolate; consider an absolute-gap cap or a tier-relative band (with a price anchor per tier) so premium bars use a tighter band than impulse bars. Not blocking._
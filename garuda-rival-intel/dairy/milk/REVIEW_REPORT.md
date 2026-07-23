# RIVAL REVIEW REPORT · milk

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **under-grouping (same name+size+pack split into >1 product)** — 4 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
    → _same product not deduped across apps — a grouping-quality issue (POC-grade; production inherits the engine's verified grouping). e.g. amul taaza toned milk; heritage daily health toned mi; nandini toned milk_
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 100, 'medium': 23, 'low': 8} · 31 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 91 · engine 85 (diff 6)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±15% · price_tier<=2.50x (size rungs [65, 200, 250, 450, 500, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'pouch', 'tetra']
- ✅ **price tier cutoff** — 2.50x · 6 cross-tier held out · 0 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 91 products = matched 51 + uncontested 39 + held 0 | cross-tier pairs kept VISIBLE: 6
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 39 products claimed uncontested (43% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **brand-slot sanity (brand appears in the name)** — 0/91 products whose norm_brand's first word isn't in the name
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review (thinks like skeptical Yash)

- 🔴 **Dairy whitener (milk powder) classified as liquid milk and rivalled against liquid milks** — Amulya Dairy Whitener (Pouch) drives ALL 4 cross-tier pairs: as product vs Nandini N Pro High Protein Milk (ratio 9.44), and as rival to Heritage Special Milk (8.23), Heritage Nourish+ Fresh Milk (8.79) and Nandini N Pro High Protein Milk (9.44). Dairy whitener is a shelf-stable powder for tea/coffee that yields many litres per pouch - it is NOT drinkable liquid dairy milk. The 8-9x 'price ratio' is a symptom of comparing powder-per-pouch against liquid-per-500ml, not a real price tier.
    → _Exclude dairy whitener from the liquid-milk subcategory upstream (extract/type classifier); it belongs on a milk-powder/whitener shelf. Never let per-pouch powder prices enter the milk price_ratio logic. Fix the root in the classifier, not by widening the cross-tier band._
- 🔴 **Non-milk probiotic drink present in the milk subcategory** — 'Yakult Light Probiotic Drink' is listed among milk products and shown as an uncontested 'only you'. Yakult is a fermented probiotic shot, not liquid dairy milk. It reads as 'uncontested' only because nothing else in the shelf is a probiotic - the actual defect is that it was mis-shelved into milk at all.
    → _Reclassify Yakult out of liquid-milk into probiotic/health-drinks upstream. An 'only you' that exists purely because a product was put on the wrong shelf is a false differentiation signal, not a genuine one._
- 🔴 **Same product paired as its own rival (mapping/dedup recall miss surfacing in rivals)** — 'Nestle a+ Toned Milk' (tetra, 1000ml, Rs 103.0) is rivalled with 'Nestle a+ Toned Milk' (tetra, Rs 104.0) - identical brand + identical product name + same form + near-identical price. This is the same SKU across two platforms that the mapping engine failed to unify, now surfacing as a competitor of itself. A shopper never cross-shops a product against itself (the Sprite-vs-Sprite absurdity).
    → _Fix at the mapping stage: unify identical brand+normalized-name+form+size listings across platforms before rival mapping runs. Add a rival guard that blocks any pair where brand + normalized name + form + size all match._
- 🟠 **Standardised milk mislabelled as type 'full_cream_milk', so full-cream shows a rival on a wrong type match** — 'Arokya Standardized Fresh Milk | Pouch' is the rival to both 'Godrej Jersey Full Cream Fresh Milk | Pouch' and 'Heritage Full Cream Milk', all tagged type=full_cream_milk. Standardised milk (~4.5% fat) is a distinct fat tier from full cream (~6%). These pairs passed the gate on a type mislabel, not a true type match. Note the same confusion in 'Amul Gold Homogenised Standardised Full Cream Milk', whose own name mixes 'Standardised' and 'Full Cream'.
    → _Give 'standardised' its own type in the classifier. Full-cream buyers may accept standardised as an adjacent tier, but it must be labelled correctly so the fat-tier gap is visible to the client rather than hidden inside 'full_cream_milk'._
- 🟠 **Two unrelated functional milks matched only because both fell into the 'other' catch-all type** — 'Heritage Special Milk' (pouch, 450ml, type=other) is rivalled with 'Nandini N Pro High Protein Milk' (pouch, type=other). 'other' is a catch-all, not a real type; a premium standardised-style milk and a protein-fortified functional milk are different products lumped together. Matching WITHIN 'other' means the type gate did no real work here.
    → _Audit everything the classifier dumps into 'other' and suppress (or HOLD) rival matching between two 'other' products until a real type is assigned. Blank/held beats a wrong rival._
- 🟠 **Possible false 'only you' - full-cream milk marked uncontested while other full-cream brands found rivals** — 'Amul Gold Homogenised Standardised Full Cream Milk' appears twice in sample_uncontested (strong 'only you'), yet Godrej Jersey Full Cream and Heritage Full Cream both found rivals on the same shelf. If Amul Gold is a comparable pouch and size, 'only you' is a recall miss; it is legitimate only if its form/size (e.g. a 1L tetra) genuinely has no full-cream counterpart in the set. The packet does not give Amul Gold's form/size, so this must be verified, not assumed.
    → _Check Amul Gold's form + size against the full-cream cohort (Godrej Jersey, Heritage). If a same-form, same-size-band full-cream rival exists, the 'only you' is false and must be revoked - telling a client 'no competitor' when one exists is worse than showing none._
- 🟠 **Organic premium milk rivalled with regular milk as same-tier** — 'Amul Cow Milk' (1L tetra, Rs 78.0) is paired both ways with 'Akshayakalpa Organic Cow Milk' (1L tetra, Rs 135.0), ratio 1.73 - inside the 2.5 price band, so treated as same-tier. Both are plain 1L tetra cow milk so the pair is defensible, but organic is a distinct premium segment and a Rs 78 regular-milk shopper may not cross-shop a Rs 135 organic.
    → _Add an 'organic' segment flag so organic<->regular surfaces as a cross-segment rival rather than same-tier, even when the price ratio is under 2.5._
- 🟠 **Same product name lands in three different buckets (rival, uncontested, cross-tier)** — 'Heritage Special Milk' appears as a rival (pouch, 450ml vs Nandini N Pro), in sample_uncontested ('only you'), and in sample_cross_tier (vs Amulya Dairy Whitener). This is likely different SKUs/sizes, but a single listing being both 'uncontested' and 'has a rival' would be contradictory.
    → _Confirm these are distinct SKUs (by size/form). If the same listing is simultaneously 'uncontested' and rivalled, reconcile the state before publishing._
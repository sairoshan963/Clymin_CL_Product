# RIVAL REVIEW REPORT · soft-drinks

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 0 medium.

## Deterministic audit (encoded rules + decisions)

- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=True · size_band=±16% · price_tier<=2.50x (size rungs [160, 180, 200, 225, 250, 300, 320, 330, 400, 500, 600, 750, 1000, 1250, 2000, 2250])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['bottle', 'can']
- ✅ **price tier cutoff** — 2.50x · 30 cross-tier held out · 2 borderline (healthy)
- ✅ **no silent drops (every product bucketed)** — 347 products = matched 105 + uncontested 237 + held 0 | cross-tier pairs kept VISIBLE: 30
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 237 products claimed uncontested (68% of shelf)
    → _if this % looks high, spot-check a few — an 'only you' shown to a client must be true_
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **label confidence (type/flavour are AI labels)** — confidence: {'high': 373, 'medium': 23, 'low': 1} · 24 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- ✅ **brand-slot sanity (brand appears in the name)** — 1/347 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **grouping vs engine (POC-grade check)** — ours 347 · engine 349 (diff 2)
- ✅ **form coverage (no silent regression)** — 100% resolved · high-water 100%

## AI review (thinks like skeptical Yash)

- 🔴 **Single vs multipack rivals compared on TOTAL price, not per-unit** — Shown rival pairs mix single SKUs with multipacks and display raw pack prices, producing misleading (even inverted) deltas. Pair 9: 'Pepsi Soft Drink Bottle' 750ml @ Rs.94 is shown vs 'Coca-Cola Soft Drink (750 ml) - Pack of 4' @ Rs.155 - but Rs.155 buys 4 bottles (Rs.38.75 each), so the rival is ~59% CHEAPER per unit while the table makes Coke look 65% pricier. Same pattern: pair 2 (single 300ml can Rs.74 vs 'Pepsi Zero Sugar - Pack of 2' Rs.79) and pair 10 ('Limca ...Pack of 4' Rs.155 vs single 'Sprite Soft Drink Bottle' Rs.132). A client who does the per-unit math will not trust the price column.
    → _Normalize to per-unit / price-per-100ml before pairing AND before showing any price delta. Either pair like pack-counts only, or convert multipacks to unit price so the delta reflects what a shopper actually pays per bottle/can._
- 🔴 **Genuine same-tier rivals wrongly held out as 'different price tier'** — Several cross_tier hold-outs are textbook competitors separated only by an inflated price ratio that comes from size/pack differences, not real premium-vs-value positioning. 'Pepsi Zero Sugar' vs 'Coca-Cola Light' (ratio 5.1) and '7UP Zero Sugar Soft Drink Can' vs 'Sprite Zero Lemon Diet Soft Drink Can' (ratio 3.76) are same flavour + same sugar-tier + different brand. Two mainstream diet colas cannot be 5x apart at equal size, so the ratio is a size/pack artifact (same root as finding 1). Presenting 'Coke Diet and Pepsi Zero are not competitors' would embarrass in front of any beverage client - these are the most obvious rivals on the shelf.
    → _Compute the price-tier ratio on per-unit / size-matched prices so the 2.5x cut reflects positioning, not pack count. Re-run these pairs after normalization; they should return as rivals._
- 🟠 **Implausible single-unit prices point to mislabeled pack/size data** — '7UP Zero Sugar Soft Drink Can' is listed as a 330ml single at Rs.143 (~Rs.43/100ml, roughly 8x the normal ~Rs.5/100ml) - almost certainly a multipack price tagged as a single can. That one bad value does double damage: it wins the match in pair 11 (vs 'Sprite Lemon Plus + Zero Sugar' Rs.189) AND pushes it >2.5x against the ~Rs.38 'Sprite Zero Lemon Diet' can, forcing a real rival into cross_tier (finding 2). 'Pepsi Soft Drink Bottle' 750ml @ Rs.94 is similarly high for a single. Bad source prices are silently steering both inclusion and exclusion.
    → _Add a per-unit price sanity guard (flag any single priced far above the shelf's per-ml norm) and verify pack_size/pack_count before pricing. Route flagged rows back for a scrape recheck rather than matching on them._
- 🟠 **Functional / prebiotic sodas matched to mainstream sugary drinks; sugar-tier facet not applied** — Pair 1 matches 'Plix Apple Aura Fizzy Prebiotic Soda' (a zero-sugar, low-calorie functional prebiotic soda) to 'Appy Fizz Sparkling Drink - Apple Flavoured' (a full-sugar mainstream apple fizz) purely on flavour=apple, ignoring the sugar-tier/functional gap. Meanwhile 'Paper Boat Prebiotics Soda' and 'Plix Watermelon ... Zero Sugar | Prebiotics' are called uncontested. So the emerging prebiotic-soda niche is handled inconsistently: matched to sugary drinks in one case, declared 'only you' in others. A health-brand manager (Plix/Paper Boat) would reject Appy Fizz as a competitor and would also dispute the 'only you' claim while other prebiotic sodas sit on the same shelf.
    → _Add a sugar-tier / functional-segment facet so zero-sugar prebiotic sodas group with each other, not with full-sugar mainstream drinks. Re-evaluate the prebiotic-soda uncontested claims once the facet exists._
- 🟠 **Off-category items in the soft-drinks shelf inflate 'uncontested'** — Part of the uncontested list is 'only you' because the item is not really a carbonated soft drink: 'Jimmy's Mint Mojito Cocktail Mix - Pack of 4' is a cocktail mixer, and several are flavoured sparkling waters (Schweppes cranberry, Jimmy's peach). Their 'no rival' status reflects being off-category rather than genuinely uncontested, and a client may ask why a cocktail mixer appears in a soft-drinks report.
    → _Confirm subcategory scope with the shelf definition; consider splitting mixers / sparkling waters into their own segment so 'uncontested' means 'no CSD rival' rather than 'wrong shelf'._
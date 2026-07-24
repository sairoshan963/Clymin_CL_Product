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
- ✅ **form coverage (no silent regression)** — 62% resolved · high-water 62%

## AI review (thinks like skeptical Yash)

- 🔴 **Category leader shown as 'only you' (false uncontested)** — 'Nutella Hazelnut Chocolate Spread with Cocoa' sits in sample_uncontested. Nutella is the market leader in choco-nut spreads, yet the same shelf carries Hershey's Cocoa-Almond and Sundrop Cocoa-Almond (matched to each other as 'almond') plus Beanly and Nutella & Go ('hazelnut'). Nutella is left uncontested almost certainly because (a) the flavour facet splits 'almond' vs 'hazelnut', leaving its only same-flavour peers as same-brand 'Nutella & Go' (self) and the tiny 52g 'Beanly' pack, and (b) Beanly falls outside the 3.5x price band. Telling a client 'Nutella has no competitor' is self-evidently wrong and would burn trust immediately.
    → _Treat almond/hazelnut chocolate-nut spreads as cross-shoppable at the chocolate_spread type level (do not gate the leader out on almond-vs-hazelnut), and/or widen the band so Nutella picks up Hershey's and Sundrop. Re-check Nutella's rival set before publishing._
- 🔴 **False 'only you' caused by multipack (Pack of 2) exclusion** — 'Wingreens Farms Tandoori - Flavoured Mayonnaise - Pack of 2' is listed uncontested, but tandoori mayo is clearly a contested flavour here: 'Dr. Oetker FunFoods Tandoori Mayonnaise' <-> 'Veeba Tandoori Mayonnaise | Veg' are matched. The 'Pack of 2' almost certainly failed the size/pack gate against single-pack tandoori mayos, producing a false 'only you'. Same pattern on 'Wingreens Farms Chipotle Flavoured Mayonnaise - Pack of 2'.
    → _Normalise multipacks to per-unit before size/pack gating so the Wingreens Pack-of-2 tandoori matches Dr. Oetker/Veeba tandoori. Audit every '- Pack of N' SKU currently sitting in uncontested._
- 🟠 **Third same-flavour product left uncontested** — 'Earthen Story Organic Gulkand' is in sample_uncontested, yet 'Urban Platter Gulkand' <-> 'Kapiva Organic Gulkand' are matched (other_spread / rose). Earthen Story and Kapiva are both organic gulkand and should be rivals; a third same-type, same-flavour SKU sitting uncontested points to a grouping or price-band miss, not a genuine 'only you'.
    → _Verify why Earthen Story gulkand did not match Kapiva/Urban Platter (likely price-band); if reasonable, group them so no gulkand is falsely 'only you'._
- 🟠 **Flavour facet conflates berry-medley with tropical mixed-fruit** — 'Darbo Forest Berries Fruit Jam' is tagged flavour 'mixed_fruit' and matched to 'Kissan Mixed Fruit Jam' and 'Surabhi Mix Fruit Jam'. Forest/wild berries (blackberry, blueberry, raspberry) is a different flavour profile from Indian 'Mixed Fruit' jam (mango/apple/pineapple blend). These are not like-for-like flavour rivals; a Darbo brand manager would not call Kissan Mixed Fruit a flavour-level competitor.
    → _Split a 'mixed_berry / forest_berry' flavour out of 'mixed_fruit' so berry-medley jams do not match tropical mixed-fruit jams._
- 🟠 **Cross-tier pairs exceed the stated 3.5x price band** — decisions.price_ratio is 3.5, but every sample_cross_tier ratio is above it: 'Repeat Gud Vegan Mayonnaise' <-> 'Wingreens Farms Veg Mayo' at 5.11x, 'Darbo Forest Berries Fruit Jam' <-> 'Surabhi Mix Fruit Jam' at 4.67x, 'Kissan Mixed Fruit Jam' <-> 'The Gourmet Jar Raspberry Strawberry Preserve' at 4.47x. Either the 3.5 band is not being enforced, or cross_tier reports raw price while the gate uses price-per-size. A 5x price gap (Repeat Gud vs Wingreens) is a weak substitute claim to put in front of a client.
    → _Reconcile the number: confirm whether the 3.5 gate is per-gram or raw price, make cross_tier respect it, and reconsider whether ~5x pairs belong in a 'rival' set versus a separate 'adjacent tier' bucket._
- 🟠 **Egg vs eggless/veg mayo collapsed under 'regular'** — 'Dr. Oetker FunFoods Egg Mayonnaise Classic' <-> 'Veeba Veg Mayonnaise Eggless' are matched with flavour 'regular'. In India veg/egg is a hard dietary split; a vegetarian buyer will not substitute egg mayo, so this is at best a one-directional substitute. The 'regular' facet hides the egg/veg distinction.
    → _Add an egg/veg (dietary) facet on mayonnaise so egg mayo and eggless veg mayo are surfaced as adjacent rather than identical substitutes._
- 🟠 **Possible single-vs-multipack price comparison** — 'Beanly Choco Hazelnut Spread with Pretzel Sticks' (52g, Rs.99) <-> 'Nutella & Go! Hazelnut Spread with Breadsticks' (Rs.306). Rs.306 is far above a single Nutella & Go pack (~Rs.100-150) and suggests a multipack; comparing a single 52g Beanly to a Nutella & Go multipack inflates the displayed price delta to ~3x when per-unit prices are likely similar.
    → _Verify Nutella & Go pack count/size and normalise to per-unit before showing the price delta._
- 🟠 **Rival sizes missing - size_band unverifiable** — The packet omits rival sizes, so the 0.168 size band cannot be checked. Example: 'Hellmann's Veg Mayonnaise' (800g) <-> 'Wingreens Farms Premium Veg Mayonnaise' (size blank). An 800g jar vs a typical ~450g Wingreens pack would breach a +/-16.8% band, but it cannot be confirmed from the packet.
    → _Include rival net size in the review packet so size-band adherence is auditable._
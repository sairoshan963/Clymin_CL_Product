# RIVAL REVIEW REPORT · cookies

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.00x dropped 76 cross-tier pairs, but 36 (47%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 174, 'medium': 140, 'low': 23} · 163 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 302 · engine 316 (diff 14)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±22% · price_tier<=2.00x (size rungs [12, 30, 34, 40, 45, 50, 55, 60, 68, 70, 75, 80, 83, 86, 90, 100, 105, 112, 113, 120, 125, 128, 140, 150, 160, 167, 170, 180, 200, 225, 250, 300, 396, 400, 444, 450, 488, 526, 562, 827, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 302 products = matched 116 + uncontested 141 + held 22 | cross-tier pairs kept VISIBLE: 76
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 141 products claimed uncontested (47% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/302 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 96% resolved · high-water 96%

## AI review (thinks like skeptical Yash)

- 🔴 **Product shown as its own rival (same-product dedup miss)** — Two 'rival' pairs are the SAME product listed under two names, not two competitors. (a) 'Sunfeast Mom's Magic Shines Butter Cookies' (pouch, 128g, Rs34) vs 'Shines Glazed Butter Cookies by Sunfeast Mom's Magic' (pouch, Rs33) - identical brand, sub-line and size, just reworded name. (b) 'Britannia Good Day Chunkies Chocolate Chip Cookies' (box, 75g, Rs37) vs 'Britannia Good Day Chunkies Chocochip Cookies' (box, Rs40) - same product, only 'Chocolate Chip' vs 'Chocochip' spelling differs (shown in both directions, pairs 9 and 12). A shopper would never see these as competitors - this is Sprite-vs-Sprite.
    → _Fix upstream: stage-3.5 dedup / mapping engine should have merged these listings into one product before the rival stage ran. Do not patch in the rival consumer. Add a guard that blocks a same-brand + same-normalized-name + same-size pair from ever being emitted as a rival._
- 🔴 **Functional/protein cookies matched to mainstream indulgence cookies** — 'Protein Chef High Protein Oats Chocolate Chip Cookies Gluten Free' (box, 60g, Rs99) is shown as a rival of 'Parle Hide & Seek Milano Choco Chip Cookies' (box, Rs29) - a fitness/gluten-free product at 3.4x the price of a mass-market indulgence cookie. The same pattern appears in 'The Baker's Dozen Chocolate Chip Cookies' vs 'RiteBite Max Protein No Maida 7 Grains 10g Protein Cookies'. A protein/health-cohort buyer does not cross-shop Parle Milano, and a Milano buyer does not reach for a Rs99 60g protein cookie.
    → _Treat protein/high-protein/gluten-free functional cookies as a distinct segment (add a 'functional' flag/type facet) and do not rival them against standard indulgence cookies. Surface to Roshan for a segment rule._
- 🔴 **False 'only you' - Britannia Good Day Cashew Cookies marked uncontested** — 'Britannia Good Day Cashew Cookies' is in the uncontested (no-rival) list, yet the packet itself shows a crowded cashew-cookie shelf: 'Parle 20-20 Gold Cashew Cookies', 'Sunfeast Mom's Magic Cashew & Almond Cookies' (pouch, 183g), and even Good Day's own 'Cashew Cookies Family Pack'. Same type, same flavour, same pouch form all present. Telling the client 'you are alone' here is the most expensive error possible if false.
    → _Verify why it did not match - most likely the 15.5% size band isolated this specific SKU. If so, confirm the band is intended; otherwise it should rival Parle 20-20 Gold / Sunfeast Mom's Magic cashew._
- 🟠 **False 'only you' from type-label split on choco-filled products (cream_biscuit vs cookie)** — 'Sunfeast Dark Fantasy Choco Fill Cookies' and 'Britannia Pure Magic Chocolush Choco Filled Cookies' are both marked uncontested. But in the pairs, 'Sunfeast Dark Fantasy Choco Fills Chocolate Biscuit Pack' matched 'Parle Hide & Seek Milano Centre Filled Cream Biscuits' under type 'cream_biscuit'. The choco-filled segment is being split across type='cream_biscuit' and type='cookie', so the cookie-labelled filled products find no rival even though Milano / Chocobakes / Dark Fantasy filled are direct competitors.
    → _Reconcile the type facet for centre-filled products so 'Choco Fill(s)' items land in one comparable pool. Then re-run - these should not be uncontested._
- 🟠 **False 'only you' - Haldiram's Heaven Kaju Bakery Cookies uncontested** — 'Haldiram's Heaven Kaju Bakery Cookies' is listed uncontested, yet its own sibling 'Haldiram's Heaven Kaju Pista Bakery Cookies' (box, 200g) matched 'Unibic Swaadesi Kaju Bakery Biscuits' in the pairs. The plain-kaju version should also rival the Unibic kaju bakery cookie - both are premium kaju bakery box cookies.
    → _Check the size/price band for the plain-kaju SKU; it most likely should carry Unibic Swaadesi Kaju as a rival._
- 🟠 **Cross-tier pairs an everyday health cookie with a festive gift hamper** — Cross-tier match: 'Right Shift Jaggery Ragi 0% Maida Cookies (With Nuts and Seeds)' vs 'The Baker's Dozen Stories Sweet Celebration Hamper Biscuits Gift Pack' (ratio 4.15). These are not the same product at two price tiers - one is a daily-consumption ragi health cookie, the other is an assorted festive gift hamper (a different occasion and product entirely). The type/flavour tag that linked them (nuts/mixed) is too coarse.
    → _Exclude gift-hamper / celebration assortment SKUs from the everyday-cookie rival pool (occasion facet), or require a tighter type match before allowing a cross-tier pairing._
- 🟠 **Decision: price_ratio 3.5 is too wide for 'same tier'** — With price_ratio=3.5 as the same-tier ceiling, a Rs29 mass cookie and a Rs99 premium cookie (3.4x) are treated as same-tier rivals - exactly what let Protein Chef (Rs99) sit next to Parle Milano (Rs29). A 3.5x price gap almost always signals a different segment (mass vs premium/functional), not the same tier.
    → _Tighten the same-tier price_ratio for cookies (e.g. ~2x) so large price gaps route to cross_tier instead of being shown as direct same-tier rivals. Confirm value with Roshan/Yash._
- 🟠 **Possible false 'only you' - Sunfeast Baked Creations Rich Choco Chip** — 'Sunfeast Baked Creations Rich Choco Chip Cookies - Pack of 3' is uncontested, but choco-chip is the most crowded flavour in this shelf (Unibic, Cadbury Chocobakes, Good Day Chunkies, Parle Milano all present). A no-rival claim in the busiest flavour warrants a check; the 'Pack of 3' total weight may be over-isolating it via the 15.5% size band.
    → _Verify the size band did not wrongly isolate the pack-of-3 total weight; consider comparing on per-unit size for multipacks._
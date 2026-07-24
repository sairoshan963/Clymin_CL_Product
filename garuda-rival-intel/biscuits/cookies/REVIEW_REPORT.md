# RIVAL REVIEW REPORT · cookies

Independent correctness audit (stage 6) — read this BEFORE reviewing. 0 high · 3 medium.

## Deterministic audit (encoded rules + decisions)

- 🟠 **price tier cutoff — borderline drops** — price cutoff 2.00x dropped 98 cross-tier pairs, but 46 (47%) are borderline (just above the cutoff)
    → _the ratio is a PROXY sitting in a dense region; the real fix is the tier attribute (Yash-gated). Note before showing._
- 🟠 **label confidence (type/flavour are AI labels)** — confidence: {'high': 174, 'medium': 140, 'low': 23} · 163 low/medium
    → _AI labels are not web-verified; the AI pass should spot-check a sample_
- 🟠 **grouping vs engine (POC-grade check)** — ours 302 · engine 316 (diff 14)
    → _our attribute grouping diverges from the engine's; POC-grade — production should inherit the engine's verified grouping_
- ℹ️ **per-shelf decisions (for your eyes)** — form_matters=True · trust_clip_form=False · size_band=±22% · price_tier<=2.00x (size rungs [12, 30, 34, 40, 45, 50, 55, 60, 68, 70, 75, 80, 83, 86, 90, 100, 105, 112, 113, 120, 125, 128, 140, 150, 160, 167, 170, 180, 200, 225, 250, 300, 396, 400, 444, 450, 488, 526, 562, 827, 1000])
- ✅ **form gate (no bottle/pouch/tin mixing)** — form_matters=TRUE · 0 matched pairs with mismatched/blank form (must be 0) · forms present: ['box', 'pouch', 'tin']
- ✅ **no silent drops (every product bucketed)** — 302 products = matched 120 + uncontested 128 + held 20 | cross-tier pairs kept VISIBLE: 98
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 128 products claimed uncontested (42% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/302 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 96% resolved · high-water 96%

## AI review (thinks like skeptical Yash)

- 🔴 **Flagship choco-filled cookie shown as 'only you' while its own sibling is matched in this same packet** — sample_uncontested lists 'Sunfeast Dark Fantasy Choco Fill Cookies' as uncontested. But in this same packet (pairs 1 and 6) the near-identical sibling 'Sunfeast Dark Fantasy Choco Fills Chocolate Biscuit Pack' (box, typed cream_biscuit) IS paired with 'Britannia Pure Magic Chocolush Choco Filled Cookies' - the textbook competitor of Dark Fantasy in the choco-filled segment (Cadbury Chocobakes is another). Dark Fantasy Choco Fill is one of India's most mainstream cookies, so an 'only you' claim here is client-embarrassing and, per 'single must be earned', must be HELD, not asserted, while a plausible counterpart is unresolved. The name split ('Choco Fill Cookies' vs 'Choco Fills ... Biscuit Pack') points to a type/form bucket split (cookie vs cream_biscuit, and possibly pouch vs box) stranding this variant away from Pure Magic.
    → _Do NOT publish this 'only you' - hold and verify the SKU's type/form/size. If the two Dark Fantasy variants are one product family split across cookie/cream_biscuit (or box/pouch), fix the type-labeller at the ROOT so both reconcile against Pure Magic Chocolush, re-run, and add a regression test. Only if it is a genuine size/pack outlier with no in-band rival should it stay uncontested - and then confirm explicitly._
- 🟠 **Same cross-tier pair carries two conflicting price ratios (2.25 and 4.5)** — sample_cross_tier lists 'Britannia Good Day Cashew Cookies' vs 'Sunfeast Mom's Magic Cashew Almond, Ghee Roasted Nuts' twice - once at ratio 2.25 and once at 4.5 (both tier=cheaper). Two ratios for the same named pair, almost exactly 2x apart, suggests the price comparison runs on PACK price rather than per-unit / per-gram (a small Good Day SKU and a large one both compared to the same rival). The visible outcome here is 'held', which is safe, but if tiers are set on un-normalized pack price then the reverse error is live: a genuinely same-tier rival can be wrongly held as cross-tier - a hidden recall miss, which is the dangerous direction.
    → _Confirm the price ratio is computed per-unit / per-gram before tier assignment. If it is pack-price, normalize and re-run tiering, then verify this pair collapses to a single ratio._
- 🟠 **Same-company different-brand pair (portfolio judgment, not a bug)** — sample_rival_pairs #12 pairs 'Britannia Tiger Krunch Choco chips Cookies' (value/mass line, 400g at Rs.67 = ~Rs.0.17/g) with 'Britannia Good Day Choco chip Cookies' (premium, Rs.102). Both are Britannia sub-brands, so this is a portfolio / cannibalization view rather than external competition. Per the rival-review rule this is a portfolio judgment, not a self-rival bug - noted LOW only. (Also worth noting Tiger is a deliberate value tier vs Good Day premium; the ratio band still treats them as same tier.)
    → _Acceptable. Optionally label intra-company pairs distinctly so the client reads them as cannibalization signal, not cross-company rivalry. No engine change required for the POC._
- 🟠 **'digestive' used as a type/flavour for a jaggery whole-wheat bakery biscuit** — sample_rival_pairs #9 pairs 'Karachi Bakery Gur Atta Biscuit' (box, Rs.285) with 'Tiffany Digestive Wheat Biscuit' (box, Rs.196), both typed 'digestive' with flavour 'digestive'. Gur Atta is a jaggery whole-wheat artisanal biscuit, not a classic bran/wheat digestive, and 'digestive' is a type facet rather than a flavour. Both are premium whole-wheat 'healthier' biscuits at comparable price (ratio 1.45), so the pairing itself is reasonable and not absurd - only the label is a stretch.
    → _Tidy the labelling so digestive is a type facet and flavour carries the real note (jaggery/atta); keep the match. Low priority._
- 🟠 **Premium multipack matched to a 'Combo' with a possible size-parse anomaly** — sample_rival_pairs #3 pairs 'The Baker's Dozen Chocolate Chip Cookies - Pack of 2' (pouch, 60g, Rs.119) with 'UNIBIC Choco Chip Flavoured Biscuits | Trans Fat-Free Combo' (Rs.90). 60g for a premium Pack-of-2 looks like a size-parse anomaly (~30g/unit), and a 'Combo' can bundle mixed items, which would make a per-unit flavour comparison unsafe. Flavour tags agree (choco_chip) so it is not absurd, just worth a spot-check.
    → _Verify the 60g size parse for The Baker's Dozen and confirm the UNIBIC 'Combo' is single-flavour choco chip before treating this as a clean per-unit rival._
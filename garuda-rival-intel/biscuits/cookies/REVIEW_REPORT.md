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
- ✅ **no silent drops (every product bucketed)** — 302 products = matched 114 + uncontested 130 + held 22 | cross-tier pairs kept VISIBLE: 98
- ✅ **no self / same-brand rival** — 0 pairs (must be 0)
- ✅ **'only you' (uncontested) is a claim — review the count** — 130 products claimed uncontested (43% of shelf)
- ✅ **no false 'only you' (uncontested reconciled vs cross-tier)** — 0 products claimed uncontested yet appear as someone's cross-tier peer (must be 0)
- ✅ **under-grouping (same name+size+pack split into >1 product)** — 0 exact duplicates (same name+size+pack) exist as >1 product; 0 have a copy shown 'uncontested' (a false single)
- ✅ **brand-slot sanity (brand appears in the name)** — 1/302 products whose norm_brand's first word isn't in the name
    → _sample these — a brand that isn't in the name may be a slot/normalisation error (check G)_
- ✅ **form coverage (no silent regression)** — 96% resolved · high-water 96%

## AI review (thinks like skeptical Yash)

- 🔴 **Same-company own-portfolio pair shown as a rival** — sample_rival_pairs #12 lists 'Britannia Tiger Krunch Choco chips Cookies' (pouch, 400g, Rs.67) as a rival of 'Britannia Good Day Choco chip Cookies' (pouch, Rs.102). Both product names literally begin with 'Britannia' - Tiger (Tiger Krunch) and Good Day are two Britannia sub-brands, i.e. the same company. The rival rule requires a DIFFERENT brand; a shopper 'switching' Britannia-to-Britannia is not competition. This is the classic brand-slot / self-rival bug: the sub-brand is being treated as the brand instead of the parent 'Britannia'. A Britannia client would instantly distrust the shelf. It is the only same-company pair in the 12 sampled - the other 11 are all cross-company and genuine.
    → _Add a parent-COMPANY guard (resolve Tiger/Tiger Krunch/Good Day/Pure Magic/NutriChoice -> Britannia) so two SKUs sharing a parent can never be paired - HOLD them instead. Fix at the engine brand-hierarchy root, re-run, and add a regression test asserting this exact pair is held. Re-audit the full rival set for other portfolio leaks (ITC/Sunfeast, Parle families)._
- 🟠 **Flagship choco-filled cookie marked 'only you' while its own sibling is matched in the same packet** — sample_uncontested lists 'Sunfeast Dark Fantasy Choco Fill Cookies' as uncontested. But in this same packet (pairs 1 and 6) the near-identical sibling 'Sunfeast Dark Fantasy Choco Fills Chocolate Biscuit Pack' (box, typed cream_biscuit) IS matched to 'Britannia Pure Magic Chocolush Choco Filled Cookies' - the textbook competitor of Dark Fantasy in the choco-filled segment (Cadbury Chocobakes is another). Dark Fantasy Choco Fill is one of India's most mainstream cookies, so an 'only you' claim is a false-positive risk. The name difference ('Choco Fill Cookies' vs 'Choco Fills ... Biscuit Pack') points to a type/form label split (cookie vs cream_biscuit, pouch vs box) stranding this variant in a different bucket. It is possible this is a genuinely different single-serve SKU with no size-matched rival, so verify before asserting.
    → _Do NOT publish this 'only you' until verified. Check the SKU's type/form/size: if the two Dark Fantasy variants are the same product family split across cookie/cream_biscuit or box/pouch, fix the type-labeller at the root so both reconcile against Pure Magic Chocolush. If it is a real size/pack outlier, keep uncontested but confirm explicitly._
- 🟠 **form_matters gates on packaging (box/pouch/tin), which may fragment the same cookie across pack formats** — forms_present is box / pouch / tin - packaging formats, not a hard product difference the way can-vs-bottle is for a drink. A shopper cross-shops the same choco-fill/cashew cookie whether it is pouched or boxed, so a strict box-vs-pouch gate can create false 'only you' claims (the plausible root cause of the Dark Fantasy split above). Note: gating a TIN (gift/festive Danish-style) apart from an everyday pouch is defensible - that is a genuine occasion/tier difference - so this is not a blanket 'turn it off', only a concern about box-vs-pouch of the same product.
    → _This is a per-shelf judgment - confirm with Roshan/Yash. Consider merging box+pouch for cookies (keeping tin separate), then measure how many false 'only you' claims collapse. Decide with data, not by assertion._
- 🟠 **'digestive' type label applied to a jaggery whole-wheat bakery biscuit** — sample_rival_pairs #9 pairs 'Karachi Bakery Gur Atta Biscuit' (box, Rs.285) with 'Tiffany Digestive Wheat Biscuit' (box, Rs.196), both typed 'digestive'. Gur Atta is a jaggery whole-wheat artisanal bakery biscuit, not a classic bran/wheat digestive. Both are premium whole-wheat 'healthier' biscuits at comparable price (ratio 1.45) so the pairing is reasonable and not absurd, but the 'digestive' label on the Karachi item is a stretch a picky client could notice.
    → _Verify the 'digestive' type label for Gur Atta; if it is really an artisanal-atta type, keep it distinct from true digestives. Low priority - the match itself stands._
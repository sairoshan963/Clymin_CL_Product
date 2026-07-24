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
- ✅ **form coverage (no silent regression)** — 82% resolved · high-water 82%

## AI review (thinks like skeptical Yash)

- 🔴 **Combo/bundle SKUs listed as rivals (price & size not comparable)** — Three rivals are multi-item bundles, not single cereal packs: (1) 'Kellogg's Corn Flakes & Nandini Milk Combo' (₹185) matched to 'Kwality Corn Flakes Original' 1200g ₹228 — the combo bundles milk; (2) 'Kellogg's Almonds & Honey Corn Flakes + Pringles Scorchin’ Red Hot Chilli Potato Chips Combo' (₹135) matched to 'Kellogg's Corn Flakes Real Almonds & Honey 168g' — bundles potato chips AND is essentially the same Kellogg's honey corn flakes (near self-rival); (3) 'Kwality Multigrain Chocos & Cereal Combo Pack' (₹48) matched to 'Nestle Munch Choco Fills Cereal' 100g ₹60. Combos carry no clean size and their price includes non-cereal items, so any price-delta / substitutability claim is invalid.
    → _Filter combo/bundle SKUs (name contains 'combo', '+', '& Milk', chips) upstream before rival matching, or at minimum exclude them from price-delta output; the Pringles one should also be caught as a same-brand self-rival._
- 🔴 **Non-cereal biscuit matched as a cereal rival (category mislabel)** — 'Parle Hide & Seek Fills' (₹121) is matched as a rival of 'Kellogg's Multigrain Chocos Moons & Stars' (168g, ₹97) under type flakes_other / chocolate. Hide & Seek Fills is a centre-filled chocolate BISCUIT/cookie, not a breakfast cereal — it should not be in the corn-flakes/breakfast-cereals subcategory at all. It is not a substitute for a kids' chocolate cereal.
    → _Drop the pair and check upstream ingest/classification — a biscuit leaking into breakfast-cereals is a mapping error worth logging to the engine backlog._
- 🟠 **Price band too wide (~3x) creates cross-tier rivals across budget segments** — price_ratio is 3.02, so products up to 3x apart in price are called rivals. All three cross-tier pairs sit exactly at the 3.02 cap: premium 'Little Joys Millet Chocos Crunch' (₹299/250g) and 'Slurrp Farm Choco Crunch' matched to 'Sundrop Choco Fills Multigrain Kids Cereal' at ~1/3 the price. A ₹299 premium kids cereal and a value one ~₹100 serve different budget shoppers — a brand manager would not call these direct competitors.
    → _Re-check whether 3.02 is defensible for cereals (looks inherited, not data-derived); consider a tighter band or tag these as aspirational/cross-tier rather than direct rivals so the client isn't shown a 3x price gap as head-to-head._
- 🟠 **Possible unwarranted 'only you' among chocolate chocos (recall inconsistency)** — Nearly identical chocolate flakes are treated inconsistently: 'Kellogg's Multigrain Chocos | More Chocolatey' and 'Kwality Multigrain Choco Flakes' are contested, yet 'Kellogg's Multigrain Chocos Multigrain Energy | More Chocolatey | Power Of 5 Nutrients Protein' and 'Kwality Choco Flakes - Made With Whole Wheat Zero% Maida' appear in the uncontested/'only you' list. (Note: 'Kellogg's Choco Fills Kids Cereal (Caramel Flavour)' being uncontested is correct — caramel flavour genuinely separates.) An undeserved 'only you' overstates the client's uniqueness.
    → _Verify whether these are true 'only you' or a size/price-band recall miss; if similar chocolate chocos exist, they should contest each other._
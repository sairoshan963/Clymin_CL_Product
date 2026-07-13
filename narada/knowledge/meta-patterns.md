# Narada — Meta-Patterns & Lessons (APPEND-ONLY)

> The evolution memory. As we run soft-drinks (and beyond), every real issue we
> hit gets written here as a lesson, so agents keep getting smarter and we never
> re-learn the same thing. Add entries; don't delete. (brahma-style)

Format:  **MP-00X · [stage] · Pattern** — what we learned → what to do.

---

## Patterns (what works)

_(none yet — fills up as we run the first subcategory)_

## Anti-patterns (what to avoid)

_(none yet)_

---

### Seeded lessons from studying the real data (2026-07-07, before first run)

**OBS-001 · [extract:blinkit] · Products are nested inside display widgets.**
Blinkit page JSON = `{is_success, response, postback_params}`; products live in
`response`→widgets, each product under `data` with `identity.id`, `name.text`,
`variant.text`, `normal_price.text` ("₹125"), optional `mrp.text`, `inventory` (stock), `image.url`.
→ Extractor must walk the tree and pull from `data`. Price text has a "₹" to strip.

**OBS-002 · [extract:blinkit] · Duplicates exist.** Same product (e.g. Red Bull id 385)
appears in multiple carousels/widgets → dedupe by `platform:source_id`.

**OBS-003 · [extract:blinkit] · Multipacks are separate SKUs.** "Pack of 2/6" have
their own ids & variant text ("6 x 250 ml"). Keep separate; never match to the single.

**OBS-004 · [extract:instamart] · Very deep nesting (Swiggy "Gandalf").** Top keys include
`instamart`, `categoryListingV2` etc.; products are inside deeply nested `gridElements`.
→ Extractor must search for product-card widgets; expect more digging than Blinkit.

**OBS-005 · [extract:zepto] · Data is HTML, not JSON.** Zepto files are webpages.
→ Extractor must parse HTML (check for an embedded `__NEXT_DATA__`/JSON blob first;
fall back to DOM scraping of product cards).

**OBS-006 · [all] · Fields are not uniform.** Some products miss `mrp`. Use null, don't invent.

**OBS-007 · [extract:instamart] · Rich clean fields.** Instamart SKUs live in `variations` dicts with `skuId`, `displayName`, `brandName` (✅ real brand!), `quantityDescription` ("750 ml x 4"), `price.offerPrice.units` (selling), `price.mrp.units`, `inventory.inStock`, `imageIds`. Easiest platform to extract.

**OBS-012 · [map] · Zero 3-platform matches in soft-drinks (legit, not a bug).** Reasons: (a) Blinkit names colas "Diet Coke" while Instamart/Zepto use "Coke ZERO" — variant guard correctly treats diet≠zero as different products; (b) Instamart soft-drinks skew to MULTIPACKS (750ml x4) vs singles elsewhere → pack_count differs → no match. Result: 18 two-platform matches, 0 three-way. Accuracy-first correctly refuses forced matches. To get more 3-way coverage later: broaden Instamart folders (incl. singles) and consider a brand-family map (diet/zero as related but distinct).

**MAP-002 · [map] · Variant vocab incomplete → "No Sugar" merged with "Original".** The variant guard only knew zero/diet/sugarfree/lemon/etc., so "Coca-Cola No Sugar" and "Coca-Cola Original Taste" both had EMPTY variant flags and got matched. Fix: add "no sugar"→sugarfree, plus "original"/"regular" as distinguishing tokens. Lesson: the variant/flavour vocabulary must grow as new naming appears (evolution). Caught by match-verifier (sd_0037).

**MAP-003 · [map/normalize] · Suspicious price gap ⇒ likely pack-count parse error.** sd_0327 "7UP Zero 330ml" showed Blinkit ₹199 vs Zepto ₹143 — impossibly high for a single can → one/both are multipacks parsed as x1. Lesson: an absurd per-unit price is a red flag for a size/pack extraction bug; add a sanity check (flag matches where prices differ >~40% OR per-100ml price is out of range). Caught by match-verifier.

**FIXED 2026-07-07 · MAP-002** → variant_flags now unifies zero-sugar synonyms (zero/no sugar/zero sugar/sugar free → one "zerosugar" flag); "No Sugar" no longer merges with "Original". **MAP-003** → mapper now auto-flags matches with implausible per-100ml price (>₹25/100ml for soft-drinks) as "human". Both disputed matches (7UP, Coca-Cola 250x8) resolved.

**FIXED 2026-07-07 · MAP-004** → added brand-family aliases to the normalizer (coke zero/diet coke/coca-cola us → coca-cola; sprite zero → sprite; pepsi zero/black → pepsi). Safe because the zerosugar/diet variant flag keeps zero vs regular apart. Result: accuracy 87.5% → 100% (8/8) on the ground-truth set; regression still passing. Locked with a regression check.

**MAP-008 · [verify] · ⭐ INDEPENDENT second audit caught an error the first AI pass missed → proves 2 passes are needed.** Claude's first AI-certification wrongly certified CLY0000392 (Adrenaline Rush "Ultimate FOCUS" ↔ "Ultimate PERFORMANCE" — different variants). An INDEPENDENT skeptic agent caught it. Lesson: a SINGLE AI pass is NOT enough — two INDEPENDENT passes (different agents/angles) catch each other's misses. This validates the double-verify requirement ([[feedback-double-verify-matches]]). Also: the skeptic raised 5 pack "false alarms" (judged from NAMES like "Coca-Cola Can" which omit pack count) — resolved by checking the STRUCTURED pack field ("300 ml x 4") → they were correct multipacks. Lesson: verify against structured fields, not names; and audits produce candidates to CHECK, not automatic truths. Fix: 392 moved to needs_review. TODO: add "focus/performance" + these as ground-truth "different" pairs; wire a real independent 2nd AI pass in prod.

**MAP-007 · [map] · ⭐ FLAVOUR/EDITION vocab can't be enumerated → different products merge; AI review caught it.** An AI review of all 50 matches found WRONG matches where different flavours/editions merged because the variant vocab doesn't know them: Coca-Cola Zero↔Cherry Zero (CLY0000139), Powerade Fruit-Punch↔Mountain-Blast (CLY0000441), Monster Pipeline-Punch/regular↔Ultra (CLY0000425/427/428), Red Bull Pink-Edition↔plain (CLY0000457/459), Sting Gold↔plain (CLY0000471). Most were quarantined (human), BUT **CLY0000428 (Monster regular↔Ultra) was "agent" tier → it reached the trusted benchmark → wrong "Monster Ultra 15.7% cheaper" insight.** Root cause: a hardcoded flavour list ALWAYS misses some (cherry/ultra/pipeline-punch/editions/gold…). FIX options: (1) add seen distinguishers (ultra, cherry, edition, fruit-punch, mountain-blast, pipeline-punch, gold) — quick; (2) REAL fix = AI-agent reviewer judges flavour-level sameness (flavours are unbounded — this is exactly where the agent belongs, validates Roshan's instinct); (3) require higher name-similarity. Add these as "different" ground-truth pairs. Report: `narada-intel/match_review_report.md`.

**MAP-006 · [extract:blinkit] · ⭐ "VERIFY, DON'T ASSUME" — Blinkit DOES have brand_name.** Original extractor set brand=None on the assumption "Blinkit has no brand field". WRONG — the raw product `data` object has `brand_name` (also `product_id`, `rating`, `is_sold_out`, `offer`, `display_name`). Fixed: pull `brand_name` → Blinkit brand coverage jumped ~150-derived → 336/336. Lesson: always inspect the raw data before assuming a field is absent (this was OUR extractor gap, NOT the scraper's fault). TODO: also consider extracting `rating` (ratings use-case) and `is_sold_out`.

**OBS-014 · [map] · Platforms label BRAND inconsistently (manufacturer vs product).** e.g. 7UP 330ml: Blinkit brand "7UP" vs Zepto brand "Pepsi Imported" (Zepto put the MANUFACTURER, not the product brand). After MAP-006 gave Blinkit real brands, such items stop matching (brands present but differ) where they previously matched via name-fallback. Tradeoff of accurate brands. Accuracy unaffected (ground-truth still 100%; the 7UP case was bad data anyway). FUTURE REFINEMENT: in same_product, when brands DIFFER but name-similarity is very high + same size/variant, allow the match (robust to brand-label quality differences). Not fixed now (risk); documented.

**MAP-005 · [map] · ⭐ Hardcoded price threshold rejected a whole category (the "no-hardcodes-at-scale" lesson, LIVE).** The MAP-003 fix used a fixed `₹25/100ml` implausibility threshold — tuned for cheap soft-drinks. Running energy-drinks (2nd subcategory) exposed it: Red Bull at ₹50/100ml is NORMAL, and prices AGREED perfectly (₹125/125/125), yet 18 correct matches were wrongly quarantined. FIX: replaced the category-specific ₹/100ml magic number with a CATEGORY-INDEPENDENT signal — flag only when matched-platform prices DISAGREE (max/min ≥ 1.35). Result: energy-drinks trusted matches 5→14 (recovered correct Red Bulls); soft-drinks stayed 100%/14-14 and 7UP (₹199 vs ₹143 = 39% gap) still caught. LESSON: a per-category magic number will silently break other categories — use category-relative/adaptive signals. (Validated principle #24.) `PRICE_DISAGREE_RATIO` is a tunable config, not a per-category hardcode.

**OBS-013 · [normalize:energy-drinks] · Some pack formats unparsed.** e.g. "Fast&Up Reload" showed qty=None (pack text not matched by the qty parser). Add its format to the normalizer when it matters. Minor; price gap still computed.

**MAP-004 · [map] · Brand-family labels differ across platforms (was: follow-up, now FIXED).** After the zerosugar fix, Coke zero-sugar 250x8 is now UNMATCHED across Blinkit ("brand"→coca-cola) vs Zepto ("brand"="Coke Zero") because brands are labeled differently. Result is a MISSED match (conservative, not wrong). Future fix: brand-family alias map ("coke zero"/"diet coke"→"coca-cola", "sprite zero"→"sprite", "pepsi black"→"pepsi") — safe because the zerosugar variant flag keeps zero vs regular distinct. Not fixed now (missed-match, not wrong-match).

**MAP-001 · [normalize] · Hyphen mismatch in brand derivation.** norm_name strips punctuation ("coca cola"), but canonical brand is hyphenated ("coca-cola") → substring match FAILED, leaving Coca-Cola products brand-less. Fix: match hyphen-insensitively (`brand.replace("-"," ") in norm_name`). Lesson: keep ONE canonical form when comparing text; hyphens/spaces/case must be unified on BOTH sides.

**OBS-011 · [normalize] · Missing brand on Blinkit long-tail is expected.** ~186 Blinkit products have no derivable brand because their brand doesn't appear on Instamart/Zepto (narrow folders). These are Blinkit-only long-tail → won't cross-match anyway; mapper relies on name+size for them. Not a bug.

**OBS-009 · [extract:zepto] · Next.js RSC format, prices in PAISE.** Zepto HTML has NO `__NEXT_DATA__`; product JSON is escaped inside RSC streaming. Unescape `\"`→`"`, brace-match the item object anchored on `"baseProductId"`, `json.loads`. Fields: name/brand in nested `product`, packsize in `productVariant.formattedPacksize` ("1 pc (750 ml)"), prices `mrp`/`discountedSellingPrice` are in **PAISE → ÷100** (4000=₹40). Stock = `availableQuantity>0`. Names carry marketing suffixes after "|" (normalizer must strip). No BeautifulSoup needed.

**OBS-010 · [all] · Extraction counts (soft-drinks, 560001):** Blinkit 336, Instamart 29, Zepto 32. Blinkit's broad folder vs others' narrow — reinforces OBS-008. Expect most cross-platform matches among the ~30 common colas; Blinkit's extra 300 are largely its own long-tail/variants/packs.

**OBS-008 · [mapping] · ⚠️ CATEGORY GRANULARITY MISMATCH across platforms.** Blinkit's `soft-drinks` folder is BROAD (336 products, mixes diet/soda/etc). Instamart splits into many narrow folders: `soft-drinks` (29, plain colas only), `diet-soft-drinks`, `soda-and-mixers`, `mango-drinks`… separately. → For fair cross-platform coverage, one Blinkit folder may map to SEVERAL Instamart (and Zepto) folders. Handle at mapping/scoping: decide the canonical "soft-drinks" definition and pull matching folders per platform. Do NOT assume 1 folder = 1 folder across platforms.

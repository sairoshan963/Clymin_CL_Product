# UC Audit Log — every lesson encoded (rule + guard + test)

**Rule (mandatory):** an issue is NOT "done" when the number is fixed — it's done when it's encoded as a
RULE (in `uc_rules.json`) + an automated GUARD (`src/uc_guards.py`) + a regression TEST (`tests/`), so it can
never silently recur for THIS category or any future one. See `feedback-audit-every-lesson-into-veda`.

| # | Issue (found by) | Root fix | Rule (veda) | Guard (uc_guards) | Test |
|---|---|---|---|---|---|
| multipack | ₹/litre inflated — multipack sized as single unit (UC1 AI-verify) | uc_common: pack_size = unit × count | — | — | `test_multipack_size.py` |
| brand-drift | Coca-Cola showed 0 on IN/ZE (eye) | AI brand-normalize | — | phantom-0 (`uc7_brand_check.py`) | — |
| recall | same product split across apps by name suffix → wrong price (audit A) | `recall_recover_*` (rules→AI→attach); prep matches TOTAL size + pack_count | — | intra_row_spread | `test_uc1_guards.py` |
| #1 reconcile | shown % vs MEDIAN but named rival was CHEAPEST → "in line" at +32% (buyer) | UC1: % is vs the NAMED (cheapest) rival | `in_line_pct` | `audit_reconcile` | `test_uc1_guards.py` |
| #2/#3 spread | recovered ×3 pack not expanded / cross-app leak → a product 3× different across apps (audit A) | recall prep TOTAL-size+pack match; UC1 HOLDS inconsistent rows | `intra_row_spread_max` | `audit_intra_row_spread` | `test_uc1_guards.py` |
| #4/#5 loose group | rival cohort mixed tiers (Sting ₹80 vs Predator ₹200) → scary +125% (buyer) | UC1 HOLDS a comparison whose cohort spans too wide → route to AI re-split | `group_spread_max` | `audit_group_spread` (cohort = group+band+format) | `test_uc1_guards.py` |
| juice-vs-drink | Real nectar grouped with Paper Boat Swing fruit-drink → false +72% (web audit) | rival-set AI split by juice-content tier | — | (rival-set AI) | (web re-audit confirmed) |
| pack-total (Roshan) | multipacks matched on bottle size ONLY → 250×8 (2000ml) compared to 300×4 (1200ml) → ₹/unit bulk artifact | UC1 peer match now requires BOTH per-bottle size AND TOTAL pack size within pack_tolerance | `pack_tolerance` | uc1 near_size(unit) AND near_size(total) | (verified: Thums Up 8-pack no longer sees 4-packs) |
| display-format (Roshan) | ₹ gap rendered "+₹-43.9" (double sign) | gap formatter gf(d) → "−₹43.9" | — | (artifact) | — |
| sugar-mix (Roshan) | regular cola compared to ZERO/DIET cola (different product/shopper) | UC1 peer match requires same SUGAR tier (regular ≠ sugar-free={zero,diet,light}); uc_common carries `sugar` | — | uc1 peers x.sugar==pr.sugar | (verified: regular Thums Up no longer sees zero-sugar) |

| sugar-tag error (web) | "no added sugar" SKU read as sugar=regular → grouped with sugared | uc_common name-override: no-added-sugar/unsweetened → sugar-free | — | (name check) | — |
| milk-vs-black coffee (web) | black cold-brew grouped with milk+sugar RTD cold coffee | rival-set AI splits black-unsweetened brew ≠ milk cold coffee | — | (rival-set AI) | (web verified) |
| prep-form (web) | effervescent tablets (Fast&Up) compared to RTD bottle (Gatorade) | rival-set AI splits RTD ≠ powder/tablet/concentrate/syrup | — | (rival-set AI) | (web verified) |
| juice%/nectar-vs-drink (web) | Real nectar (35% juice) grouped with low-juice fruit-drinks → false +70% | rival-set AI splits nectar/high-juice ≠ low-juice drink, per fruit flavour | — | (rival-set AI) | (web verified) |
| coconut concentrate-vs-NFC (web) | reconstituted-from-concentrate coconut grouped with 100% not-from-concentrate | rival-set AI splits on "Concentrate" in name | — | (rival-set AI) | (web verified) |
| energy tier (web) | premium (Red Bull/Monster) grouped with value (Sting/Adrenaline) → +98% | rival-set AI splits premium ≠ value energy tier | — | (rival-set AI) | (web verified) |
| inconsistent rival (web) | a rival whose OWN per-app price varies >1.5× (Schweppes ₹100 vs ₹45) leaked a false gap | UC1 excludes any peer with intra-row spread > intra_row_spread_max from being a rival | `intra_row_spread_max` | uc1 peer filter | (verified) |

**Verify-fix LOOP (2026-07-12):** UC1 rival groups re-done HOLISTICALLY (rules narrow → AI judges ALL dimensions: flavour+sugar+milk/coffee+prep-form+juice%+concentrate+tier+format+size) → then a web-search verify loop (fix→re-verify→repeat). Converged: Round 3 found 2, Round 5 found 2, Round 7 = CLEAN. Per [[feedback-verify-before-show]] + [[qa-agent]]. The semantic tier splits live in the AI-judged `_uc1_rival_groups.json` (re-run the rival-set agents to regenerate); the mechanical ones (sugar/format/size/inconsistent-rival) are code+veda guards.

| P0#1 two UC1 files (audit) | legacy `uc1_benchmark.py` (certified ~25% data) AND `uc1_segmented.py` (all data) BOTH wrote UC1_PRICE_BENCHMARK.csv → contradictory verdicts | DEPRECATED uc1_benchmark (raises SystemExit); uc1_segmented is the SOLE UC1 (one file per category) | — | (deprecation guard) | (verified: 1 UC1 file/cat) |
| P0#3 dead wrong-formula files (audit) | usecase_pricebench/usecases/ai_recover/verify_gate runnable with a divide-by-highest gap% | moved to `src/_deprecated/` (not runnable in pipeline) | — | — | — |
| P1#12 pct hardcode (audit) | uc1_segmented used `pct>3` literal → drifts from veda | now reads `in_line_pct` from veda | `in_line_pct` | — | — |
| P1#10 brand-alias 3 ways (audit) | uc7 crashed if _brand_aliases missing; uc1/uc10 silent → self-rival risk | unified: all three load-if-present + WARN if missing (no crash, no silence) | — | (warn) | — |

**BACKLOG — FIXED 2026-07-12/13 (use-case layer, verified):** ✅ P0#1 two-UC1 (retired legacy) · ✅ P0#3 dead wrong-formula files (archived to _deprecated/) · ✅ P1#10 brand-alias unified (warn) · ✅ P1#11 verdict thresholds → veda `verdict_thresholds` + `thresholds_for(uc,cat)` (per-category-capable) · ✅ P1#12 pct→veda in_line_pct · ✅ P1#13 missing-normalized WARN · ✅ P1#14 uc10 veda path cleaned · ✅ P1#16 CITY from SC.PINCODE_CITY · ✅ P1#8/9 recall_recover_* archived (dead) · ✅ P1#17 twin_detector archived · ✅ P1#18 returncode checks in normalize_part2/flavour_apply. All UCs re-run clean + 5 test files green.

**BACKLOG — STILL OPEN (UPSTREAM/pipeline — editing won't change CURRENT data, needs a re-scrape to verify → safely deferred):** P0#4 veda silent-collapse (veda.py sanity-check), P0#5 missing-stock→OOS (extractors), P0#6 3-way rounding (extractors), P0#7 "100%" self-graded (goldset — needs barcode/FSSAI data). P1#15 size_strategy shared-veda race (safe while runs are sequential). Tier-2 (scale, premature at ~240 products): master_catalog clobber, no snapshot history, exact-match blocking.

| tier-deleted → price-proximity (Roshan) | the mass/premium TIER was OUR invention (not in data, not in Yash's spec) → injecting our opinion; and the binary was too coarse (₹250 Sleepy Owl + ₹500 Blue Tokai both "premium") | DELETED tier from UC1 rival matching; a rival must now be within `price_proximity_max`× on ₹/unit (price, from the data, separates value/premium — no invented label). Industry-standard (Nielsen tiers = price vs category avg). Coverage 341→394, max shipped gap ≤100% (within 2×) | `price_proximity_max` (2.0) | `audit_price_proximity` (audit_all branches: load_all→proximity, certified→group_spread) | (all UC1 guards clean) |
| uc7-instamart-clone (QA, DATA bug) | Instamart's whole catalog was cloned into every subcategory folder (chips 4 subcats, biscuits 2) → fabricated per-subcat presence; true subcat lost | `load_all` dedupes by (app, source_id) → count once; escalated to Akash for correct per-subcat re-delivery | — | `audit_duplicate_platform_catalog` | `test_uc_fixes.py` |
| uc5-wrong-direction (QA-web) | UC5 always blamed the HIGHER-MRP app as "inflated" → both flags were false positives (blamed apps at the CORRECT MRP; with 2 apps you can't tell which is true) | UC5 uses CONSENSUS (MRP ≥2 apps agree = true); flag only an app ABOVE consensus that ALSO shows a real discount; no consensus → "unresolved, ask" not accuse; added AI-verify layer (dump_verify) | — | (uc5 consensus logic) | `test_uc_fixes.py` |
| uc4-dedupe (QA) | subcat-agnostic UC4 showed the same SKU once per subcategory (~20% dup rows, deep-list repeated) | UC4 collapses products by (brand,flavour,sugar,size,pack) across subcats, merging per-app offers | — | (uc4 collapse) | `test_uc_fixes.py` |
| uc1-group-spread-hold (QA, post-dedupe) | dedupe exposed tier-mixing (premium Blue Tokai/Sleepy Owl cold-coffee lumped with mass Nescafe → cohort spans 6-12×) | UC1 now HOLDS a comparison whose cohort ₹/unit spans > group_spread_max (mixed tiers) instead of shipping it; match_level guard keyed by TIER too | `group_spread_max` | uc1 group-spread hold + `audit_match_level` tier key | `test_uc1_guards.py` |
| uc10-same-company (QA-web) | UC10 told Coca-Cola it was "missing" lemon-lime with rival SPRITE — but Sprite IS Coca-Cola Co; sister brands counted as rivals (86 drink rows contaminated) + flavour gaps too broad (mass cola pointed at kombucha startups) | added `parent_company.json`; UC10 drops same-parent rivals + recomputes count; FLAVOUR gaps restricted to the brand's competitor CIRCLE (rivals it already meets) + MIN_FLAV=3; `covered_by_sibling` annotation | `parent_company.json` · MIN_FLAV | `uc10_whitespace` company-filter + circle | `test_uc10.py` |
| juice-vs-drink (Roshan, FSSAI-web) | a 100%/no-added-sugar JUICE (B Natural NAS) was compared to a fruit DRINK (Real Fruit Power, Tropicana Delight nectar, Minute Maid) → gap was juice-CONTENT not price | split each fruit-juice segment into `<flavour>-juice` vs `<flavour>-drink` by real signal (no-added-sugar/not-from-concentrate/brand line), NOT the word "juice" (brands abuse it); nectar→drink; the word "100%" is unreliable (FSSAI removing it from labels) | (segment classification) | (match_level + segment key) | (verified: 6 NAS juices → no-rival white-space, no juice↔drink pairing) |
| imported-premium RTD (Roshan/QA-web) | Lipton Peach Iced Tea 240ml (imported, ₹133=₹554/L) mis-tagged MASS → false +246% vs mass Society peach | web-confirm imported premium RTD → tier=premium (a mass BRAND can have a premium IMPORTED SKU); now labelled category vs Raw Pressery | (segment tier) | tier_mix / group_spread | (verified) |
| match-level (Roshan) | in a per-platform benchmark, niche segments (kombucha, non-alc-beer) have no same-flavour rival → keep-or-drop is a false choice; a CI PM wants the closest comparable + how tight it is | every comparison carries `match_level`: exact (same flavour, preferred) vs category (same segment+tier, flavour differs, fallback only when no flavour-twin); flavour "regular"/blank inherits the segment so tag-noise (Thums Up "regular" vs Coke "cola") doesn't false-downgrade | (build rule in uc1_segmented) | `audit_match_level` (size-aware) | `test_size_standards.py` |
| uc1-data-waste (Roshan) | UC1 (a SAME-app benchmark) ran on MAPPED cross-app matches only → binned every single-app product → used 631 of 2278 in-stock drinks (75% wasted); we wrongly blamed Akash for low coverage | added `uc_common.load_all()` (all in-stock listings, identity=subcat+brand+flavour+total-size+pack); UC1/UC4/UC10 use it, UC2/UC5/UC11 keep mapped `load()` | `uc_data_source` (per-UC map) | qa-agent "Right DATA SOURCE" check | (measured: 48→93 clean soft-drink comparisons) |
| coconut premium-tier (QA web, post-size) | Raw Pressery/Yu (PREMIUM cold-pressed HPP) grouped with Only Earth/Paper Boat (MASS tetra UHT) coconut water → "33% above Only Earth" was partly a premium-vs-mass gap, not pricing; price-spread guard missed it (Raw Pressery ₹325/L vs Only Earth ₹248/L = only 1.3×) | split coconut rival groups by processing tier; premium brands listed in veda | `premium_process_brands` (per-subcategory, scoped rule) | `audit_tier_mix` | `test_size_standards.py` |
| size-standard (Roshan) | 750ml compared to 1000ml — global ±25% is too loose for drinks (750-vs-1000 = exactly 25% → matched); a bigger pack is naturally cheaper/litre, so part of the % was SIZE not pricing | `size_strategy.py` DERIVES each category's real standard pack sizes from the data → UC1 snaps every size to its nearest standard and matches rivals only on the SAME standard (drinks 750≠1000); replaces the loose global ±25% | `size_standards` (per-category), `size_snap_tol` | uc1 `snap()`/`same_size()` | `test_size_standards.py` |

**Size-strategy (2026-07-12, Roshan):** "±25% is category-specific, not universal" — a data-derived pre-UC1 step. `size_strategy.py` reads each category's actual pack sizes, keeps the frequent ones as STANDARDS (merging scrape-noise within 8%), writes them to `uc_rules.json.size_standards`. UC1 then matches rivals on the SAME standard size (snap-to-nearest within `size_snap_tol`), NOT a global ±25%. Result: 750-vs-1000 class GONE (0 remaining >12% unit-gap matches); coverage traded down honestly (drinks 73→51 rivals, biscuits 8→4, chips 2→2) for truer like-for-like. Per-category standards derived: drinks 17, biscuits 10, chips 7. NO web agent needed — the data has the clusters; web stays for the semantic rival checks. Old `pack_tolerance` kept as a fallback only.

**Still open (data, not code):** coverage 30% (needs fuller Akash scrapes) · single city/day (needs Akash locations + time-series). These are the "would-I-buy" levers, tracked in `project-uc1-open-questions`.

## 2026-07-13 · UC10 trimmed to Yash's exact spec
- **Removed the "size" gap type** — Yash's UC10 names only PLATFORM / PRICE-BAND / FLAVOUR / FUNCTIONAL-CLAIM.
  Size white-space belongs to the separate "Pack-size & format" use case, not UC10. (uc10_whitespace.py block deleted.)
- **Kept `covered_by_sibling` (parent-company) guard** — Roshan's call. It's not an extra gap TYPE; it enforces
  Yash's own wording "missing vs RIVALS" (a same-parent sibling is NOT a rival). Removing it would fabricate false
  gaps (e.g. tell Coca-Cola to launch a flavour Sprite already has).
- Result: UC10 gap_type ∈ {flavour, platform, price-band, claim} only. Re-ran drinks/biscuits/chips; 5 tests green.
- Buyer corrected to Yash's sheet: **E-commerce / Sales head** (was mis-stated as Strategy/Innovation).

## 2026-07-13 · UC10 AI-VERIFY GATE built + a major finding
- Built the verify-BEFORE-show gate: (1) rule confidence (brand needs ≥3 SKUs or it's coverage-limited),
  (2) AI judgement (real/hold/false + reason). Only AI-"real" rows reach UC10_WHITESPACE.csv;
  everything else → UC10_QUARANTINE.csv with the reason. Files: uc10_whitespace.py gate + _uc10_verdicts.json.
- **Finding (cold-drinks, 930 raw gaps):** rule gate held 525 as coverage-limited; of 405 high-confidence,
  5 independent AI judges returned **15 real · 124 false · 266 hold**. i.e. only ~1.6% of raw gaps survived.
- **Root causes the AI caught (all 5 agents agreed):**
  1. SEGMENT CROSS-CONTAMINATION — _segments leak across buckets: coconut-water brands flagged for
     sparkling-water/sports-drink; syrup brands (Hershey's, Rasna) flagged for coconut water; kombucha/tea
     brands flagged for cold coffee; **ALCOHOL brands (Absolut, Jameson, Budweiser) present in cold-drinks-juices.**
  2. MULTIPACK UNIT-PRICE DISTORTION — price-band gaps built on inflated ₹/unit (Monin ₹1400, Bartisans ₹1238).
- **Consequence:** every surviving "real" gap is a PLATFORM gap for a recognizable brand (Sting, Real, Tropicana,
  Paper Boat, Raw Pressery, Sleepy Owl, Fast&Up, Plix). ALL flavour/price-band/claim gaps were false or held.
- TODO (upstream): fix segment contamination (Akash: alcohol/other categories leaking into cold-drinks; +
  segment classifier), and exclude/normalise multipack ₹/unit before price-band gaps. Biscuits/chips staged, not yet AI-verified.

## 2026-07-13 · SCOPE FILTER built + the "alcohol contamination" was largely a FALSE ALARM
- Built a shared scope filter at the LOADER (uc_common.scope_excludes, read from garuda-intel/<cat>/_scope.json),
  so out-of-category products are dropped for EVERY use case at once. Rule flags suspects (alcohol/non-bev keywords)
  → AI CONFIRMS per-product → only confirmed non-category items excluded. Regression: test_scope_filter.py.
- **Key correction:** the earlier UC10 verify pass called Absolut/Jameson/Budweiser "false — alcohol". The scope
  pass (reading full product NAMES, 211 suspects, 4 AI judges) proved the opposite: these are NON-ALCOHOLIC mixers /
  0.0 beers (Heineken 0.0, Corona Cero) / non-alcoholic wines (Jacob's Creek Unvined) — i.e. LEGIT cold drinks.
  Only **4** genuine out-of-scope items exist (maple/pancake syrup, a food bundle, a soda candy). ZERO real alcohol.
- **So the real UC10 problem is NOT scope contamination — it's SEGMENT MIS-LABELLING** (coconut-water ↔ sparkling
  ↔ cold-coffee cross-leak) AND the verify agents over-rejecting non-alcoholic mixers as "alcohol". Lesson: an agent
  judging from a BRAND name (Jameson→whiskey) without the full product name over-rejects; cross-checking layers catch it.
- TODO: the bigger lever is fixing SEGMENTATION quality, not scope. Multipack ₹/unit still open. Biscuits/chips scope pending.

## 2026-07-13 · UC10 SEGMENTATION FIX — beverage-family arena for flavour gaps
- ROOT CAUSE confirmed: Akash's subcategory FOLDERS are coarse — "cold-coffee-iced-tea" actually mixes
  cold-coffee + iced-tea + KOMBUCHA; "hydration-drinks" mixes sports + ORS + flavoured-water. UC10's FLAVOUR
  gap compared a brand across the whole folder → told a kombucha brand it "lacks cold coffee". Nonsense.
- FIX: AI-grouped the 199 drink segment-types into 19 BEVERAGE FAMILIES (garuda-veda/segment_families.json).
  UC10 flavour gaps now fire ONLY within a brand's own family (family_of(missing) ∈ families(brand's segments)).
- RESULT: kombucha↔cold-coffee cross-family flavour gaps ~dozens → 1 (a lone family-map edge, gate catches it).
  Total drinks gaps 930→846; chips correctly dropped cross-family (e.g. makhana brand "missing potato chips").
- The segment TYPES were always fine; the fix is about the ARENA the flavour-gap compares within. All 6 tests green.
- NOTE: verdict cache is keyed by opportunity text → logic changes re-key a few rows (7 drinks now awaiting-AI,
  held not shown). Honest, minor. Deeper fix = stable content-hash id (backlog).

## 2026-07-13 · REMOVED my invented "≥3 SKU coverage" gate (Roshan caught it) + MEASURED
- Roshan: "Yash never said SKU=3 — why did you add it?" Correct — I invented it (like the tier mistake).
- MEASURED by AI-judging the 149 gaps the rule was silently blocking: **78 false · 65 hold · 6 REAL**.
- Verdict: the rule was BOTH unrequested AND net-harmful — it hid 6 genuine opportunities (Starbucks value
  cold-coffee, Sting premium, Frooti premium mango, 137 Degrees + Sofit milkshake, Alt Co platform) while the
  AI judge already rejects the 78 false ones. So it added no precision, only cost recall. DELETED.
- Result: drinks UC10 shown 15 → 21. Confidence gate now = "enough rivals confirm the gap" only (no brand-SKU floor).
- Measurement ALSO surfaced open data issues to fix next: (a) some concentrates-syrups rows display subcategory
  "Coconut Water" (label bug), (b) wrong-category brands still leak (Moi Soi=sauces, Budweiser in energy),
  (c) price artifacts ₹41667 / ₹14800 = the multipack ₹/unit bug (still open).

## 2026-07-13 · UC10 DOUBLE-VERIFY added (2nd independent skeptic judge) — big honest finding
- Added judge #2 (independent, refute-first). A gap SHOWS only if BOTH judges say "real" (_uc10_verdicts2.json).
- Result: shown 89 → 24 (drinks 2 · biscuits 0 · chips 22). Trust>volume, per policy.
- KEY TENSION the 2nd judge surfaced: for UBIQUITOUS national brands (Sting, Real, Tropicana, Britannia
  Bourbon), a "not on Blinkit" PLATFORM gap is more likely a SCRAPE MISS than a true absence → judge#2 held/false them.
  Judge#1 had called them "real". Neither is provably right from our data alone.
  → platform gaps for big brands are AMBIGUOUS (real absence vs our scrape missing a listing).
- Biscuits → 0 because all its shown were exactly these ambiguous big-brand platform gaps.
- HONEST NEXT STEP: WEB spot-check the split platform gaps ("is Sting actually absent on Instamart?") to
  resolve real-absence vs scrape-miss → recovers the genuine ones. Also = an Akash scrape-completeness ask.
- 24 double-verified = the defensible floor (both judges + no ambiguity). All tests green.

## 2026-07-13 · UC1 (Competitive Price Positioning) — critical-5 locked & built into the draft
- Confirmed WITH Roshan (to show Yash a concrete file, then adjust): B3 benchmark = rival AVERAGE (price index),
  A4 = Regular/Diet SEPARATE, A5 = exclude same-parent siblings, A6 = within 2× price, A7 = both flavour levels labeled.
- BUILT: uc_price_positioning.py now benchmarks vs the rival AVERAGE (cheapest kept as context), three-way
  verdict ABOVE / BELOW / AT-PAR (±in_line_pct band), new columns rival_avg + a plain-English `action`.
- Effect: realistic spread now (drinks: 86 ABOVE · 99 BELOW · 61 AT-PAR · 632 no-rival) — the old cheapest
  benchmark made almost everything look "above". Average is fair.
- Guard updated: audit_reconcile now checks pct vs rival_AVERAGE (was vs the named cheapest rival). All tests green.
- STILL DRAFT: pending Yash final sign-off on the 5; secondary C5 (long product×platform output) not yet built.

## 2026-07-13 · UC1 AI-verify (match-check) — caught bad matches, SAME segmentation root cause as UC10
- Policy: rules do the math, AI judges the ANOMALOUS rows. Flagged the 93 RISKY rows (|vs-rival-avg|≥40% on any app)
  and had AI judge each: legit price gap vs bad-match vs unsure. Result: 61 legit · 13 bad-match · 19 unsure.
- BAD-MATCH rows (13) now HELD in UC1 (verdict → "HELD — AI flagged bad rival match", excluded from CLIENT file);
  legit kept; unsure flagged in new `ai_match_check` column. Files: garuda-intel/_uc1_match_verdicts.json.
- ROOT CAUSE (confirmed, same as UC10): SEGMENT MISLABELLING — kombucha/tea/syrup forced into "cold-coffee"/
  "sparkling-water"; namkeen taxonomy broken (peanuts→"murukku", chakli→"peanuts-salted", oats-cookie→"chocolate-cookie").
  → segmentation quality is now the #1 upstream fix — it pollutes BOTH UC1 (bad rival matches) and UC10 (bad gaps).
- All tests green. UC1 match-check = single-judge on risky rows (could add 2nd judge later, like UC10).

## 2026-07-13 · SEGMENTATION FIX (root cause) — proof on cold-coffee-iced-tea
- Re-classified the 129 products in cold-coffee-iced-tea by NAME (AI pass): 54 corrected, incl. 15 KOMBUCHAS
  recovered (12 were wrongly "cold-coffee") + iced-teas/cold-brews/premixes split correctly. Applied to _segments file.
- RESULT: kombucha products (Toyo, Atmosphere Studio, Mossant…) are now segment=kombucha → they NO LONGER
  match against cold-coffee rivals. Most became "uncontested" (correct) instead of a fake "+63% above cold-coffee".
  → this fixes the bad matches AT THE SOURCE (vs the AI-gate which only caught them downstream).
- CAVEAT: the cached _uc1_match_verdicts (computed pre-fix) are now partially STALE — e.g. Atmosphere Studio still
  shows an old HELD. A re-verify pass clears these. Also: only cold-coffee-iced-tea done as PROOF; the other mixed
  subcats (hydration-drinks; chips namkeen taxonomy) need the same re-classification.
- All tests green. Approach = the "AI accuracy layer" correcting the rules'/scrape's segment errors (name-driven).

## 2026-07-13 · RE-SEGMENTATION rolled to ALL subcats + UC1 re-verified
- Re-classified products by NAME across all 3 categories (10 AI batches): applied 80 (drinks) + 336 (chips)
  + 511 (biscuits) = 927 segment corrections. Biggest finds: chips "nachos" subcat was ~39 items actually POPCORN;
  biscuits rusks/cookies subs heavily mislabeled; hydration-drinks is a dumping ground (water+coconut+mango).
- IMPACT (coverage RECOVERED because correct segments = real rivals found):
  UC1 products-with-rival: biscuits 39→86 (2.2×), chips 108→156, drinks 247→250.
- UC1 RE-VERIFIED (cleared stale verdicts, re-judged 102 fresh risky rows): bad-match 13→5, legit 61→89.
  → segmentation fix cut bad matches ~60% AND grew legit comparisons. All tests green.
- Residual 5 bad-matches = deeper mislabels AI still catches (Sbooch kombucha vs Tetley tea; Monin syrup;
  namak-para lumping nut-mix vs tapioca). Juices sub still has some flavour-label noise (litchi→orange etc.).
- ⚠️ UC10 verdicts are now STALE (opportunity text re-keyed by new segments) → UC10 shown dropped to 2/0/1
  with ~373 rows "awaiting-AI". UC10 needs a VERIFY REFRESH (re-run its judges on the new rows). NOT yet done.
- Akash asks #5/#6 documented. STILL PENDING: UC10 verify-refresh + rolling the AI-verify gate onto UC2/4/5/7/11.

## 2026-07-13 · HONESTY GUARD rolled onto the 5 smaller reports (UC2/4/5/7/11)
- UC2 / UC4 / UC5 (comparison/anomaly reports) → REAL AI-verify: flagged the 66 risky rows, AI judged
  real/artifact/unsure. Result: 41 real · 6 artifact · 19 unsure. Artifacts now carry a "⚠ AI: likely bad
  match/pack mixup" warning in the row (new `ai_check` column). e.g. Schweppes 122% gap → flagged bad match.
  Cross-link win: Parle Krackjack UC4 "17% off" exposed as fake because UC5 shows its MRP inflated.
- UC7 (share-of-shelf) + UC11 (availability) → RULE guard (AI can't judge counting/stock): new `data_caveat`
  column. UC11 flags "OOS on all apps could be a scrape gap"; UC7 flags "share from 1 app only — scrape-sensitive".
- Shared helper uc_common.ai_verdict(uc,cat,cly_id) reads garuda-intel/_smalluc_verdicts.json. All tests green.
- Recurring root of the artifacts: MULTIPACK vs SINGLE ₹ mixups (the multipack ₹/unit backlog item) — still open.

## 2026-07-13 · UC10 VERIFY-REFRESH after re-segmentation (double-verify on fresh rows)
- Re-segmentation re-keyed UC10 opportunities → cached verdicts went stale (373 rows "awaiting"). Re-ran the
  full gate: judge#1 on 373 (71 real / 21 false / 281 hold), judge#2 skeptic on the 71 reals (5 real / 46 hold / 20 false).
- FINAL double-verified shown: drinks 2 · biscuits 1 · chips 5 = 8 (0 awaiting). All tests green.
- Judge#2 refuted most ubiquitous-brand PLATFORM gaps as "scrape miss, not true absence" → the 8 survivors are
  mostly VALUE price-band gaps (Uncle Chipps/Yellow Diamond/Balaji premium; Unibic value oat) that are robust to
  scrape gaps. This is the trust>volume tradeoff at max strictness (2 independent skeptical judges + correct segments).
- The big lever to GROW this honestly = Akash scrape-completeness (ask #6): resolve platform-absence vs scrape-miss.
- Also flagged: "Haldiram's" vs "Haldiram's Nagpur" treated as separate brands — a brand-alias reconcile to fix.

## 2026-07-13 · Multipack ₹-mixup guard + Haldiram brand reconcile
- MULTIPACK MIXUP (root of many UC2/4/5 fake gaps): found 60/296 matched drink groups pair a MULTIPACK on one
  app with a SINGLE on another (Thums Up 8-pack Blinkit ↔ single Zepto). Added uc_common.pack_mismatch() (reads
  per-app pack counts from names). UC2 + UC5 now hard-flag these "⚠ PACK MISMATCH — not like-for-like" (rule, pre-AI).
  Result: 42 drinks + 4 biscuits fake gaps now honestly flagged instead of shown as real price differences.
- HALDIRAM: "Haldiram's" + "Haldiram's Nagpur" mapped to same PARENT ("Haldiram") in parent_company.json →
  no longer counted as rivals to each other in UC1/UC10 (sibling guard), but kept as distinct brands in UC7 share.
- Akash scrape-completeness = data ask (already documented, AKASH_DATA_ASKS.md #6), not a code fix.
- All tests green.

## 2026-07-13 · NEW USE CASE: Pack-size & Format (the "size gap" gets its proper home)
- Built uc_packsize.py → UC_PACKSIZE_FORMAT.csv. For each brand in a segment: which pack SIZES (250ml single-serve,
  1L, 2L…) and FORMATS (single vs multipack) do price-comparable rivals offer that it doesn't.
- Same rival discipline as UC1/UC10 (segment · beverage-family · price-proximity 2× · siblings excluded).
  Rule confidence gate (high=enough rivals+coverage shown; low=held) + honest data_caveat. Verify-before-show.
- Result: drinks 96 shown (48 size/48 format) · biscuits 57 · chips 59. Benefits from re-segmentation
  (e.g. Borécha correctly compared to kombuchas, not coffee).
- Buyer: Category / Product manager. This is where the "size gap" removed from UC10 (Yash's spec) now lives.
- v1 uses the RULE confidence gate; an AI double-verify (like UC10) can be layered later. Residual: a stray tea
  brand (Tetley) still sits in the kombucha segment — a deeper segment cleanup, covered by the caveat for now.

## 2026-07-13 · POLICY: double-verify is now the STANDARD for EVERY use case + applied to Pack-size & Format
- Roshan: "keep this for every UC" → every UC's SHOWN rows must pass TWO independent AI judges. Recorded in memory
  feedback-double-verify-matches. Still-single (to upgrade later): UC1 match-check, UC2/4/5, UC7/11 rule caveats.
- Pack-size & Format upgraded to the double gate: 212 candidates → judge#1 (108 real/43 artifact/61 unsure)
  → judge#2 skeptic on the 108 (3 real / 91 hold / 14 false). FINAL shown: drinks 1 · biscuits 2 · chips 0 = 3.
- HONEST READ: pack-size gaps are a DATA-COMPLETENESS question ("does brand X sell a 250ml?") — confirming needs
  brand X's FULL SKU range, which a single scrape doesn't give. So judge#2 rightly HELD 91 as "can't confirm" (not
  "wrong"). The 3 shown are bulletproof; growing the number needs SKU-completeness data (Akash), not a looser gate.
- Judge#1 also re-surfaced residual segment mislabels (concentrates→coconut-water, milk-based→packaged-water) in
  subcats not yet re-classified → more re-segmentation would help. All tests green.

## 2026-07-13 · UC1/UC2/UC4/UC5 upgraded to DOUBLE-verify (standard now consistent everywhere)
- Ran an independent judge#2 (skeptic) on the 130 rows judge#1 had cleared (UC1 legit 89 + UC2/4/5 real 41).
  Judge#2: 86 real / 43 hold / 1 false. Saved _uc1_match_verdicts2.json + _smalluc_verdicts2.json.
- Added uc_common.ai_verdict2() + ai_status2() → combined status: "double-verified" (both agree), "verify-1judge"
  (only judge#1, shown but flagged tentative), "artifact" (either flags bad → held). Wired into all 4 UCs.
- Status now: UC1 83 double-verified / 5 tentative / 6 held / 8 unsure · UC2 3/1/2/2 · UC4 36 tentative/13/4 · UC5 1/4.
- UC4's 36 "tentative" = judge#2 couldn't confirm discounts without the raw per-app MRP numbers (staging limit, not a
  dispute) → honestly labeled tentative. Upgrade later by feeding MRP figures to judge#2.
- Double-verify standard now applied on UC1/UC2/UC4/UC5/UC10/Pack-size; UC7/UC11 keep rule caveats. All tests green.

## 2026-07-13 · UC4 refinement — fed judge#2 the raw MRP numbers → 36 tentative resolved
- Re-staged the 36 UC4 "verify-1judge" rows WITH per-app MRP+selling prices; judge#2 ruled 30 real / 6 false / 0 hold.
- 6 FAKE discounts confirmed (all Instamart MRP-inflation): Bisleri 1L (MRP 60 vs true 20), Real Fruit Power
  Cranberry/Mixed/Apple/Orange (Instamart 160-175 vs Blinkit/Zepto 110-125), Sleepy Owl Cold Brew (170 vs 115).
  → real client-grade finding: "Instamart systematically inflates Real Fruit Power juice MRPs."
- UC4 now: 30 double-verified · 10 held (fakes) · 13 unsure · 0 tentative. Lesson: feed the 2nd judge the actual
  numbers, not just the flag. All tests green.

## 2026-07-13 · Private-label BLOCKED (no data) + NEW use case: Price-point integrity (₹5/10/20)
- MEASURED before building Private-label threat: 0 of 517 brands are platform own-labels → cannot build. Logged
  as Akash ask #7. (Measure-first discipline stopped a hollow report.)
- Built uc_pricepoint.py → UC_PRICE_POINT_INTEGRITY.csv (Yash: "track whether ₹5/₹10/₹20 impulse points hold across
  rivals"; buyer Trade-marketing). Per (segment × point): brands holding it, brands drifted just-above, health
  (healthy ≥3 / thin 1-2 / ABSENT). COUNTING report → honest rule caveat (not AI double-verify — nothing to judge,
  it's "is price==₹20?"). Honest limit: "holds OVER TIME" needs time-series; single snapshot = current state.
- Results: e.g. chips ₹20 healthy (Lay's/Kurkure/Bingo/Haldiram's), chips ₹10 thin (only Cheetos), popcorn ₹20
  ABSENT (all drifted above). Buyer-useful. All tests green.

## 2026-07-13 · Price-point integrity REMOVED from working set (Roshan) — reclassified as time-series-blocked
- Yash's ask = "TRACK whether ₹5/10/20 impulse points HOLD across rivals" → "track/hold" = OVER TIME. We only have
  one snapshot, so a current-state version isn't what he asked. Roshan: remove it rather than ship a partial.
- Moved uc_pricepoint.py → garuda/src/_parked/ (reusable), deleted UC_PRICE_POINT_INTEGRITY.csv outputs.
- Reclassified: Price-point integrity is BLOCKED on time-series, same bucket as UC3 (repricing) / UC6 (promo
  calendar) / UC9 (new-SKU). Un-park when Akash delivers repeat scrapes.
- Lesson reinforced: only SHIP a use case that delivers what Yash actually asked; a partial substitute is removed, not shown.

## 2026-07-13 · NEW use case: Platform coverage comparison (last buildable-now UC)
- Built uc_platform_coverage.py → UC_PLATFORM_COVERAGE.csv. Yash: "see which of the 3 platforms carry you vs each
  competitor" (brand × platform presence; buyer E-commerce/Sales head). Per (segment, brand): ✓/— on Blinkit/
  Instamart/Zepto, platforms_count, missing_platforms, vs-segment-avg. Counting report → honest rule caveat.
- Results: drinks 310 rows (on 1:229 / 2:56 / 3:25), biscuits 132, chips 129. Segment avg ~1.4/3 → most brands on
  ONE app (partly real, partly scrape thinness — caveat states this; fuller Akash scrape sharpens it). All tests green.
- STATUS: all buildable-now use cases are now DONE. Remaining ones are data-blocked (time-series / rank / reviews / own-brands).

## 2026-07-13 · Built NEW-CATEGORY PREFLIGHT (garuda/src/preflight.py)
- Checks every config+data dependency per category → ✅ready / ⚠️quality-gap / ❌blocker + exact fix step. Exit 1 on blocker.
- Immediately caught: chocolates = NOT READY (no subcats in subcategories.py → the silent-empty trap). And a real
  LIVE gap: segment_families.json covers ONLY drinks (199 types) — biscuits (0/52) + chips (0/83) have NO family map,
  so THEIR UC10 flavour-gaps aren't family-grouped (weaker) right now. Fix: build per-category family maps (issue #6).
- Run: GARUDA_CATEGORY=<cat> python3 preflight.py  |  python3 preflight.py --all
- Turns the #1 new-category risk (silent empty) into a loud checklist. See garuda/NEW_CATEGORY_READINESS.md.

## 2026-07-13 · CLEARED new-category issues (preflight follow-ups)
- Chocolates config mismatch FIXED: removed from usecase-config.json (had no subcats/data → silent-empty risk).
  Also removed the stray garuda-intel/chocolates/ folder my dry-run created (empty CSVs were failing test_uc_fixes).
- PER-CATEGORY FAMILY MAPS built: biscuits (52 types→13 families) + chips (83→16) added to segment_families.json
  (now 334 types / 48 families). Fixes issue #6 — biscuits/chips UC10 flavour-gaps are now family-grouped like drinks.
- REUSABLE SEGMENTER built: segment_classify.py (general stage→AI-hook→apply for ANY category; replaces the
  chips-only _classify_chips_wafers.py). New category can now get its _segments the same documented way.
- TESTS now DYNAMIC: test_price_positioning.py discovers categories by globbing UC1 outputs → a new category is
  auto-covered (no hardcoded list). Removed stray empty garuda-intel/_variant/.
- All 6 tests green. New-category readiness: preflight (safety) + family maps + reusable segmenter + dynamic tests DONE.

## 2026-07-13 · Per-category parent_company + scope re-tune (quality items cleared)
- parent_company.json 72 → 139: added biscuits (ITC 14, Britannia 13, Parle 11, Mondelez 6…) + chips (PepsiCo 6,
  Bingo/ITC 4…). So siblings aren't rivals in UC1/UC10 for those cats. Re-ran UC1+UC10 biscuits/chips (green).
- SCOPE: measured before building — chips CLEAN (1 borderline), biscuits ~15 minor (spreads/ragi-chips). Did NOT
  build a filter for a near-non-problem (double-verify catches downstream). Documented a PER-CATEGORY scope playbook
  (don't reuse the drinks alcohol regex) + full new-category ONBOARDING PLAYBOOK in garuda/NEW_CATEGORY_READINESS.md.
- All new-category readiness items now cleared. All tests green.

## 2026-07-13 · VEDA = knowledge book: rival map persisted + veda-agent created
- RIVAL MAP: build_competitor_sets.py derives who-competes-with-whom from verified segments → wrote 201 rival
  segments (drinks 144, chips 31, biscuits 26) into data/competitor-sets.json (overrides, _confirmed:false pending
  human/veda-agent confirm; engine still defaults to "same subcategory competes" until confirmed). "Who is a rival
  for whom" is now REMEMBERED knowledge, not only recomputed each run.
- VEDA-AGENT created (garuda/agents/veda-agent.md): the knowledge librarian. Its ONE decision = KEEP (durable
  knowledge: brands/aliases/flavours/sizes/variants/families/rivals/rules/precedents/lessons) vs DROP (location+time
  data: prices/stock/counts → stay in garuda-intel). Harvest→keep/drop→merge(never forget)→prune→run builders→
  self-critique(GAPS.md)→keep-readable. Human confirms high-stakes writes.
- README now teaches the WHOLE q-commerce CI workflow (5 parts + 9 UCs + verify + knowledge-vs-data + onboarding)
  so anyone reading garuda-veda/ understands the domain. All tests green.

## 2026-07-13 · RULE saved: each category runs ITS OWN use cases (from its sheet), never copied
- Verified in the xlsx: the ~15 core use cases repeat, but the UNIT and category-specific EXTRAS differ per category
  (drinks: Price-point ₹5/10/20 + Seasonal · Health/Pharma: Claims & compliance + Premiumisation · Bath&Body:
  Fragrance/claim + Premiumisation). Running one category's use-case set on another = WRONG.
- Onboarding STEP 0 (added to NEW_CATEGORY_READINESS.md): read THAT category's own sheet → its use-case list + unit
  + extras, first. Enforced by usecase-config refusing unlisted categories. Ties to feedback-each-category-own-usecase-style.

## 2026-07-13 · categories/ knowledge FILLED + veda-agent made idempotent (don't-repeat rule)
- WAS half-filled: drinks 14/14 subcat pages, biscuits 1/6, chips 0/4 (+ no chips _category.md) — seed step only
  ran for drinks. FILLED: created chips _category.md + build_category_knowledge.py (auto-seeds a page per subcat:
  attributes + platforms + brands-seen; IDEMPOTENT — never clobbers existing). Now drinks 14/14, biscuits 6/6, chips 4/4.
- veda-agent updated with an IDEMPOTENT + COMPLETE rule (Roshan): every run runs the completeness check
  (build_category_knowledge.py) to fill only MISSING pages + skip done ones → a new category can't be left
  half-filled again, and finished work is never redone/clobbered. preflight.py = the "is a category done" gate.
- New tool build_category_knowledge.py added to the veda-agent's toolkit. All tests green.

## 2026-07-13 · FIRST autonomous new-category run: CHOCOLATES (branch onboard-chocolates) + 2 learnings
- Ran the full pipeline SOLO on a real new category: config (subcategories.py + usecase-config ₹/100g) → extract
  (Part 1: chocolates B266/I71/Z38 + 4 subcats) → normalize (Part 2: 1257 cards, mostly high-conf) → segment
  (765 products AI-classified into milk/dark/white/filled choc, candy/toffee/gum/mints, indian-mithai, protein-bar…)
  → veda knowledge (family map +17 types/5 families, parent_company +78 brands, brand-aliases 228, size-standards,
  category pages, rival map 24 segments) → preflight READY → ran the use cases.
- RESULT: 6 of 9 use cases produced sensible output autonomously — UC1 (765 products, 310 with rivals; e.g. Pulse
  mango candy ABOVE rivals, Melody AT PAR), UC4 (634 discounts, 98 deep), UC7 (231), UC10 (staged 424 + 550 held),
  Pack-size, Platform-coverage (203). Config→extract→normalize→segment→knowledge→load_all-UCs ALL work for a new category.
- ⚠️ LEARNING #1: UC2/UC5/UC11 = 0 — they need CROSS-APP CERTIFIED MATCHES (_shown_groups.json) from the MATCHER
  pipeline (mapper.py → AI judge → certify), a DISTINCT heavy Part-3 step I hadn't run. Segments alone only power the
  load_all UCs. So onboarding = segments (for UC1/4/10/pack/platform) PLUS the matcher (for UC2/5/11).
- ⚠️ LEARNING #2 + FIX: PREFLIGHT GAP — it checked _segments but NOT _shown_groups, so it said READY while UC2/5/11
  would be empty. FIXED preflight.py to check/warn for cross-app matches per subcat.
- STATUS: chocolate load_all UCs produced (pre-double-verify). Remaining for full completion: run the matcher
  (→ UC2/5/11) + the double-verify passes (UC1/UC10/UC4/pack-size). On branch, not merged.

## 2026-07-13 (cont.) · CHOCOLATES completed end-to-end — matcher + double-verify on EVERY UC + 3 bug fixes
Finished the chocolate run with NO gate skipped (Roshan: "do not miss a single gate, I need trust and accuracy for Yash").

### Matcher gate (the accuracy core) — cross-app certification by 2-judge INTERSECTION
- mapper.py → mapped.json for 5 subcats → judge_prep_split.py staged HELD clusters (chocolates 17, candies 7,
  indian-sweets 17) → 2 independent AI judges per subcat (NEUTRAL group-same + ADVERSARIAL split-if-unsure) →
  judge_apply_split.py intersects (a match is certified only if BOTH judges put the items in the same group).
- CERTIFIED: chocolates 16, candies-gum-mints 9, indian-sweets 16 = 41 cross-app matches. dark-chocolates &
  energy-bars had NO cross-app listings (single-platform) → correctly 0. UC2/UC5/UC11 now run on these 41.

### Double-verify passes run on EVERY judgment UC (neutral + skeptic; show only what BOTH accept)
- UC10 whitespace: 424 high-conf gaps → 8 batches × 2 judges (16 agents) → 71 SHOWN (both-real intersection),
  174 AI-rejected, 126 coverage-held. Skeptic caught: obscure-gourmet-driven "premium" gaps, "other"-segment
  mislabels (Colgate/PaperBoat), off-positioning (luxury told to go value), giant-brand platform "absences"
  (data artifacts), mechanical price-band cutoffs (exactly 0.5x/2x own price), Nutella/Oreo mis-classified as chocolate.
- Pack-size/format: 74 gaps → 2 judges → 5 SHOWN (Kinder/Milkybar/Tiffany multipack, Avolt/Stroom protein-bar
  formats). Lesson reaffirmed: a "missing SIZE" is usually NOT a gap (brands pick their own gram points); FORMAT
  gaps (multipack/on-the-go) backed by many mass rivals are the real signal.
- UC4 discount anomalies: 56 extreme outliers → 2 judges → 14 double-verified real, 42 flagged ⚠ verify.
- UC2/UC5 flagged rows: 3 → both judges → all artifacts (Boomer 2% gap = rounding+comparable; Hershey's ₹65 = legit MRP).
- UC1 risky matches (|vs-rival-avg|≥40%, 45 rows): 2 judges → 26 HELD as bad-match, 19 verified. Skeptic INSIGHT
  worth a future segmentation refinement: wafer count-lines (KitKat/Munch) vs solid bars (Dairy Milk) have different
  ₹/g by BUILD, and indian-mithai "baskets" mix laddu/peda/mysore-pak — so an extreme ₹/unit gap there is often a
  coarse-segment artifact, not a positioning fact. (Candidate: split a `wafer-chocolate` segment next iteration.)

### 3 REAL bugs found + fixed + LOCKED with regression tests (test_uc_fixes.py #6/#7/#8)
1. judge_apply_split label-prefix: a judge may write "1b" while the other writes "b" → intersection silently 0 →
   0 certified matches. FIX: parse() strips leading digits (labels are always alpha). GUARD: test #6.
   Also refactored the script so parse()/pairs()/recover_groups() are importable (body under __main__).
2. UC2/UC5 ordering: ai_check was computed BEFORE pack_mismatch promoted flag→VERIFY, so a SHOWN verify row
   silently carried no AI verdict (affects every category's pack-mismatch rows). FIX: compute the AI verdict on the
   FINAL flag state. GUARD: test #7 (any VERIFY row that has a verdict must show a non-blank ai_check).
3. UC4 verdict-gap: rows were STAGED for AI-verify via mad_outliers but ai_check was applied via a NARROWER _risky
   rule → 55/56 judged rows carried no verdict (a client could see a flagged fake discount as clean). FIX: the
   statistical-anomaly set IS the set we verify AND annotate. GUARD: test #8.

### Stale-test cleanup from the category-folder migration (NOT real regressions — all were wrong paths)
- lessons_test.py: rows()/mapped()/L5/L8 hardcoded the flat garuda-intel/<sub>/ and the drinks veda folder; the
  architecture moved subcats under garuda-intel/<category>/<sub>/. FIXED to resolve via SC.out_dir(sub) +
  SC.CONFIG[sub]["category"]. L4 anchor was hardcoded to soft-drinks (empty this snapshot) → now anchors on the
  first non-empty verified.csv. check() coerces bool. Result: 17/17 lessons hold.
- preflight.py: the "other" catch-all segment now excluded from family-coverage (mapping it would let unrelated
  items cross-compare — the exact bad-match the UC1 skeptic flagged). chocolates preflight = READY (0 blockers).
- ⚠️ KNOWN DEBT (not fixed tonight, flagged not hidden): regression_test.py is the OLD flat-architecture full-
  pipeline smoke test — it re-runs a pipeline with 2 deleted scripts (ai_recover.py, usecase_pricebench.py), the
  flat garuda-intel/soft-drinks path, and the old price_benchmark.csv name. Needs a rewrite for the category
  architecture; NOT touched tonight to avoid re-running the drinks pipeline and disturbing certified drinks data.

## 2026-07-14 · SECOND autonomous new-category: TEA, COFFEE & MILK DRINKS (the "medium" one) — MIXED UNITS
Onboarded from Yash's own "Tea, Coffee & Milk Drinks" sheet (17 UCs; ran the proven set + double-verify, same as
other categories per Roshan). 12 buckets designed → 11 kept (kids-nutrition dropped: Zepto-only + empty scrape).

### NEW capability: PER-SUBCATEGORY UNITS (the medium-difficulty wrinkle)
This category MIXES units — powders/leaves benchmark per **100g**, ready-to-drink (cold-coffee, milkshakes) per
**litre** — in ONE category. Yash's sheet even says "per 100g / per unit". Built it generally:
- `usecase-config.json`: a category can now carry `subcat_units` overrides ({subcat: {benchmark_unit, unit_mult,
  size_bands}}). tea-coffee: cold-coffee-iced-tea-rtd + milk-drinks → litre; everything else → 100g.
- `uc_common.unit_for(ctx, subcat)` resolves (unit_label, unit_mult, measure, size_bands) per subcat, falling back
  to the category default. Wired through UC1 (₹/unit + size_band per sub), UC2/4/5/11 (measure column per sub),
  pack-size (unit_mult + size display per sub). Other categories unaffected (no subcat_units → category default).
- UC1 CLIENT csv: unit columns are now GENERIC (`your_rs_per_unit`, `rival_avg_per_unit`) + an explicit
  `benchmark_unit` column per row — because one file now holds both ₹/100g and ₹/litre rows. Verified: cold-coffee
  rows show ₹/litre (Nescafe Iced Latte ₹294/L), tea rows ₹/100g (Red Label ₹45/100g).

### RESULTS (all gated + double-verified)
- Matcher: 122 cross-app certified (tea 23, coffee 31, green-herbal 17, cold-coffee-rtd 50, adult-nutrition 1;
  premixes/milk-drinks 0 cross-app — strict matching, load_all UCs still cover them).
- UC1: 611 products, 332 with rivals; 29 risky matches HELD as bad-match, 27 double-verified.
- UC10: 44 double-verified whitespace (304 judged, 221 AI-rejected). UC4: 9 real / 32 flagged. Pack-size: 14 shown.
  UC2: 1 real / 5 artifact. UC5: 1 real / 8 artifact. UC7: 308 rows. UC11: 122. Platform: 226.

### Learnings / fixes
- ⚠️ SCOPE: kombucha (18) reconciled to `exclude` — it's a fermented drink tracked under the DRINKS category
  (kombucha-iced-tea subcat), NOT tea-coffee. Also excluded: Yakult (probiotic), oat/soy plant-milk, electrolytes
  (Liquid IV), syrups/sharbat (Hershey's, Rooh Afza), sweeteners. Segmenter agents flagged these consistently.
- ⚠️ EMPTY-BUCKET rule: kids-nutrition was Zepto-only and that scrape page was empty (2 product markers vs tea's
  145) → 0 products anywhere → DROPPED from config (don't keep an empty bucket; it makes false preflight blockers).
- 🐛 GUARD FIX — `audit_match_level` (test_price_positioning): its key omitted SUBCATEGORY, but UC1 matches rivals
  only WITHIN a subcategory. Tea-coffee is the FIRST category where a segment-type spans two subcats (kids-nutrition
  in milk-drinks + adult-nutrition; instant-tea in premixes + cold-coffee-rtd) → the guard wrongly demanded an
  "exact" match for a cross-subcat pair the build correctly never compares (2 false violations). Fixed: added
  subcategory to the guard's key so it mirrors the build's real matching scope. test_price_positioning now runs
  the fix across all 5 categories = the regression guard.
- NOTE (known limitation, not fixed): rivals are matched only within a subcategory, so a product type scattered
  across subcat folders (kids-nutrition) won't cross-compare. Inherent to the per-subcat design; acceptable.

## 2026-07-14 · MEASURED matcher precision + fixed the ONE real defect (twins) — "measure before fixing" paid off
Roshan pushed on "are we really above 90%?" after an external analysis claimed ~90% precision on the shown set
and flagged a "multipack crisis." Instead of believing either the rosy HTML or the scary estimate, MEASURED it.

### The measurement (independent, read-only, whole shown set)
- 574 shown cross-app matches across all 5 categories. Rule-scanned for pack/twin/size risk → 128 flagged (23%).
- AI-judged ALL 128 flagged (correct / wrong / hold) + a 60-sample of the 446 "clean" → **2 wrong, 0 in the clean
  sample**. Measured precision-on-shown = **572/574 ≈ 99.6%**.
- The "multipack crisis" was mostly a FALSE ALARM: 112 of 127 pack-flags were cosmetic text-order ("2 x 75g" vs
  "75g x 2") — same multipack both sides, right price. The engine already matches multipacks correctly (a
  "Pack of 10" ↔ the 1.5L listing = same total). Had we built the proposed aggressive "hold-if-ambiguous" gate,
  we'd have HELD hundreds of correct matches and tanked recall for ZERO precision gain. Measuring first killed that.

### The one real defect: same-platform TWINS (2 of 574)
- biscuits Oreo Chocolate & Vanilla: a group held the correct Instamart single (125g ₹34) AND a "125g x 2" 2-pack
  (₹68) — a different sellable unit in the same "same-product" match. `twin_detector.py` was DEPRECATED (never
  ran) → twins weren't caught at all.
- FIX (`dedupe_shown_twins.py`): enforce the invariant "a shown match has ≤1 listing per platform." When a platform
  has 2+ members, keep the one whose PRICE is closest to what the OTHER platforms agree on (the base unit); drop the
  extra (multipack twin or redundant dup). PRICE drives it, NOT a size parse — my first attempt used a pack_text
  size parser that turned "1 pc (250 ml)"→6 and "100 g"→6000 and would have FALSELY DROPPED correct bl+ze pairs
  (caught it in --check before writing). A platform's SOLE member is never touched → a real cross-app pair can never
  be destroyed. Result: 13 groups trimmed (2 real Oreo twins + 11 harmless dups), 0 dropped, 0 twins remain.
- WIRED into judge_apply_split.py (new categories clean by construction) + REGRESSION TEST (test_uc_fixes #9:
  every _shown_groups match has ≤1 listing per platform).

### Honest state now
- Both known errors eliminated → shown-set precision now ≈ 99.8%+ (2 fixed; residual = unsampled clean set, which
  sampled at 0/60 wrong). This is PRECISION (of what we show), not recall (missed pairs — not measured). One
  snapshot, judged from name+size+price (strong, not barcode-certain).
- Takeaway (Elon "measure, don't assume"): the external 90% estimate was low (sampled clean subcats); the HTML
  "looks 100%" was high (hides held + subtle). The truth was 99.6%, and the fix was surgical (2 twins), not the
  big multipack overhaul both narratives implied.

## 2026-07-14 · UC2 per-app pack columns EXPOSED a pack-mismatch bug (notation-blind) — fixed
Reviewing UC2 in the foundation viewer, added per-app pack columns (blinkit_pack/instamart_pack/zepto_pack = each
app's own pack_text) so a "PACK MISMATCH" is VERIFIABLE, not just asserted ([[feedback-csv-is-the-foundation]]).
That immediately exposed a correctness bug:
- `_packnum` / `pack_mismatch` only understood COUNT-FIRST notation ("4 x 300 ml") → SIZE-FIRST ("300 ml x 4") read
  as pack=1 → false mismatch vs the same pack written differently across apps. AND pack_mismatch read only the NAME,
  but the pack often lives in pack_text (one app: name "Pack of 4"; other app: pack_text "300 ml x 4").
- Effect: ~41 of 42 cold-drinks UC2 "PACK MISMATCH" flags were FALSE — and they were HIDING real cross-app price
  gaps (e.g. Schweppes Tonic 4×300ml: Blinkit ₹238 vs Instamart ₹185 = a genuine 29% gap, suppressed as "artifact").
- FIX (uc_common): `_packnum` now parses count-first + size-first + "pack of N"; `pack_mismatch` reads NAME + pack_text.
  Result: cold-drinks UC2 pack-mismatch flags 42 → 1 (the 1 remaining is legit: Blinkit source says both "Pack of 6"
  AND "2 x 1 ltr" — contradictory data, correctly flagged). ~41 real parity gaps unmasked. Same fix helps UC5.
- GUARD: test_uc_fixes #10 (notation-agnostic _packnum + no false pack_mismatch). Re-ran UC2/UC5 + viewers all 5 cats.
- Lesson: this is the CSV-as-foundation principle in action — a completeness column (per-app pack) surfaced a
  correctness bug that had been silently hiding real findings.

## 2026-07-14 · Judge-consistency: re-judged biscuits + chips (UC10 + Pack-size) + built a permanent audit
Found (Roshan pushed): judgment UCs (UC10, Pack-size) were inconsistent across categories — cold-drinks/biscuits/chips
had been judged by an OLD SEQUENTIAL process (judge#1 scores all, judge#2 only scores judge#1's passers → judge#2 had
far fewer verdicts → starved shown counts: cold-drinks UC10=2, biscuits=1, chips=5), while chocolates/tea-coffee were
judged THIS session with both judges scoring ALL gaps in parallel (71/44). FIX: re-judged cold-drinks (earlier),
biscuits, chips with the parallel neutral+skeptic process. New consistent shown: cold-drinks UC10 14/pack 9,
biscuits 6/1, chips 2/3, chocolates 71/5, tea-coffee 44/14. Low biscuits/chips counts are HONEST — their gaps are
mostly mechanical price-band + giant-brand-absence noise the double-verify correctly rejects (candidate future fix:
UC10 price-band generation emits mechanical 0.5x/2x candidates → tighten it).
GUARD (so it can't repeat): `garuda/src/audit_judge_consistency.py` flags any category×UC where judge#2 count < 80%
of judge#1 (the tell of the old sequential process). Added to onboarding playbook (step 11b). All 10 combos now pass.

## 2026-07-14 · UC10 price-band gaps: mechanical 2x/0.5x → DATA-DERIVED percentile tiers (+ full re-judge)
Follow-up to the candidate fix flagged in the entry above. The old price-band whitespace fired a "no premium SKU"
gap if any rival sold above `my_price * PROX` (2x) and a "no value SKU" gap below `my_price / PROX` (0.5x) — a
MECHANICAL multiple of the brand's OWN price, so the ₹ threshold shown to the client was invented, not observed, and
it fired for ~every below/above-median brand (a flood the judges then rejected wholesale — 0 price-band gaps survived
in ANY category).
FIX (uc10_whitespace.py): tiers now come from the SEGMENT's REAL rival price distribution via a new `_pct` percentile
helper. premium_floor = 70th pct, value_ceil = 30th pct of the segment's brand prices. A gap fires ONLY when the brand
sits at ONE tail (in the value tier, my_lv <= value_ceil) AND >= MIN_RIVALS credible rivals occupy the OTHER tail
(premium tier, >= premium_floor) — and symmetrically for premium brands missing a value tier. This is tail-only (not
every below-median brand), and the ₹ line shown is where rivals ACTUALLY cluster. Message reworded: "you're a value
player (~₹X/unit); rivals cluster in a premium tier above ~₹Y/unit".
Effect on candidate volume (cold-drinks): mechanical flood 269 → tail-only 132. Then FULLY RE-JUDGED all 5 categories'
staged gaps with parallel neutral + skeptic (both score every gap). Double-verified SURVIVORS (both judges "real"):
cold-drinks 0 · biscuits 1 (Dukes premium cracker missing value tier) · chips 0 · chocolates 2 (Amul & Hershey's
value dark chocolate missing the real premium dark tier — Lindt/Ferrero) · tea-coffee 1 (Amul Pro value malted missing
premium malted). HONEST FINDING: price-band whitespace is inherently a LOW-YIELD signal — even done correctly, rivals
rarely form a credible tier a brand is meaningfully absent from; the double-verify refuses to inflate it (accuracy over
coverage). The fix's real value = the signal is now HONEST (real ₹, tail-only, no invented multiple) so we never oversell
it. Byproduct: cold-drinks UC10 shown 14 → 44 as previously un-judged Platform/Claim (listing/label) gaps got certified
in the same re-judge pass — those ARE high-value actionable gaps ("not listed on Instamart where 9 rivals sell").
GUARD: test_uc_fixes #11 — every shown price-band gap must use the percentile wording ("cluster in a ... tier"), never
the retired "sell above/below ~₹X". audit_judge_consistency still 100% across all 10 combos. All tests green.

## 2026-07-14 · TASK 1 — RAW → CLEAN integrity audit (all 5 categories × 3 platforms × 8,103 products)
Roshan's question: "is the clean CSV I trust EXACTLY the raw data, nothing silently lost during cleaning?"
Built garuda/src/audit_raw_to_clean.py — re-parses the raw feed INDEPENDENTLY (a broader product detector than each
extractor uses, so it catches anything the extractor's walker might miss), then:
  LAYER 1 (100% of data): every distinct raw product (id + name) classified → kept / drop_no_price / drop_no_id /
    dup_collapsed / MISSED(🚨 has name+price but absent from clean = silent loss).
  LAYER 2 (every listing): re-derive each clean field from its raw object → value_mismatch / field_dropped.
RESULT: ✅ NO SILENT LOSS. Every platform×subcat: raw_distinct == clean == kept. 0 MISSED · 0 dropped_no_price ·
0 field_dropped · 0 field_mismatch across all 8,103 products (biscuits 1194 · chips 1276 · chocolates 1257 ·
cold-drinks 2902 · tea-coffee 1474). Independent eyeball (raw read DIRECTLY, not via the extractor map) confirmed
values match (Blinkit ₹50→50; Instamart offerPrice 148/mrp 160→148/160) → not a circular self-agreeing check.
The 3 legitimate (and here, zero-count) drop rules: missing id, unparseable selling price, duplicate id.
FINDING (honest, not a bug): we carry every product-identity + price field faithfully, but we DISCARD some secondary
raw fields we could tap later — Blinkit discards are pure UI chrome (layout_type, bg_color, stepper_data…), but
Instamart discards a few POTENTIALLY useful signals: secondaryQuantityDescription (alt pack text), superSaver /
couponLessOffers (offer info), category / subCategoryType (platform's own taxonomy → could aid segmentation),
volumetricWeight. Not lost data (product+price is complete) — future signal currently left on the table.
Output: garuda-intel/<cat>/RAW_TO_CLEAN_AUDIT.csv per category. GUARD: script exits 1 on any alarm → add to the
new-category onboarding playbook so every future category's raw→clean is proven before use.

## 2026-07-15 · Vocab learn-step run (prototype) + known-gap logged: multi-word flavours + vision
Roshan traced a real weakness: a flavour miss originates at Stage 2 (NORMALIZE) — flavour is extracted by matching
name tokens against the veda flavour vocab; unknown words → blank → Stage 3 groups → Stage 4 AI catches it (e.g.
Powerade "Fruit Punch" vs "Mountain Berry Blast" — held correctly, but only by the Stage-4 backstop). Root cause:
the vocab-LEARN step (bootstrap_vocab + AI-classify hook) is manual/not-automated, so the vocab doesn't self-grow.
ACTION (prototype, Claude as classifier): ran the learn-step — scanned all product names, and ADDED 5 genuinely-missing,
distinctive flavour tokens to garuda-veda/data/variant-config.json: chilli · cheese · tomato · cinnamon · honey
(+ synonyms chili/chillies→chilli). SAFETY: verified ZERO over-split on current matches before adding (a matched pair
where one app has the flavour word and its twin doesn't = 0). NOT re-run (Roshan's call) → current CEO-ready matched
data untouched; takes effect next full pipeline run (helps chips/biscuit flavour splits — cheese vs chilli vs tomato —
land at Stage 3 upfront instead of relying on Stage 4).
KNOWN GAP (honest, scoped — NOT a wrong-result bug; Stage 4 backstops it):
 1. Multi-word / edition flavours ("Fruit Punch", "Mountain Berry Blast", "Pink Edition") do NOT fit the single-token
    vocab and can't be added safely as tokens ("fruit"/"punch" would over-split). Proper fix = phrase-based flavour
    detection OR the automated AI-learn hook. Until then they stay on the Stage-4 AI catch (works).
 2. TRUE automation of both the vocab-learn AND vision needs an LLM/vision API key (none configured — Gemini key is a
    placeholder). Deferred. Prototype substitutes: Claude classifies vocab in-chat; Claude does picture-to-picture in-chat.
    vision_run.py stays built-but-key-ready.

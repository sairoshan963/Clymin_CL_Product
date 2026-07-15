# New-Category Readiness — bugs & issues found (2026-07-13)

## ✅ STATUS 2026-07-13 — CLEARED: #2 chocolates mismatch (removed from config) · #6 family maps (biscuits+chips
## added → segment_families 334 types/48 families) · #4 reusable segmenter (segment_classify.py) · #9/#10 preflight.py
## + dynamic tests. REMAINING (quality, non-blocking): per-category parent_company adds (#7), scope re-tune per cat (#8).


Audit of what breaks when a NEW category (beyond drinks/biscuits/chips) is run through the 9 use cases.
Method: dry-ran all 9 UCs on `chocolates` (configured but no data) + code review of shared logic.
**Headline: nothing CRASHES (all 9 exit 0) — the danger is SILENT EMPTY / degraded output that looks "done".**

## 🔴 CRITICAL — will bite (silent-wrong, empty, or live inconsistency)

1. **Silent empty output, no alarm.** A new category runs to exit 0 and writes CSVs even when required inputs are
   missing (subcategories.py entry, usecase-config entry, clean data, `_brand_aliases.json`, `_segments_*.json`).
   → you can hand Yash an EMPTY/partial report thinking it's done. No preflight says "this category isn't ready."

2. **Config mismatch (live now): `chocolates`.** It's in `garuda-veda/usecase-config.json` but NOT in
   `subcategories.py` CONFIG → running it yields **0 products silently**. Any half-onboarded category hits this.

3. **Double-verify holds EVERYTHING for a new category.** Verdict files are per-category and empty for a new cat,
   so UC1/UC2/UC4/UC5/UC10/Pack-size show ~0 rows ("awaiting AI") until the judge passes are run. Correct by design,
   but with no clear message it reads as "the report is broken/empty."

4. **Segment classification is NOT general.** Only `_classify_chips_wafers.py` exists (chips-specific). A new
   category can't get its `_segments_*.json` without a bespoke classification pass → UC1/UC10/Pack-size get nothing.

## 🟠 QUALITY — runs, but DEGRADED (fewer/weaker results, not wrong)

5. **No size standards → no snapping.** `standards_for` returns empty for a new cat → `snap()` leaves sizes raw →
   248ml vs 250ml won't match → fragmented size-based rival matching → fewer rivals in UC1/UC10/Pack-size.
   Fix: run `size_strategy.py` for the new category.

6. **Beverage-family map is drinks-only** (199 drink segment types). A new cat's types aren't in it → `family_of`
   returns the type itself → UC10 flavour-gaps only fire within an EXACT type → fewer/weaker gaps.
   Fix: build a per-category family map (same AI-grouping step we used for drinks).

7. **parent_company.json is thin** (~72 brands). A new cat's brands aren't mapped → no sibling detection → UC10 may
   flag "you lack what your sibling has" and UC1 may count a sibling as a rival. Fix: add the new cat's parents.

8. **Scope suspect-builder is drinks-specific.** The alcohol/dessert-syrup regex would WRONGLY flag real products in
   some categories (e.g. "Hershey's chocolate syrup" tokens in a chocolates category). The PIPELINE is safe (reads
   only the confirmed `_scope.json`), but the scope-BUILD step must be re-tuned per category, not reused blindly.

## 🟡 PROCESS

9. **No onboarding checklist / preflight script.** The steps to make a category "ready" (both configs → Part 1 clean
   → Part 2 normalize → segment-classify → brand-aliases → size-standards → family map → run UCs → run verify passes)
   are implicit and scattered. Easy to skip one and ship partial.

10. **Tests hardcode the 3 categories** (`CATS = (...)`), so a new category has ZERO regression coverage.

11. **Stray `garuda-intel/_variant/` folder** (empty) — harmless clutter; confirm nothing globs it as a category.

## THE FIX (theme): a NEW-CATEGORY PREFLIGHT + onboarding
- A `preflight.py` that, for a category, checks every required config+data file exists and PRINTS a ready/not-ready
  report (turns "silent empty" into "loud: missing X, Y") — and the UCs refuse or loudly warn if not ready.
- Derive the per-category assets: size standards (`size_strategy.py`), family map (AI group), parent-company adds.
- A general segment-classifier step (not chips-only).
- Add the new category to the test category list.
- Fix the chocolates config mismatch (add to subcategories.py or remove from usecase-config until ready).

---
## ✅ ALL new-category issues cleared (2026-07-13). ONBOARDING PLAYBOOK for a new category:
0. ⛔ **READ THAT CATEGORY'S OWN SHEET FIRST** in `Q-Commerce Use Cases by Category.xlsx` → take ITS use-case
   list, ITS benchmark unit, and ITS category-specific extras. NEVER copy another category's use cases. The ~15
   core repeat, but the UNIT + the last extras differ per sheet (drinks: Price-point ₹5/10/20 + Seasonal;
   pharma: Claims & compliance + Premiumisation; bath&body: Fragrance/claim + Premiumisation). (Golden rule —
   `usecase-config.json` REFUSES any category not listed, so an assumed unit/use-case set is impossible.)
1. Add the category's subcategories to `garuda/src/subcategories.py` CONFIG.
2. Add its `benchmark_unit` + `unit_mult` to `garuda-veda/usecase-config.json`.
3. Get scraped data in `garuda-intel/<cat>/<subcat>/{blinkit,instamart,zepto}_clean.json` (Akash).
4. Run Part 2 normalize (`normalize_part2.py`) → `normalized.json` per subcat.
5. Run the general segmenter: `segment_classify.py --stage` → AI classify → `--apply` (writes `_segments_*.json`).
6. Build brand aliases (`_brand_aliases.json`) + size standards (`size_strategy.py`) + a family map (AI-group the
   segment types into `garuda-veda/segment_families.json`) + parent-company adds for its big brands.
7. SCOPE (only if the category has out-of-category contamination — MEASURE first): define category-appropriate
   out-of-scope patterns (NOT the drinks alcohol/syrup regex), AI-confirm suspects, write `_scope.json`.
   Measured 2026-07-13: chips = clean (skip); biscuits = ~15 minor (spreads/ragi-chips) — low priority, gate catches downstream.
8. **CROSS-APP MATCHER** (needed for UC2/UC5/UC11 — they compare the SAME product across apps): `mapper.py` →
   `mapped.json` → `judge_prep_split.py` stages held clusters → 2 AI judges (NEUTRAL group-same + ADVERSARIAL
   split-if-unsure) → `judge_apply_split.py` intersects → `_shown_groups.json` (a match is certified only if BOTH
   judges agree). Segments alone only power the load_all UCs (UC1/UC4/UC10/Pack-size/Platform).
9. **MATCHED_PRODUCTS.html** — MANDATORY per category: `GARUDA_CATEGORY=<cat> python3 make_matched_page.py` builds
   the visual proof page (every certified match: images + link + reason + how-verified) a human can eyeball.
10. `python3 preflight.py` → must be READY (no blockers) before running use cases. It also WARNS if matches are
    certified but the match page or _shown_groups are missing.
11. Run the UCs (that category's set from its sheet), then the AI double-verify passes (judge#1 + judge#2) on EVERY
    judgment UC (UC1/UC2/UC4/UC5/UC10/Pack-size) so shown rows are trusted (both judges must accept → shown).
    NOTE: every UC's columns (rival_count, gap_rs, per-app price/MRP, denominator, your_range, rivals_on_missing,
    the notation-safe pack_mismatch, etc.) are BAKED INTO the UC scripts — a new category gets them automatically.
11b. **AUDIT JUDGE CONSISTENCY:** `python3 audit_judge_consistency.py` — every category's UC10 + Pack-size must be
    double-verified by the SAME process (both judges score ALL staged gaps → judge#2 count ≈ judge#1). Catches the
    old sequential process that starved a category (found 2026-07-14: cold-drinks/biscuits/chips). Exit 1 = re-judge.
11c. **AUDIT RAW → CLEAN (run whenever NEW RAW is added):** `python3 audit_raw_to_clean.py` — proves the clean files
    faithfully represent Akash's raw scrape (no product silently lost, no field dropped/mangled). Independently
    re-parses raw; exit 1 on any alarm. THEN `python3 audit_empty_fields.py` → writes garuda-intel/EMPTY_FIELDS_REPORT.csv
    (every empty cell proven to be empty in raw too, not our drop). **preflight.py now ENFORCES this** — it reads
    RAW_TO_CLEAN_AUDIT.csv and BLOCKS if any product is MISSED / field dropped. (Task-1 audit, 2026-07-14 — 8,103 faithful.)
11d. **REGENERATE COUNTS (run whenever a NEW CATEGORY or new raw is added):** `python3 counts_by_category.py` →
    updates garuda-intel/COUNTS_BY_CATEGORY.csv (category → subcategories → per-platform counts + grand total). Also
    `python3 match_coverage.py` for the per-subcat matched/unsure coverage view.
11e. **REFRESH THE MASTER DB (run whenever a NEW CATEGORY, new raw, or a vocab/segment change happens):**
    `bash garuda-db/refresh_db.sh` — rebuilds the Postgres master DB from the current clean/normalized/mapped JSON
    + veda dictionary (build → load → over-merge guard). The build GLOBs all subcategories + re-reads all veda files,
    so a new category / new flavour / new brand-alias is picked up with ZERO code change — you just run this one
    command. NOT auto-triggered (kept manual + visible so you always know when the DB changed). The DB is
    mapping-engine data only (clean→normalized→matched→stage4 + dimensions + veda mirror); NO use-case data. See
    garuda-db/MASTER_DB_README.md. NOTE: normalize (Stage 2) only re-TAGS products with the current vocab — it does
    not grow the vocab or set segments; those are separate steps. The DB reflects all of it only after this refresh.
12. **BUILD THE VIEWERS:** `GARUDA_CATEGORY=<cat> python3 make_uc_viewer.py` → one clean browsable HTML per UC CSV in
    `garuda-intel/<cat>/_viewers/`. Re-run anytime the CSVs change (re-reads live files). This is how a human eyeballs
    the foundation ([[feedback-csv-is-the-foundation]]).

## Parent-company: biscuits + chips now mapped (ITC/Britannia/Parle/Mondelez/PepsiCo groups) → parent_company.json 139 brands.

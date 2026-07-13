# Garuda · DATA ASKS for Akash (scraping team)

> The engine + use cases are only as good as the data. These are the concrete scrape asks,
> ranked by leverage. Transparent + GitHub-travelling (mirrors Claude memory `project-goldset-needs-scrape-data`).

## 🥇 #1 — HARD IDENTIFIERS (barcode / FSSAI / weight / manufacturer)  ← highest leverage
- **Fields:** BARCODE (EAN/UPC/GTIN), FSSAI license number, exact net weight (g/ml), manufacturer.
- **Why:** turns matching from **JUDGED** to **PROVABLE**. Same barcode/FSSAI = same product, a FACT (no opinion, no AI-vs-AI). Also makes the answer-key (gold set) **autonomous** (no human needed) — the single thing blocking a fully self-certifying pipeline.
- Roshan flagged early: "FSSAI id is common across platforms." Current Blinkit scrape gives almost no structured fields → this is a real gap.

## 🔴 #1b — DATA BUG (found by QA 2026-07-12): Instamart catalog CLONED across subcategories
- **What:** on INSTAMART, the SAME catalog file was written into EVERY subcategory folder of a category, each just re-tagged with the folder's subcategory. Confirmed:
  - `chips-namkeen/instamart`: the identical 62-product catalog in all 4 subcats (nachos, namkeens, chips-wafers, popcorn).
  - `biscuits/instamart`: identical 52-product catalog in digestive-biscuits + glucose-marie.
  - Blinkit + Zepto = CLEAN everywhere; all of cold-drinks-juices = CLEAN.
- **Impact:** fabricated per-subcategory Instamart presence for chips + biscuits → inflated share-of-shelf (UC7), duplicated discount rows (UC4), wrong segment membership (UC1). The TRUE subcategory of each Instamart product is LOST (overwritten with the folder name), so we can't recover it downstream.
- **Our stopgap:** `uc_common.load_all` now dedupes by (app, source_id) so it's counted once (no over-count), and `uc_guards.audit_duplicate_platform_catalog` DETECTS this so it can't silently ship. But the true subcat tagging can't be recovered by us.
- **ASK:** re-deliver Instamart chips-namkeen + biscuits with each product in its CORRECT subcategory (not the whole category cloned into every folder). Verify no two subcategory files share an identical source_id set.

## 🥈 #2 — FULLER Instamart / Zepto scrapes
- **Why:** ~85-90% of products currently appear on only ONE app → they can't match (nothing to match against). Blinkit is thick (1866 drink listings) but Instamart (807) and Zepto (229) are thin.
- **Impact:** more overlap → many more matches → more use-case coverage. The match count is capped by scrape depth, NOT the engine.
- Also: 3 drink subcats are single-platform-only in the current pull (milk-based, kombucha, concentrates) → 0 matches possible.

## 🥉 #3 — TIME-SERIES (scrape repeatedly, e.g. daily)
- **Why:** unlocks 3 use cases that need price/offer OVER TIME:
  - UC3 Repricing-speed · UC6 Promo-calendar · UC9 New-brand/SKU detection.
- Single snapshot can't do these. Need the SAME products scraped across days.

## #4 — EXTRA per-product fields
- **Listing position / rank** (where a product appears in the app listing) → unlocks UC8 (visibility).
- **Ratings & reviews** → unlocks UC12 (ratings tracking).
- **Packaging format** (bottle/tetra/jar) is only inconsistently in names → capturing it explicitly would resolve the "twin" cases without vision.

## Summary table
| Ask | Unlocks | Priority |
|---|---|---|
| Barcode / FSSAI / weight / mfr | PROVABLE matching + autonomous answer key | 🥇 highest |
| Fuller Instamart/Zepto scrapes | more matches (overlap ceiling) | 🥈 high |
| Time-series (repeated scrapes) | UC3, UC6, UC9 | 🥉 medium |
| Listing position | UC8 | low |
| Ratings & reviews | UC12 | low |

## 🔴 #5 — SUBCATEGORY / SEGMENT QUALITY (found by AI-verify, 2026-07-13)
- **What:** subcategory folders MIX unrelated product types, which corrupts rival-matching (UC1) + gaps (UC10):
  - `cold-drinks-juices/cold-coffee-iced-tea` contains cold-coffee + iced-tea + **KOMBUCHA** (Toyo, Mossant, Sbooch, Atmosphere Studio) — kombucha is a fermented tea, NOT cold coffee.
  - `cold-drinks-juices/hydration-drinks` mixes sports-drinks + ORS + flavoured-water.
  - `chips-namkeen` traditional-namkeen: peanuts, chakli, murukku, khakhra, papad all lumped together and compared to each other.
- **Impact:** our AI-verify HELD 13 UC1 rows + rejected many UC10 gaps as "bad match / mislabel" — real signal lost to a taxonomy problem.
- **Our stopgap:** beverage-family grouping (garuda-veda/segment_families.json) + AI match-verify catch the worst; a re-classification pass corrects segments. But cleaner subcategory tags at source would remove the need.
- **ASK:** tag each product with a TIGHTER, TRUE subcategory (don't merge kombucha into cold-coffee; separate namkeen types). Even a coarse "product_type" field per SKU would let us segment correctly.

## 🔴 #6 — PLATFORM COMPLETENESS (found by UC10 double-verify, 2026-07-13)
- **What:** UC10 platform gaps ("brand X not on Blinkit") for UBIQUITOUS national brands (Sting, Real, Tropicana, Britannia Bourbon) are AMBIGUOUS — a second AI judge flagged them as *more likely a SCRAPE MISS than a true absence* (these brands are everywhere).
- **Impact:** we can't tell a genuine platform gap from an incomplete scrape → double-verify held them, shrinking shown gaps.
- **ASK:** confirm scrape COMPLETENESS per (app × pincode) — ideally a signal for "we captured the full listing page, not a partial pull." Or scrape the same query on each app so absence is trustworthy.

## 🔴 #7 — PRIVATE-LABEL brands (found 2026-07-13 when trying to build the Private-label threat use case)
- **What:** the scrape captured ZERO platform own-brands — none of Zepto (Relish / Bites by Zepto), Blinkit
  own-label, or Instamart own-label appear in any of the 517 brands across drinks/biscuits/chips.
- **Impact:** the "Private-label threat" use case (a top brand-CEO worry: is the platform's own cheaper brand
  eating my sales?) CANNOT be built — no data.
- **ASK:** include the platforms' OWN/private-label products in the scrape (they usually show with a platform-named
  or store brand). Then we can flag where a private label undercuts a national brand in each segment.

# Garuda · USE CASES layer (the product on top of matching)

> The matching engine answers "which products are the same/compete". The USE CASES turn that
> into the DECISIONS clients pay for. This doc is the transparent, GitHub-travelling source of
> truth for the use-cases layer. (Mirrors Claude memory `project-usecases-layer` — but this file
> is laptop-proof.)

## What a use case IS vs the client deliverable
- **Yash's `Q-Commerce Use Cases by Category.xlsx` = the SPEC / menu.** 31 sheets (one per CATEGORY).
  Each use case has 6 columns: **Use case | How it works | Data needed | Brand impact | Measurable impact (example) | Target buyer.** It DESCRIBES each use case — it is NOT the client output.
- **The DELIVERABLE = the actual computed insight**, per category, per location, filtered to ONE client's brand, framed as a DECISION ("you're undercut on X → fix it, worth ₹Y").

## The 12 CORE use cases (same ~12 in every category)
| # | Use case | Buyer | Buildable now? |
|---|---|---|---|
| UC1 | **Competitive Price Positioning** (per-client-product: find real rivals → normalize ₹/L or ₹/100g → above/below/at-par per retailer) → `PRICE_POSITIONING.csv` | Category/Revenue mgr | ✅ NOW |
| UC2 | Cross-platform price parity | Pricing/Revenue mgr | ✅ NOW |
| UC3 | Repricing-speed tracking | Pricing mgr | ⏳ needs time-series |
| UC4 | Discount & offer depth | Trade-marketing mgr | ✅ NOW |
| UC5 | Fake-discount (MRP inflation) | Pricing/Compliance | ✅ NOW |
| UC6 | Promo-calendar detection | Trade-marketing mgr | ⏳ needs time-series |
| UC7 | Share-of-shelf | Key-accounts mgr | ✅ NOW |
| UC8 | Listing-position/visibility | E-comm/Growth mgr | 📥 needs rank data |
| UC9 | New-brand / new-SKU detection | Strategy/CI | ⏳ needs time-series |
| UC10 | Gap / white-space (= P1 competitor-mapping) | Strategy | ✅ NOW |
| UC11 | Out-of-stock / availability | Supply-chain | ✅ NOW (point-in-time) |
| UC12 | Ratings & reviews | Brand/Marketing head | 📥 needs reviews data |

## The build pattern — WORKER → CHECKER → AI-VERIFY (same discipline as matching)
- **WORKER** = deterministic CODE — compute the metric (price gap, ₹/unit, share). Exact, traceable to real data, never invented.
- **CHECKER** = rules — sanity guard (impossible values, outliers; distinguish OUT-OF-STOCK from NOT-SCRAPED; only build on certified matches).
- **AI-VERIFY** = judgment — "is this insight correct · sensible · actionable · not misleading?" Double-verify high-stakes (compliance). Big price gaps (≥40%) → AI-verify ("real promo or match/pack error?") before shipping.

## HARD RULES (accuracy must not leak at the use-case layer)
1. **Use cases run ONLY on CERTIFIED matches** (`_shown_groups`) → the insight inherits the match's trust.
2. **1 use case = 1 file, PER CATEGORY, never mixed** (Yash gets one clean sheet per use case). e.g. `UC1_PRICE_BENCHMARK.csv`, `UC2_PRICE_PARITY.csv`.
3. **Compare at SUBCATEGORY, package at CATEGORY** — chips compete with chips (like-with-like); the file is per category with a `subcategory` column inside for drill-down.
4. **Every row tagged `pincode · city · snapshot_date`** — clients filter by location at scale.
5. **Follow Yash's 6-column spec** — include BRAND (client filters their brand vs rivals) + brand-impact + measurable-impact + target-buyer. Output DECISIONS, not raw data.
6. **Each category has its OWN STYLE** — units (₹/litre drinks, ₹/kg biscuits/chips, ₹/piece eggs), category-specific extra use cases (Cold Drinks adds Pack-size&format, Private-label threat, Seasonal, Price-point integrity ₹5/10/20), and nuances (chips=flavour, drinks=formulation). READ Yash's per-category sheet first; never copy-paste one category's style onto another.

## Build loop (iterate BY USE CASE)
```
For each use case:
  1. read Yash's sheet for the category (units + category-specific + nuances)
  2. BUILD logic once (worker → checker → AI-verify)
  3. RUN across all available categories (drinks · biscuits · chips)
  4. VERIFY (checker + AI-verify + web/spot-check)
  5. move to next use case
New category added later → re-run all built use cases on it.
```

## Status (2026-07-11)
- ✅ **UC1 Price benchmark** + **UC2 Cross-platform parity** — built for all 3 categories (drinks/biscuits/chips), split into separate files, location-tagged. Big-gap AI-verify caught 1 suspect (Britannia Choco Stars, size mismatch) → held. Scripts: shared `src/uc_common.py` loader → `src/uc1_benchmark.py`, `src/uc2_parity.py` (+ `uc_price_page.py`). 1 UC = 1 file.
- ⬜ TODO: switch UC1 unit to **₹/litre (liquids) / ₹/kg (solids)** to match Yash exactly; add BRAND column + decision framing to fully meet the 6-col spec.
- ⬜ NEXT: UC5 fake-discount/MRP-inflation → then UC4, UC7, UC10, UC11.

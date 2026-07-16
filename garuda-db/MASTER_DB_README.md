# Garuda Master Database

The single, queryable source of truth built from the pipeline output
(clean → normalize → match). Powers dashboards, client reports and AI insights.

## What's inside — 18 tables (veda dictionary + dimensions + pipeline stages)
**Veda reference** (the engine's dictionary, mirrored from `garuda-veda/*.json`; files stay the source, DB is a rebuilt copy):
| Table | Holds |
|---|---|
| `veda_flavours` | the 50 known flavours |
| `veda_forms` | pack formats (bottle/can/tetra/pouch…) |
| `veda_add_ins` | variant add-ins (malai/probiotic/organic…) by axis |
| `veda_flavour_synonyms` | synonym → flavour |
| `veda_sugar_tokens` | token → zero/diet/light |
| `veda_brand_aliases` | alias → canonical brand |
| `veda_segment_families` | segment → family |
| `veda_category_config` | benchmark unit + mult per category |


**Dimensions** (each descriptor stored once):
| Table | Rows | Holds |
|---|---|---|
| `categories` | 40 | category + subcategory |
| `brands` | 801 | each brand once |
| `segments` | 154 | segment type (rival arena: cola, potato-chips, black-tea…) |
| `platforms` | 3 | Blinkit / Instamart / Zepto (+ code BL/IN/ZE) |
| `snapshots` | 1 | snapshot_date + pincode + city |

**Pipeline stages** (the DB mirrors the per-subcategory CSVs — every stage is queryable):
| Table | = which CSV | One row per |
|---|---|---|
| `clean` | `*_clean.json` (Stage 1 raw) | app listing per shelf |
| `normalized` | `normalized.json` (Stage 2 ID card) | app listing |

**Core** (Stage 3 matched + Stage 4 verify):
| Table | One row per | Key | Points to |
|---|---|---|---|
| `products` | real product | `cly_id` | brand_id, category_id, segment_id (+ size/pack/flavour/sugar) |
| `listings` | app listing | `lst_id` (LST-BL/IN/ZE-…) | cly_id, platform_id · `status` = matched/single/unsure/held (Stage 4) |
| `observations` | listing × snapshot | (`lst_id`,`snapshot_date`) | price/mrp/in_stock + `created_at` · **APPEND-ONLY** |

**Views** (no joins to write): `v_matched` (product × app × price) · `v_single` · `v_unsure`
· `v_held` (the Stage-4 buckets, each on its own) · `v_stage4_result` (status + price gap per
product) · `v_stage4_counts` (matched/single/held per subcat) · `v_stage_counts`
(clean→normalized→matched per subcat). `clean.lst_id` / `normalized.lst_id` tie a listing across all stages.

- **CLY id** = our product id, same product across apps/cities/time. Resolved **across subcategories** — the same product filed under two shelves gets ONE CLY (identity-merge in the build).
- **LST id** = our listing id (`platform|source_id|pincode`).
- **Two lifecycles:** rebuild tables (dims, veda, clean, normalized, products, listings) reflect the current scrape and are dropped+rebuilt each load. **`observations` is append-only** — created once, never dropped, so price/stock history genuinely accumulates across snapshots (`INSERT … ON CONFLICT (lst_id, snapshot_date) DO NOTHING`). New city/date → append, no schema change.
- **Listing→product is name-resolved:** when the same physical listing was scraped under multiple shelves and the matcher mapped it into differently-named products, the build attaches it to the **name-matching** product and logs the rest to `data/build_conflicts.csv` (never a silent drop). Products that end up owning no listing are logged to `data/build_dropped_products.csv`.
- **Reproducible:** the built `data/*.csv` are committed (the `garuda-intel/` JSON they derive from is gitignored), so a fresh clone can load the DB. The guard fails on an empty build.

## Setup / run (one time)
```bash
# 1. Postgres in Docker (host port 5435)
cd garuda-db && docker compose up -d

# 2. Python deps (isolated venv — avoids the OS pip lock)
cd .. && python3 -m venv .venv && .venv/bin/pip install -r garuda-db/requirements.txt

# 3. build CSVs from the JSON, then load into Postgres
.venv/bin/python garuda-db/build_master_db.py
.venv/bin/python garuda-db/load_postgres.py
```
Connect: `PGPASSWORD=garuda psql -h localhost -p 5435 -U garuda -d garuda`

## Scripts
| File | Does |
|---|---|
| `build_master_db.py` | JSON → mint LST ids → `data/*.csv` (no DB needed) |
| `load_postgres.py` | create schema + `COPY` the CSVs into Postgres |
| `fix_cly_collisions.py` | one-off: split over-merged CLY ids (already applied) |
| `check_no_overmerge.py` | integrity guard on the built CSVs — fails on empty build, listing→>1 product, orphans |
| `refresh_db.sh` | one command: build → load → guard (run on new category / raw / vocab change) |
| `schema.sql` | the 18-table schema (6 veda + 5 dims + clean + normalized + 3 core); observations append-only |
| `views.sql` | convenience views (v_matched, v_single/unsure/held, stage counts) |

## Example queries
```sql
-- a product across all 3 apps, dimensions resolved to names
SELECT p.display_name, b.brand, s.segment_type, pl.platform, o.price, o.mrp
FROM products p
JOIN brands b        ON b.brand_id=p.brand_id
LEFT JOIN segments s ON s.segment_id=p.segment_id
JOIN listings l      ON l.cly_id=p.cly_id
JOIN platforms pl    ON pl.platform_id=l.platform_id
JOIN observations o  ON o.lst_id=l.lst_id
WHERE p.cly_id='CLY0000375';

-- products per category
SELECT c.category, count(*) FROM products p JOIN categories c ON c.category_id=p.category_id
GROUP BY c.category ORDER BY 2 DESC;

-- biggest rival arenas
SELECT s.segment_type, count(*) FROM products p JOIN segments s ON s.segment_id=p.segment_id
GROUP BY 1 ORDER BY 2 DESC LIMIT 10;
```

## Current load (snapshot 2026-06-29, Bangalore 560001)
- 40 subcategories · 801 brands · 151 segments · 3 platforms · 1 snapshot
- products **5,943** · listings **6,811** · observations **6,811**
- build resolved: 1,075 cross-subcat identity merges · 155 listing conflicts (name-matched, logged) · 71 over-grouped extras removed · 16 products dropped-with-log
- integrity: 0 orphans · 1 product per physical listing · 0 shown products bundle multiple SKUs · matching accuracy 100% / 96.7% (cold-drinks gold set)
- segment set on **5,196 / 5,943** products; the rest are out-of-stock/unmatched brands with no in-stock group to inherit a segment from.

## Use-case result tables (the insight layer)
`load_usecases.py` loads the UC outputs (`garuda-intel/<cat>/UC*.csv`) into the DB as tables, unioning
all categories — so insights are queryable/joinable with the catalog: `uc1_price_benchmark`,
`uc1_price_benchmark_client`, `uc2_price_parity`, `uc4_discount_depth`, `uc5_fake_discount`,
`uc7_share_of_shelf`, `uc10_whitespace`, `uc11_availability`, `uc_platform_coverage`, `product_rivals`.
They join to `products` on `cly_id`. Column types are inferred; each table is dropped & rebuilt from the CSVs.

**Full refresh order:** `refresh_db.sh` (core DB) → regenerate the UC CSVs (the UC scripts, which read the DB)
→ `python3 load_usecases.py`. Run the UC regen BEFORE load_usecases so the insight tables aren't stale.

## Refresh behaviour (add / edit / delete)
Run `bash garuda-db/refresh_db.sh`. **Two lifecycles:**
- **Rebuild tables** (dims, veda, clean, normalized, products, listings) are a **full mirror** of the current `garuda-intel/` + veda — add/edit/delete on disk is reflected exactly after refresh (deleted data disappears, nothing stale lingers).
- **`observations` is append-only** — a refresh with a NEW `snapshot_date` *adds* rows; existing dates are untouched (`ON CONFLICT DO NOTHING`). Price/stock history accumulates and is never wiped. To truly remove a snapshot's prices you must `DELETE` them explicitly.

Nothing is automatic — the DB changes **only when you run the refresh** (manual + visible by design).
Caveat: the id catalogs (`listing_catalog.json`, `master_catalog.json`) are append-only — a deleted category's old ids stay *reserved* but never appear in the DB (ids never reused).

## Honest notes
- `status` on a listing = matched / single / unsure / held. It is uniform per product (one verdict per CLY).
- **Over-merge fix + name-aware ownership:** empty `variant` had let different products share one CLY (split by name, precision-safe); and the same physical listing scraped under multiple shelves is attached to the name-matching product (`build_conflicts.csv`), not silently dropped. Deeper cure = fuller flavour vocab + cross-subcategory matching upstream (ongoing).
- **Over-grouping quarantine (precision-first):** the matcher's `extras` sometimes bundled different SKUs under one product. The build drops name-mismatched extras (`build_dropped_extras.csv`), and as a safety net any product still owning 2+ different-named listings on one platform is forced to `held` (flag_reason "over-grouped…") so it's never shown as matched/single. The guard fails if any shown product bundles multiple SKUs.
- **Time-series is live but lightly exercised** — the append-only mechanism works (verified by loading a 2nd date), but only 1 real snapshot exists so far. `snapshot_date` is still supplied via `GARUDA_SNAPSHOT_DATE` (default in build) — wire it from real scrape metadata before multi-date production. Range-partitioning `observations` by date is the next scale step (not needed at current size).
- **Creds** (`garuda/garuda`, port 5435) are local-dev only; override via `DATABASE_URL` before any shared/remote use. No automated backups yet — once history lives only in the DB, add `pg_dump` on a schedule.
- `segment` enrichment and product links are future additions.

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
| `observations` | listing × snapshot | (`lst_id`,`snapshot_id`) | lst_id, snapshot_id (+ price/mrp/in_stock) |

**Views** (no joins to write): `v_matched` (product × app × price) · `v_single` · `v_unsure`
· `v_held` (the Stage-4 buckets, each on its own) · `v_stage4_result` (status + price gap per
product) · `v_stage4_counts` (matched/single/held per subcat) · `v_stage_counts`
(clean→normalized→matched per subcat). `clean.lst_id` / `normalized.lst_id` tie a listing across all stages.

- **CLY id** = our product id, same product across apps/cities/time.
- **LST id** = our listing id (`platform|source_id|pincode`; date is a column, not part of the key).
- **Design-for-scale:** `pincode` + `snapshot_date` live in the `snapshots` dimension → new city / new date = new snapshot row + appended observations. No schema change.
  Source of truth stays the JSON in `garuda-intel/`; the DB is rebuilt from it on command.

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
| `check_no_overmerge.py` | regression guard — fails if an over-merge reappears |
| `schema.sql` | the 18-table schema (6 veda + 5 dims + clean + normalized + 3 core) |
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
- 40 subcategories · 801 brands · 154 segments · 3 platforms · 1 snapshot
- products **5,974** · listings **6,878** · observations **6,878**
- integrity: 0 orphan rows · 0 over-merges · matching accuracy 100% / 96.7% (cold-drinks gold set)
- segment set on **5,590 / 5,974** products (94%); the rest are fully out-of-stock/unmatched brands with no in-stock group to inherit a segment from.

## Refresh behaviour (add / edit / delete)
`load_postgres.py` **drops and rebuilds every table** on each run, then loads only what's on
disk now. So the DB is a **full mirror of the current `garuda-intel/` + veda**, not an incremental patch:
- **Add** a category / raw / flavour → appears after refresh.
- **Edit** anything → reflected after refresh.
- **Delete** a category's data → it **disappears from the DB on the next refresh** (nothing stale lingers).

Nothing is automatic — the DB changes **only when you run `bash garuda-db/refresh_db.sh`** (manual + visible by design).
Caveat: the id catalogs (`listing_catalog.json`, `master_catalog.json`) are append-only, so a deleted
category's old LST/CLY ids stay *reserved* in those files but never appear in the DB (ids are never reused).

## Honest notes
- `status` on a listing = matched / single / unsure / held (from the matcher).
- **Over-merge fix applied:** where empty `variant` had let different products share one CLY, they're now split by product name (precision-safe: splits rather than merges). Deeper cure = fuller flavour vocab (ongoing).
- `segment` enrichment and product links are future additions.

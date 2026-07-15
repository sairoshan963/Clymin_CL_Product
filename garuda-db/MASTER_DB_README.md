# Garuda Master Database

The single, queryable source of truth built from the pipeline output
(clean → normalize → match). Powers dashboards, client reports and AI insights.

## What's inside — 3 tables
| Table | One row per | Key | Holds |
|---|---|---|---|
| `products` | real product | `cly_id` (CLY…) | brand, size, pack, flavour, sugar, segment, category |
| `listings` | app listing | `lst_id` (LST-BL/IN/ZE-…) | platform, source_id, pincode, image, status, → cly_id |
| `observations` | listing × snapshot | (`lst_id`,`snapshot_date`) | price, mrp, in_stock, date |

- **CLY id** = our product id, same product across apps/cities/time.
- **LST id** = our listing id (`platform|source_id|pincode`; date is a column, not part of the key).
- **Design-for-scale:** `pincode` + `snapshot_date` are columns → new city / new date just append rows.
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
| `schema.sql` | the 3-table schema |

## Example queries
```sql
-- a product across all 3 apps
SELECT p.display_name, l.platform, o.price, o.mrp
FROM products p JOIN listings l ON l.cly_id=p.cly_id
JOIN observations o ON o.lst_id=l.lst_id
WHERE p.cly_id='CLY0000375';

-- where is Blinkit cheaper than Zepto? (this snapshot)
-- count of products per category
SELECT category, count(*) FROM products GROUP BY category ORDER BY 2 DESC;
```

## Current load (snapshot 2026-06-29, Bangalore 560001)
- products **6,904** · listings **6,762** · observations **6,762** · 36 subcategories, 5 categories
- integrity: 0 orphan listings · 0 over-merges · matching accuracy 100% precision / 96.7% recall (cold-drinks gold set)

## Honest notes
- `status` on a listing = matched / single / unsure / held (from the matcher).
- **Over-merge fix applied:** where empty `variant` had let different products share one CLY, they're now split by product name (precision-safe: splits rather than merges). Deeper cure = fuller flavour vocab (ongoing).
- `segment` enrichment and product links are future additions.

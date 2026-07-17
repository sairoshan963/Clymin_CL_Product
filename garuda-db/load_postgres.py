#!/usr/bin/env python3
"""
Garuda master DB — LOAD step.

- REBUILD tables (dims, veda, clean, normalized, products, listings): schema.sql drops &
  recreates them, then we COPY the fresh CSVs in.
- observations is APPEND-ONLY: schema.sql creates it IF NOT EXISTS and never drops it. We COPY
  the current snapshot into a staging table, then INSERT ... ON CONFLICT (lst_id, snapshot_date)
  DO NOTHING → history accumulates across snapshots instead of being wiped.

All in one transaction (atomic). Connection via env DATABASE_URL (default localhost:5435).
Run:  python3 load_postgres.py
"""
import os
import psycopg

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "data")
DSN = os.environ.get("DATABASE_URL", "postgresql://garuda:garuda@localhost:5435/garuda")

# rebuild tables — load order matters (dims before the core tables that reference them)
REBUILD = [
    ("veda_flavours",         "flavour"),
    ("veda_forms",            "form"),
    ("veda_add_ins",          "token,axis"),
    ("veda_flavour_synonyms", "synonym,flavour"),
    ("veda_sugar_tokens",     "token,sugar_class"),
    ("veda_brand_aliases",    "alias,canonical_brand"),
    ("veda_segment_families", "segment_type,family"),
    ("veda_category_config",  "category,benchmark_unit,unit_mult"),
    ("categories",   "category_id,category,subcategory"),
    ("brands",       "brand_id,brand"),
    ("segments",     "segment_id,segment_type"),
    ("platforms",    "platform_id,platform,code"),
    ("snapshots",    "snapshot_id,snapshot_date,pincode,city"),
    ("clean",        "lst_id,platform,source_id,category,subcategory,name,brand,pack_text,price,mrp,in_stock,image_url,manufacturer,net_weight_g,pincode,raw_ref"),
    ("normalized",   "lst_id,platform,source_id,subcategory,name,norm_name,brand,norm_brand,pack_text,qty_ml_or_g,qty_unit,pack_count,is_multipack,flavour,add_in,sugar,form,net_weight_g,manufacturer,price,mrp,in_stock,card_confidence"),
    ("products",     "cly_id,display_name,category_id,brand_id,segment_id,variant,flavour,sugar,add_in,form,measure,qty_ml_or_g,pack_count,confidence,review_status,flag_reason"),
    ("listings",     "lst_id,cly_id,platform_id,source_id,pincode,image_url,listing_name,status,seen_in_categories"),
]
OBS_COLS = "lst_id,snapshot_date,pincode,price,mrp,in_stock"


def copy_csv(cur, target, cols, path):
    sql = f"COPY {target} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')"
    with open(path, "r") as f, cur.copy(sql) as copy:
        while chunk := f.read(65536):
            copy.write(chunk)


def main():
    schema = open(os.path.join(HERE, "schema.sql")).read()
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(schema)                       # drops+recreates rebuild tables; obs IF NOT EXISTS

            for table, cols in REBUILD:
                copy_csv(cur, table, cols, os.path.join(DATA, f"{table}.csv"))
                cur.execute(f"SELECT count(*) FROM {table}")
                print(f"loaded {table:14} : {cur.fetchone()[0]} rows")

            # observations: append-only via staging + ON CONFLICT DO NOTHING
            cur.execute(f"CREATE TEMP TABLE obs_stage ({OBS_COLS.replace(',', ' text,')} text) ON COMMIT DROP")
            copy_csv(cur, "obs_stage", OBS_COLS, os.path.join(DATA, "observations.csv"))
            cur.execute(f"""
                INSERT INTO observations ({OBS_COLS})
                SELECT lst_id, snapshot_date::date, pincode, NULLIF(price,'')::numeric,
                       NULLIF(mrp,'')::numeric, NULLIF(in_stock,'')::boolean
                FROM obs_stage
                ON CONFLICT (lst_id, snapshot_date) DO NOTHING
            """)
            appended = cur.rowcount
            cur.execute("SELECT count(*), count(DISTINCT snapshot_date) FROM observations")
            total, ndates = cur.fetchone()
            print(f"observations   : +{appended} appended → {total} total across {ndates} snapshot date(s)")

            views = os.path.join(HERE, "views.sql")
            if os.path.exists(views):
                cur.execute(open(views).read())
                print("applied views.sql")
        conn.commit()
    print(f"\ndone → {DSN}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Garuda master DB — LOAD step.

Creates the schema and bulk-loads the 3 CSVs (built by build_master_db.py)
into Postgres via COPY. Idempotent: re-running rebuilds the tables from scratch.

Connection (override with env DATABASE_URL):
  postgresql://garuda:garuda@localhost:5435/garuda

Run:  python3 load_postgres.py
"""
import os
import psycopg

HERE = os.path.dirname(__file__)
DATA = os.path.join(HERE, "data")
DSN = os.environ.get("DATABASE_URL", "postgresql://garuda:garuda@localhost:5435/garuda")

# load order matters: dimensions before the core tables that reference them
TABLES = [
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
    ("products",     "cly_id,display_name,category_id,brand_id,segment_id,variant,flavour,sugar,add_in,form,qty_ml_or_g,pack_count,confidence,review_status,flag_reason"),
    ("listings",     "lst_id,cly_id,platform_id,source_id,pincode,image_url,status"),
    ("observations", "lst_id,snapshot_id,price,mrp,in_stock"),
]


def main():
    schema = open(os.path.join(HERE, "schema.sql")).read()
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            cur.execute(schema)
            for table, cols in TABLES:
                path = os.path.join(DATA, f"{table}.csv")
                sql = f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')"
                with open(path, "r") as f, cur.copy(sql) as copy:
                    while chunk := f.read(65536):
                        copy.write(chunk)
                cur.execute(f"SELECT count(*) FROM {table}")
                print(f"loaded {table:14} : {cur.fetchone()[0]} rows")
            views = os.path.join(HERE, "views.sql")
            if os.path.exists(views):
                cur.execute(open(views).read())
                print("applied views.sql")
        conn.commit()
    print(f"\ndone → {DSN}")


if __name__ == "__main__":
    main()

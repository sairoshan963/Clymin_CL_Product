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

TABLES = [
    ("products",     "cly_id,display_name,brand,variant,flavour,sugar,add_in,form,qty_ml_or_g,pack_count,category,subcategory"),
    ("listings",     "lst_id,cly_id,platform,source_id,pincode,image_url,status"),
    ("observations", "lst_id,snapshot_date,price,mrp,in_stock"),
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
        conn.commit()
    print(f"\ndone → {DSN}")


if __name__ == "__main__":
    main()

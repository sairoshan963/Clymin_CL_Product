-- Garuda master database — schema (3 tables)
-- products     : one row per REAL product (the golden catalog) — keyed by CLY id
-- listings     : one row per app listing (stable across snapshots) — keyed by LST id
-- observations : one row per listing PER snapshot (the price/stock history)
--
-- Design-for-scale: pincode + snapshot_date are first-class columns, so more
-- cities / more dates just append rows — no schema change.

BEGIN;

DROP TABLE IF EXISTS observations CASCADE;
DROP TABLE IF EXISTS listings CASCADE;
DROP TABLE IF EXISTS products CASCADE;

-- 1) WHAT the product is (rarely changes)
CREATE TABLE products (
    cly_id        TEXT PRIMARY KEY,     -- our product id (across apps/cities/time)
    display_name  TEXT,
    brand         TEXT,
    variant       TEXT,                 -- e.g. "cola+zerosugar"
    flavour       TEXT,
    sugar         TEXT,
    add_in        TEXT,
    form          TEXT,
    qty_ml_or_g   INTEGER,
    pack_count    INTEGER,
    category      TEXT,
    subcategory   TEXT
);

-- 2) WHERE it's sold + link (rarely changes)
CREATE TABLE listings (
    lst_id     TEXT PRIMARY KEY,        -- our listing id: LST-BL/IN/ZE-000001
    cly_id     TEXT REFERENCES products(cly_id),
    platform   TEXT NOT NULL,
    source_id  TEXT NOT NULL,           -- the app's own id (for rebuilding the link)
    pincode    TEXT,
    image_url  TEXT,
    status     TEXT,                    -- matched / single / unsure / held
    UNIQUE (platform, source_id, pincode)
);

-- 3) WHAT it cost, WHEN (grows every snapshot — the history)
CREATE TABLE observations (
    id            BIGSERIAL PRIMARY KEY,
    lst_id        TEXT REFERENCES listings(lst_id),
    snapshot_date DATE NOT NULL,
    price         NUMERIC,
    mrp           NUMERIC,
    in_stock      BOOLEAN,
    UNIQUE (lst_id, snapshot_date)
);

-- indexes for the common queries
CREATE INDEX idx_listings_cly       ON listings (cly_id);
CREATE INDEX idx_listings_platform  ON listings (platform);
CREATE INDEX idx_listings_pincode   ON listings (pincode);
CREATE INDEX idx_listings_status    ON listings (status);
CREATE INDEX idx_products_cat       ON products (category, subcategory);
CREATE INDEX idx_obs_date           ON observations (snapshot_date);
CREATE INDEX idx_obs_lst            ON observations (lst_id);

COMMIT;

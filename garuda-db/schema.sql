-- Garuda master database — dimensional (star) schema.
--
--   products ── brand_id ───► brands        listings ── platform_id ─► platforms
--            ── category_id ─► categories
--            ── segment_id ──► segments
--
-- TWO LIFECYCLES (important):
--   • REBUILD tables (dims, veda, clean, normalized, products, listings) reflect the CURRENT
--     scrape → dropped & recreated on every load.
--   • HISTORY table (observations) is APPEND-ONLY → created IF NOT EXISTS, NEVER dropped, so
--     price/stock history accumulates across snapshots. It carries snapshot_date directly and
--     references lst_id SOFTLY (no FK) so rebuilding listings can't cascade-delete history.

-- ============ Part 1: rebuild tables (current state) ============
BEGIN;

DROP TABLE IF EXISTS veda_flavours CASCADE;
DROP TABLE IF EXISTS veda_forms CASCADE;
DROP TABLE IF EXISTS veda_add_ins CASCADE;
DROP TABLE IF EXISTS veda_flavour_synonyms CASCADE;
DROP TABLE IF EXISTS veda_sugar_tokens CASCADE;
DROP TABLE IF EXISTS veda_brand_aliases CASCADE;
DROP TABLE IF EXISTS veda_segment_families CASCADE;
DROP TABLE IF EXISTS veda_category_config CASCADE;
DROP TABLE IF EXISTS listings CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS clean CASCADE;
DROP TABLE IF EXISTS normalized CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS brands CASCADE;
DROP TABLE IF EXISTS segments CASCADE;
DROP TABLE IF EXISTS platforms CASCADE;
DROP TABLE IF EXISTS snapshots CASCADE;
-- NOTE: observations is intentionally NOT dropped (append-only history).

-- ---------- dimensions ----------
CREATE TABLE categories (
    category_id  INTEGER PRIMARY KEY,
    category     TEXT NOT NULL,
    subcategory  TEXT NOT NULL,
    UNIQUE (category, subcategory)
);
CREATE TABLE brands (
    brand_id  INTEGER PRIMARY KEY,
    brand     TEXT NOT NULL UNIQUE
);
CREATE TABLE segments (
    segment_id    INTEGER PRIMARY KEY,
    segment_type  TEXT NOT NULL UNIQUE
);
CREATE TABLE platforms (
    platform_id  INTEGER PRIMARY KEY,
    platform     TEXT NOT NULL UNIQUE,
    code         TEXT NOT NULL
);
CREATE TABLE snapshots (
    snapshot_id    INTEGER PRIMARY KEY,
    snapshot_date  DATE NOT NULL,
    pincode        TEXT NOT NULL,
    city           TEXT,
    UNIQUE (snapshot_date, pincode)
);

-- ---------- veda reference (mirrored from garuda-veda/*.json) ----------
CREATE TABLE veda_flavours          (flavour TEXT PRIMARY KEY);
CREATE TABLE veda_forms             (form TEXT PRIMARY KEY);
CREATE TABLE veda_add_ins           (token TEXT PRIMARY KEY, axis TEXT);
CREATE TABLE veda_flavour_synonyms  (synonym TEXT PRIMARY KEY, flavour TEXT);
CREATE TABLE veda_sugar_tokens      (token TEXT PRIMARY KEY, sugar_class TEXT);
CREATE TABLE veda_brand_aliases     (alias TEXT PRIMARY KEY, canonical_brand TEXT);
CREATE TABLE veda_segment_families  (segment_type TEXT PRIMARY KEY, family TEXT);
CREATE TABLE veda_category_config   (category TEXT PRIMARY KEY, benchmark_unit TEXT, unit_mult NUMERIC);

-- ---------- pipeline stages ----------
CREATE TABLE clean (
    id           BIGSERIAL PRIMARY KEY,
    lst_id       TEXT,
    platform     TEXT, source_id TEXT,
    category     TEXT, subcategory TEXT,
    name         TEXT, brand TEXT, pack_text TEXT,
    price        NUMERIC, mrp NUMERIC, in_stock BOOLEAN,
    image_url    TEXT, manufacturer TEXT, net_weight_g NUMERIC, pincode TEXT,
    raw_ref      TEXT
);
CREATE TABLE normalized (
    id            BIGSERIAL PRIMARY KEY,
    lst_id        TEXT,
    platform      TEXT, source_id TEXT, subcategory TEXT,
    name          TEXT, norm_name TEXT, brand TEXT, norm_brand TEXT, pack_text TEXT,
    qty_ml_or_g   INTEGER, qty_unit TEXT, pack_count INTEGER, is_multipack BOOLEAN,
    flavour       TEXT, add_in TEXT, sugar TEXT, form TEXT,
    net_weight_g  NUMERIC, manufacturer TEXT,
    price         NUMERIC, mrp NUMERIC, in_stock BOOLEAN,
    card_confidence TEXT
);
CREATE INDEX idx_clean_lst ON clean (lst_id);
CREATE INDEX idx_clean_sub ON clean (subcategory);
CREATE INDEX idx_norm_lst  ON normalized (lst_id);
CREATE INDEX idx_norm_sub  ON normalized (subcategory);

-- ---------- core ----------
CREATE TABLE products (
    cly_id        TEXT PRIMARY KEY,
    display_name  TEXT,
    category_id   INTEGER REFERENCES categories(category_id),
    brand_id      INTEGER REFERENCES brands(brand_id),
    segment_id    INTEGER REFERENCES segments(segment_id),   -- nullable (rivals arena)
    variant       TEXT,
    flavour       TEXT,
    sugar         TEXT,
    add_in        TEXT,
    form          TEXT,
    measure       TEXT,
    qty_ml_or_g   INTEGER,
    pack_count    INTEGER,
    confidence    NUMERIC CHECK (confidence IS NULL OR confidence BETWEEN 0 AND 1),
    review_status TEXT,
    flag_reason   TEXT
);
CREATE TABLE listings (
    lst_id       TEXT PRIMARY KEY,
    cly_id       TEXT NOT NULL REFERENCES products(cly_id),
    platform_id  INTEGER NOT NULL REFERENCES platforms(platform_id),
    source_id    TEXT NOT NULL,
    pincode      TEXT,
    image_url    TEXT,
    listing_name TEXT,
    status       TEXT CHECK (status IN ('matched','single','unsure','held')),
    seen_in_categories TEXT,   -- '|'-joined subcategory folders this listing was cross-shelved under (signal kept, not dropped)
    UNIQUE (platform_id, source_id, pincode)
);

CREATE INDEX idx_products_brand    ON products (brand_id);
CREATE INDEX idx_products_cat      ON products (category_id);
CREATE INDEX idx_products_segment  ON products (segment_id);
CREATE INDEX idx_listings_cly      ON listings (cly_id);
CREATE INDEX idx_listings_pincode  ON listings (pincode);      -- multi-city scale axis
CREATE INDEX idx_listings_status   ON listings (status);

COMMIT;

-- ============ Part 2: append-only history (NEVER dropped) ============
-- Grain = one listing × one snapshot_date. Soft lst_id ref (no FK) so listings can be
-- rebuilt without cascading. snapshot_date denormalized here → cheap time filters + future
-- range-partitioning by date. created_at records when the row landed (audit / rollback).
CREATE TABLE IF NOT EXISTS observations (
    id            BIGSERIAL PRIMARY KEY,
    lst_id        TEXT NOT NULL,
    snapshot_date DATE NOT NULL,
    pincode       TEXT,
    price         NUMERIC CHECK (price IS NULL OR price >= 0),
    mrp           NUMERIC CHECK (mrp IS NULL OR mrp >= 0),
    in_stock      BOOLEAN,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (lst_id, snapshot_date)
);
CREATE INDEX IF NOT EXISTS idx_obs_date ON observations (snapshot_date);
CREATE INDEX IF NOT EXISTS idx_obs_lst  ON observations (lst_id);

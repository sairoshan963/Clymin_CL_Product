-- Garuda master database — dimensional (star) schema.
-- 5 dimension tables (the descriptors, each value stored once) + 3 core tables.
--
--   products ── brand_id ───► brands
--            ── category_id ─► categories        listings ── platform_id ─► platforms
--            ── segment_id ──► segments           observations ── snapshot_id ─► snapshots
--
-- Design-for-scale: pincode + snapshot_date live in the snapshots dimension →
-- new city / new date = new snapshot row + appended observations. No schema change.

BEGIN;

DROP TABLE IF EXISTS veda_flavours CASCADE;
DROP TABLE IF EXISTS veda_forms CASCADE;
DROP TABLE IF EXISTS veda_add_ins CASCADE;
DROP TABLE IF EXISTS veda_flavour_synonyms CASCADE;
DROP TABLE IF EXISTS veda_sugar_tokens CASCADE;
DROP TABLE IF EXISTS veda_brand_aliases CASCADE;
DROP TABLE IF EXISTS veda_segment_families CASCADE;
DROP TABLE IF EXISTS veda_category_config CASCADE;
DROP TABLE IF EXISTS observations CASCADE;
DROP TABLE IF EXISTS listings CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS clean CASCADE;
DROP TABLE IF EXISTS normalized CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS brands CASCADE;
DROP TABLE IF EXISTS segments CASCADE;
DROP TABLE IF EXISTS platforms CASCADE;
DROP TABLE IF EXISTS snapshots CASCADE;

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
    segment_type  TEXT NOT NULL UNIQUE      -- cola, energy-drink, potato-chips, black-tea ...
);

CREATE TABLE platforms (
    platform_id  INTEGER PRIMARY KEY,
    platform     TEXT NOT NULL UNIQUE,
    code         TEXT NOT NULL              -- BL / IN / ZE
);

CREATE TABLE snapshots (
    snapshot_id    INTEGER PRIMARY KEY,
    snapshot_date  DATE NOT NULL,
    pincode        TEXT NOT NULL,
    city           TEXT,
    UNIQUE (snapshot_date, pincode)
);

-- ---------- veda reference (the engine's dictionary, mirrored from garuda-veda/*.json) ----------
-- Files stay the source of truth; these are a rebuilt-on-load copy so the DB is self-describing.
CREATE TABLE veda_flavours          (flavour TEXT PRIMARY KEY);
CREATE TABLE veda_forms             (form TEXT PRIMARY KEY);                    -- bottle / can / tetra / pouch …
CREATE TABLE veda_add_ins           (token TEXT PRIMARY KEY, axis TEXT);        -- add_in / enrichment / grade_line
CREATE TABLE veda_flavour_synonyms  (synonym TEXT PRIMARY KEY, flavour TEXT);
CREATE TABLE veda_sugar_tokens      (token TEXT PRIMARY KEY, sugar_class TEXT);   -- zero / diet / light
CREATE TABLE veda_brand_aliases     (alias TEXT PRIMARY KEY, canonical_brand TEXT);
CREATE TABLE veda_segment_families  (segment_type TEXT PRIMARY KEY, family TEXT);
CREATE TABLE veda_category_config   (category TEXT PRIMARY KEY, benchmark_unit TEXT, unit_mult NUMERIC);

-- ---------- pipeline stages (so the DB mirrors the per-subcategory CSVs) ----------
-- Stage 1: raw scraped fields, exactly as cleaned (one row per app listing per shelf).
CREATE TABLE clean (
    id           BIGSERIAL PRIMARY KEY,
    lst_id       TEXT,                       -- our listing id once minted (null if never matched)
    platform     TEXT, source_id TEXT,
    category     TEXT, subcategory TEXT,
    name         TEXT, brand TEXT, pack_text TEXT,
    price        NUMERIC, mrp NUMERIC, in_stock BOOLEAN,
    image_url    TEXT, manufacturer TEXT, net_weight_g NUMERIC, pincode TEXT,
    raw_ref      TEXT                        -- pointer back to the raw scrape (traceability)
);

-- Stage 2: the normalized "ID card" (one row per listing) — complete on its own.
-- Only genuine waste is dropped (prov_brand, prov_size, card_flags, single_product_brand, dedupe_key).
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
    qty_ml_or_g   INTEGER,
    pack_count    INTEGER,
    confidence    NUMERIC,                    -- match confidence from the mapper
    review_status TEXT,                       -- agent / auto / …
    flag_reason   TEXT                        -- why held / flagged (null if clean)
);

CREATE TABLE listings (
    lst_id       TEXT PRIMARY KEY,
    cly_id       TEXT REFERENCES products(cly_id),
    platform_id  INTEGER REFERENCES platforms(platform_id),
    source_id    TEXT NOT NULL,
    pincode      TEXT,
    image_url    TEXT,
    status       TEXT,                       -- matched / single / unsure / held
    UNIQUE (platform_id, source_id, pincode)
);

CREATE TABLE observations (
    id            BIGSERIAL PRIMARY KEY,
    lst_id        TEXT REFERENCES listings(lst_id),
    snapshot_id   INTEGER REFERENCES snapshots(snapshot_id),
    price         NUMERIC,
    mrp           NUMERIC,
    in_stock      BOOLEAN,
    UNIQUE (lst_id, snapshot_id)
);

-- indexes for the common queries
CREATE INDEX idx_products_brand    ON products (brand_id);
CREATE INDEX idx_products_cat      ON products (category_id);
CREATE INDEX idx_products_segment  ON products (segment_id);
CREATE INDEX idx_listings_cly      ON listings (cly_id);
CREATE INDEX idx_listings_platform ON listings (platform_id);
CREATE INDEX idx_listings_status   ON listings (status);
CREATE INDEX idx_obs_snapshot      ON observations (snapshot_id);
CREATE INDEX idx_obs_lst           ON observations (lst_id);

COMMIT;

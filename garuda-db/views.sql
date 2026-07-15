-- Convenience views so the DB reads like the per-subcategory CSVs — no joins to write.

-- Stage 3/4 — the matched master, one row per product per app (dims resolved to names).
CREATE OR REPLACE VIEW v_matched AS
SELECT p.cly_id, p.display_name, b.brand, s.segment_type,
       c.category, c.subcategory, pl.platform, l.status,
       o.price, o.mrp, o.in_stock
FROM products p
JOIN categories c    ON c.category_id = p.category_id
JOIN brands b        ON b.brand_id = p.brand_id
LEFT JOIN segments s ON s.segment_id = p.segment_id
JOIN listings l      ON l.cly_id = p.cly_id
JOIN platforms pl    ON pl.platform_id = l.platform_id
JOIN observations o  ON o.lst_id = l.lst_id;

-- Stage 4 buckets — each as its own view (product × app × price), filtered by status.
CREATE OR REPLACE VIEW v_single AS SELECT * FROM v_matched WHERE status = 'single';
CREATE OR REPLACE VIEW v_unsure AS SELECT * FROM v_matched WHERE status = 'unsure';
CREATE OR REPLACE VIEW v_held   AS SELECT * FROM v_matched WHERE status = 'held';

-- Stage 4 — one row per product: status + how many apps + price spread.
CREATE OR REPLACE VIEW v_stage4_result AS
SELECT p.cly_id, p.display_name, c.category, c.subcategory,
       max(l.status)               AS status,
       count(DISTINCT l.platform_id) AS n_apps,
       min(o.price)                AS min_price,
       max(o.price)                AS max_price,
       round(100.0 * (max(o.price) - min(o.price)) / NULLIF(min(o.price),0), 1) AS price_gap_pct
FROM products p
JOIN categories c    ON c.category_id = p.category_id
JOIN listings l      ON l.cly_id = p.cly_id
JOIN observations o  ON o.lst_id = l.lst_id
GROUP BY p.cly_id, p.display_name, c.category, c.subcategory;

-- Stage 4 rollup — the STAGE4_RESULT counts per subcategory (matched/single/unsure/held).
CREATE OR REPLACE VIEW v_stage4_counts AS
SELECT c.category, c.subcategory, l.status, count(DISTINCT p.cly_id) AS products
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN listings l   ON l.cly_id = p.cly_id
GROUP BY c.category, c.subcategory, l.status
ORDER BY c.category, c.subcategory, l.status;

-- Stage counts per subcategory — clean → normalized → matched, like STAGE_COUNTS.csv.
CREATE OR REPLACE VIEW v_stage_counts AS
SELECT sub AS subcategory,
       (SELECT count(*) FROM clean cl WHERE cl.subcategory = t.sub)      AS stage1_clean,
       (SELECT count(*) FROM normalized n WHERE n.subcategory = t.sub)   AS stage2_normalized,
       (SELECT count(DISTINCT p.cly_id) FROM products p
          JOIN categories c ON c.category_id=p.category_id WHERE c.subcategory = t.sub) AS stage3_products
FROM (SELECT DISTINCT subcategory AS sub FROM clean) t
ORDER BY sub;

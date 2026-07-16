-- Convenience views so the DB reads like the per-subcategory CSVs — no joins to write.
-- observations is append-only history; these "current" views pin to the LATEST snapshot_date.

-- Stage 3/4 — the matched master, one row per product per app at the latest snapshot.
CREATE OR REPLACE VIEW v_matched AS
SELECT p.cly_id, p.display_name, b.brand, s.segment_type,
       c.category, c.subcategory, pl.platform, l.status,
       o.price, o.mrp, o.in_stock, o.snapshot_date
FROM products p
JOIN categories c    ON c.category_id = p.category_id
JOIN brands b        ON b.brand_id = p.brand_id
LEFT JOIN segments s ON s.segment_id = p.segment_id
JOIN listings l      ON l.cly_id = p.cly_id
JOIN platforms pl    ON pl.platform_id = l.platform_id
JOIN observations o  ON o.lst_id = l.lst_id
WHERE o.snapshot_date = (SELECT max(snapshot_date) FROM observations);

-- Stage 4 buckets — each as its own view (product × app × price), filtered by status.
CREATE OR REPLACE VIEW v_single AS SELECT * FROM v_matched WHERE status = 'single';
CREATE OR REPLACE VIEW v_unsure AS SELECT * FROM v_matched WHERE status = 'unsure';
CREATE OR REPLACE VIEW v_held   AS SELECT * FROM v_matched WHERE status = 'held';

-- Stage 4 — one row per product: status + how many apps + price spread (latest snapshot).
-- status is uniform per product; take it explicitly rather than a meaningless alphabetical max().
CREATE OR REPLACE VIEW v_stage4_result AS
SELECT p.cly_id, p.display_name, c.category, c.subcategory,
       min(l.status)                 AS status,
       count(DISTINCT l.platform_id) AS n_apps,
       min(o.price)                  AS min_price,
       max(o.price)                  AS max_price,
       round(100.0 * (max(o.price) - min(o.price)) / NULLIF(min(o.price),0), 1) AS price_gap_pct
FROM products p
JOIN categories c    ON c.category_id = p.category_id
JOIN listings l      ON l.cly_id = p.cly_id
JOIN observations o  ON o.lst_id = l.lst_id
                    AND o.snapshot_date = (SELECT max(snapshot_date) FROM observations)
GROUP BY p.cly_id, p.display_name, c.category, c.subcategory;

-- Stage 4 rollup — matched/single/unsure/held counts per subcategory.
CREATE OR REPLACE VIEW v_stage4_counts AS
SELECT c.category, c.subcategory, l.status, count(DISTINCT p.cly_id) AS products
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN listings l   ON l.cly_id = p.cly_id
GROUP BY c.category, c.subcategory, l.status
ORDER BY c.category, c.subcategory, l.status;

-- Stage counts per subcategory — clean → normalized → matched, like STAGE_COUNTS.csv.
CREATE OR REPLACE VIEW v_stage_counts AS
SELECT t.sub AS subcategory,
       (SELECT count(*) FROM clean cl WHERE cl.subcategory = t.sub)      AS stage1_clean,
       (SELECT count(*) FROM normalized n WHERE n.subcategory = t.sub)   AS stage2_normalized,
       (SELECT count(DISTINCT p.cly_id) FROM products p
          JOIN categories c ON c.category_id=p.category_id WHERE c.subcategory = t.sub) AS stage3_products
FROM (SELECT DISTINCT subcategory AS sub FROM clean) t
ORDER BY t.sub;

-- Coverage dashboard — per-app listings by match status + raw-vs-real (queryable rollup).
CREATE OR REPLACE VIEW v_app_coverage AS
WITH base AS (
  SELECT coalesce(pl.platform, 'ALL APPS') AS platform,
         (pl.platform IS NULL)             AS is_total,
         count(*)                                   AS real_listings,
         count(*) FILTER (WHERE l.status='matched') AS matched,
         count(*) FILTER (WHERE l.status='single')  AS single,
         count(*) FILTER (WHERE l.status='held')    AS held,
         count(*) FILTER (WHERE l.status='unsure')  AS unsure
  FROM listings l JOIN platforms pl ON pl.platform_id=l.platform_id
  GROUP BY ROLLUP (pl.platform)
)
SELECT b.platform, b.real_listings, b.matched, b.single, b.held, b.unsure,
       CASE WHEN b.is_total THEN (SELECT count(*) FROM clean)
            ELSE (SELECT count(*) FROM clean c WHERE c.platform=b.platform) END AS raw_scraped
FROM base b
ORDER BY b.is_total, b.real_listings DESC;

-- Product buckets — distinct products by status (the headline tiles).
CREATE OR REPLACE VIEW v_product_buckets AS
SELECT status, count(DISTINCT cly_id) AS products
FROM listings GROUP BY status ORDER BY products DESC;

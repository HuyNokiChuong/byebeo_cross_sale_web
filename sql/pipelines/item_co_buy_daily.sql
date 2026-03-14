CREATE OR REPLACE TABLE `analytics.item_co_buy`
PARTITION BY as_of_date
CLUSTER BY source_sku_id, target_sku_id AS
WITH line_pairs AS (
  SELECT
    DATE(o.order_time) AS as_of_date,
    a.sku_id AS source_sku_id,
    b.sku_id AS target_sku_id,
    COUNT(*) AS pair_count
  FROM `analytics.order_line` a
  JOIN `analytics.order_line` b
    ON a.order_id = b.order_id
   AND a.sku_id != b.sku_id
  JOIN `analytics.orders` o
    ON a.order_id = o.order_id
  WHERE DATE(o.order_time) >= DATE_SUB(CURRENT_DATE(), INTERVAL 180 DAY)
  GROUP BY 1, 2, 3
),
source_totals AS (
  SELECT source_sku_id, SUM(pair_count) AS source_total
  FROM line_pairs
  GROUP BY 1
),
target_totals AS (
  SELECT target_sku_id, SUM(pair_count) AS target_total
  FROM line_pairs
  GROUP BY 1
),
grand_total AS (
  SELECT SUM(pair_count) AS total_pairs FROM line_pairs
)
SELECT
  p.as_of_date,
  p.source_sku_id,
  p.target_sku_id,
  p.pair_count,
  SAFE_DIVIDE(p.pair_count, s.source_total) AS support,
  SAFE_DIVIDE(p.pair_count, s.source_total) AS confidence,
  SAFE_DIVIDE(
    SAFE_DIVIDE(p.pair_count, s.source_total),
    SAFE_DIVIDE(t.target_total, g.total_pairs)
  ) AS lift,
  CURRENT_TIMESTAMP() AS updated_at
FROM line_pairs p
JOIN source_totals s ON p.source_sku_id = s.source_sku_id
JOIN target_totals t ON p.target_sku_id = t.target_sku_id
CROSS JOIN grand_total g;

CREATE OR REPLACE TABLE `analytics.user_features_daily`
PARTITION BY feature_date
CLUSTER BY identity_key, segment AS
WITH recent_orders AS (
  SELECT
    DATE(o.order_time) AS feature_date,
    COALESCE(CONCAT('user:', o.user_id, '|device:', o.device_id), CONCAT('guest:', o.device_id)) AS identity_key,
    o.user_id,
    o.device_id,
    COUNT(DISTINCT o.order_id) AS total_orders_90d,
    SUM(ol.qty * ol.price) AS total_spend_90d,
    MAX(o.order_time) AS last_purchase_at
  FROM `analytics.orders` o
  JOIN `analytics.order_line` ol ON o.order_id = ol.order_id
  WHERE DATE(o.order_time) >= DATE_SUB(CURRENT_DATE(), INTERVAL 90 DAY)
  GROUP BY 1, 2, 3, 4
),
segments AS (
  SELECT
    feature_date,
    identity_key,
    user_id,
    device_id,
    CASE
      WHEN total_orders_90d >= 8 THEN 'high_value'
      WHEN total_orders_90d >= 3 THEN 'active'
      ELSE 'general'
    END AS segment,
    total_orders_90d,
    total_spend_90d,
    last_purchase_at
  FROM recent_orders
)
SELECT
  feature_date,
  identity_key,
  user_id,
  device_id,
  segment,
  [] AS embedding,
  NULL AS skin_type,
  [] AS concerns,
  NULL AS style_profile,
  total_orders_90d,
  total_spend_90d,
  last_purchase_at,
  CURRENT_TIMESTAMP() AS updated_at
FROM segments;

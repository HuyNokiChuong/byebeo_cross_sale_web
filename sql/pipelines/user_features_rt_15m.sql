CREATE OR REPLACE TABLE `analytics.user_features_rt_15m`
PARTITION BY DATE(window_start)
CLUSTER BY identity_key, sku_id AS
SELECT
  TIMESTAMP_TRUNC(event_time, MINUTE, 15) AS window_start,
  TIMESTAMP_ADD(TIMESTAMP_TRUNC(event_time, MINUTE, 15), INTERVAL 15 MINUTE) AS window_end,
  identity_key,
  sku_id,
  SUM(IF(event_type = 'impression', qty, 0)) AS view_count_15m,
  SUM(IF(event_type = 'add_to_cart', qty, 0)) AS add_to_cart_count_15m,
  LEAST(
    1.0,
    0.01 * SUM(IF(event_type = 'impression', qty, 0))
    + 0.05 * SUM(IF(event_type = 'click', qty, 0))
    + 0.18 * SUM(IF(event_type = 'add_to_cart', qty, 0))
    + 0.25 * SUM(IF(event_type = 'purchase', qty, 0))
  ) AS purchase_intent_score,
  CURRENT_TIMESTAMP() AS updated_at
FROM `analytics.events_dedup`
WHERE event_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 45 MINUTE)
GROUP BY 1, 2, 3, 4;

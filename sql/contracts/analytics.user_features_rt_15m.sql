CREATE TABLE IF NOT EXISTS `analytics.user_features_rt_15m` (
  window_start TIMESTAMP NOT NULL,
  window_end TIMESTAMP NOT NULL,
  identity_key STRING NOT NULL,
  sku_id STRING,
  view_count_15m INT64,
  add_to_cart_count_15m INT64,
  purchase_intent_score FLOAT64,
  updated_at TIMESTAMP NOT NULL
)
PARTITION BY DATE(window_start)
CLUSTER BY identity_key, sku_id;

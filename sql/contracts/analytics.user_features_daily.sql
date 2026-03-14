CREATE TABLE IF NOT EXISTS `analytics.user_features_daily` (
  feature_date DATE NOT NULL,
  identity_key STRING NOT NULL,
  user_id STRING,
  device_id STRING,
  segment STRING,
  embedding ARRAY<FLOAT64>,
  skin_type STRING,
  concerns ARRAY<STRING>,
  style_profile STRING,
  total_orders_90d INT64,
  total_spend_90d NUMERIC,
  last_purchase_at TIMESTAMP,
  updated_at TIMESTAMP NOT NULL
)
PARTITION BY feature_date
CLUSTER BY identity_key, segment;

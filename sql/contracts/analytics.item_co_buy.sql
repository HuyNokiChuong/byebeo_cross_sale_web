CREATE TABLE IF NOT EXISTS `analytics.item_co_buy` (
  as_of_date DATE NOT NULL,
  source_sku_id STRING NOT NULL,
  target_sku_id STRING NOT NULL,
  pair_count INT64 NOT NULL,
  support FLOAT64,
  confidence FLOAT64,
  lift FLOAT64,
  updated_at TIMESTAMP NOT NULL
)
PARTITION BY as_of_date
CLUSTER BY source_sku_id, target_sku_id;

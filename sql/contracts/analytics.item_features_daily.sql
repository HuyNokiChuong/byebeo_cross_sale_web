CREATE TABLE IF NOT EXISTS `analytics.item_features_daily` (
  feature_date DATE NOT NULL,
  sku_id STRING NOT NULL,
  category_id STRING,
  brand STRING,
  price NUMERIC,
  currency STRING,
  embedding ARRAY<FLOAT64>,
  popularity_score FLOAT64,
  co_view_score FLOAT64,
  co_buy_score FLOAT64,
  margin_score FLOAT64,
  in_stock BOOL,
  updated_at TIMESTAMP NOT NULL
)
PARTITION BY feature_date
CLUSTER BY sku_id, category_id;

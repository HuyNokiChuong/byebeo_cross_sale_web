CREATE TABLE IF NOT EXISTS `analytics.events_dedup` (
  event_id STRING NOT NULL,
  event_time TIMESTAMP NOT NULL,
  ingest_time TIMESTAMP NOT NULL,
  event_type STRING NOT NULL,
  user_id STRING,
  device_id STRING NOT NULL,
  identity_key STRING NOT NULL,
  channel STRING NOT NULL,
  placement STRING NOT NULL,
  request_id STRING,
  tracking_token STRING,
  sku_id STRING NOT NULL,
  order_id STRING,
  qty INT64 NOT NULL,
  price NUMERIC NOT NULL,
  metadata JSON
)
PARTITION BY DATE(event_time)
CLUSTER BY identity_key, event_type, sku_id;

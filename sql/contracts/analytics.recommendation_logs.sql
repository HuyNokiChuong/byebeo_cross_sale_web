CREATE TABLE IF NOT EXISTS `analytics.recommendation_logs` (
  log_time TIMESTAMP NOT NULL,
  request_id STRING NOT NULL,
  tracking_token STRING NOT NULL,
  identity_key STRING NOT NULL,
  channel STRING NOT NULL,
  placement STRING NOT NULL,
  strategy STRING NOT NULL,
  experiment_bucket STRING,
  model_version STRING,
  ranker_version STRING,
  candidate_skus ARRAY<STRING>,
  returned_skus ARRAY<STRING>,
  latency_ms INT64,
  metadata JSON
)
PARTITION BY DATE(log_time)
CLUSTER BY identity_key, placement, strategy;

CREATE TABLE IF NOT EXISTS `analytics.model_registry` (
  registered_at TIMESTAMP NOT NULL,
  model_version STRING NOT NULL,
  ranker_version STRING NOT NULL,
  artifact_uri STRING NOT NULL,
  framework STRING,
  owner STRING,
  status STRING,
  metadata JSON
)
PARTITION BY DATE(registered_at)
CLUSTER BY model_version;

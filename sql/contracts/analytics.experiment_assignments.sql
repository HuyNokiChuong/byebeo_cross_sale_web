CREATE TABLE IF NOT EXISTS `analytics.experiment_assignments` (
  assigned_at TIMESTAMP NOT NULL,
  experiment_name STRING NOT NULL,
  identity_key STRING NOT NULL,
  bucket STRING NOT NULL,
  allocation_pct FLOAT64,
  metadata JSON
)
PARTITION BY DATE(assigned_at)
CLUSTER BY experiment_name, identity_key;

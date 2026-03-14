CREATE OR REPLACE TABLE `analytics.recommendation_kpi_daily` AS
WITH rec AS (
  SELECT DATE(log_time) AS d, experiment_bucket, tracking_token
  FROM `analytics.recommendation_logs`
),
evt AS (
  SELECT
    DATE(event_time) AS d,
    tracking_token,
    MAX(IF(event_type = 'click', 1, 0)) AS has_click,
    MAX(IF(event_type = 'purchase', 1, 0)) AS has_purchase,
    SUM(IF(event_type = 'purchase', qty * price, 0)) AS revenue
  FROM `analytics.events_dedup`
  GROUP BY 1, 2
)
SELECT
  rec.d,
  rec.experiment_bucket,
  COUNT(*) AS recommendation_requests,
  SUM(evt.has_click) AS click_sessions,
  SUM(evt.has_purchase) AS purchase_sessions,
  SAFE_DIVIDE(SUM(evt.has_click), COUNT(*)) AS ctr,
  SAFE_DIVIDE(SUM(evt.has_purchase), COUNT(*)) AS cvr,
  SAFE_DIVIDE(SUM(evt.revenue), NULLIF(SUM(evt.has_purchase), 0)) AS aov
FROM rec
LEFT JOIN evt ON rec.d = evt.d AND rec.tracking_token = evt.tracking_token
GROUP BY 1, 2;

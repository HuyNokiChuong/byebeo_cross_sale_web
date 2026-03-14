MERGE `analytics.events_dedup` target
USING (
  SELECT * EXCEPT(row_num)
  FROM (
    SELECT
      *,
      ROW_NUMBER() OVER (
        PARTITION BY event_id
        ORDER BY ingest_time DESC
      ) AS row_num
    FROM `analytics.events_raw`
    WHERE event_time >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 MINUTE)
  )
  WHERE row_num = 1
) src
ON target.event_id = src.event_id
WHEN MATCHED THEN
  UPDATE SET
    event_time = src.event_time,
    ingest_time = src.ingest_time,
    event_type = src.event_type,
    user_id = src.user_id,
    device_id = src.device_id,
    identity_key = src.identity_key,
    channel = src.channel,
    placement = src.placement,
    request_id = src.request_id,
    tracking_token = src.tracking_token,
    sku_id = src.sku_id,
    order_id = src.order_id,
    qty = src.qty,
    price = src.price,
    metadata = src.metadata
WHEN NOT MATCHED THEN
  INSERT ROW;

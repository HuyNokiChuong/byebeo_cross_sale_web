# BigQuery Order History Integration

## Goal
Use `order_line` purchase history to predict what SKU a customer is likely to buy next.

## Required columns
- `user_id`
- `order_id`
- `sku_id`

## Optional columns
- `order_time` (improves sequence quality)
- `qty`

## How scoring works
- User affinity (repeat purchase behavior): `55%`
- User-specific transition from source SKU -> next SKU: `30%`
- Global transition from source SKU -> next SKU: `20%`
- Global popularity prior: `10%`

The history score is merged into the main ranker (`co_buy_score` + `business_priority`), then existing hard constraints are applied.

## Runtime controls
- `GET /internal/history-model`: model metadata and row count.
- `POST /internal/history-model/reload`: reload model from BigQuery without server restart.

## Local check
```bash
export FEATURE_BACKEND=bigquery
export BIGQUERY_PROJECT='your-project'
export BIGQUERY_ORDER_LINE_TABLE='your-project.analytics.order_line'
python3 scripts/bigquery_history_preview.py --user-id u123 --source-sku sku_001 --limit 10
```

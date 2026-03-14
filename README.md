# Personalized Conversion Platform

FastAPI foundation for a hybrid recommendation engine focused on conversion optimization.

## Features implemented
- End-user web app at `/` (user-facing recommendation console)
- `POST /v1/recommendations`
- `POST /v1/events`
- Hybrid candidate generation (`embedding + co-buy + popularity fallback`)
- Re-ranking with fixed weighted formula and hard constraints
- Stable A/B bucket assignment by `user_id + device_id`
- Domain rule packs for `cosmetics` and `outfit`
- Redis cache abstraction with BigQuery snapshot fallback (local in-memory adapters)
- Purchase-history model from BigQuery `order_line` for next-SKU prediction
- Internal metrics endpoint (`/internal/metrics`) with P95 latency and error-rate snapshot
- Optional internal endpoint protection via `INTERNAL_API_KEY` + `X-Internal-Key`
- Internal endpoints for history model status/reload:
  - `GET /internal/history-model`
  - `POST /internal/history-model/reload`
- BigQuery data-contract SQL files and pipeline SQL templates
- Unit and integration test coverage for scoring, identity merge, filtering, attribution, and fallback

## Quick start
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
uvicorn app.main:app --reload --port 8000
```

If using BigQuery order history:
```bash
pip install -e '.[bigquery]'
```

## Local deploy + seed test data
```bash
./scripts/run_local.sh
python3 scripts/seed_test_data.py --sessions 180 --seed 360
```

One-command bootstrap:
```bash
./scripts/bootstrap_local_test.sh
```

Stop local server:
```bash
./scripts/stop_local.sh
```

## Connect BigQuery `order_line` (next SKU prediction)
Set environment variables:
```bash
export FEATURE_BACKEND=bigquery
export BIGQUERY_PROJECT='your-gcp-project'
export BIGQUERY_ORDER_LINE_TABLE='your-gcp-project.analytics.order_line'
export BIGQUERY_USER_ID_COLUMN='user_id'
export BIGQUERY_ORDER_ID_COLUMN='order_id'
export BIGQUERY_SKU_ID_COLUMN='sku_id'
export BIGQUERY_ORDER_TIME_COLUMN='order_time'   # optional
export BIGQUERY_QTY_COLUMN='qty'                 # optional
export BIGQUERY_LOOKBACK_DAYS='365'
export BIGQUERY_MAX_ROWS='1000000'
```

Start API:
```bash
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Preview BigQuery-trained recommendations from CLI:
```bash
python3 scripts/bigquery_history_preview.py --user-id u123 --source-sku sku_001 --limit 10
```

Reload model after `order_line` updates:
```bash
curl -X POST http://127.0.0.1:8000/internal/history-model/reload
```

## Run tests
```bash
pytest
```

## API examples
User-facing app:
- `http://127.0.0.1:8000/`
- `http://127.0.0.1:8000/docs` (dev swagger)

### End-user tự setup BigQuery trên UI
1. Mở web app: `http://127.0.0.1:8000/`
2. Ở khối `BigQuery Setup (Order Line)`, nhập:
   - `Table`: `project.dataset.order_line`
   - mapping cột: `user_id`, `order_id`, `sku_id`, `order_time`, `qty` (đổi theo bảng thực tế)
3. Bấm `Connect BigQuery`.
4. Bấm `Reload model` để nạp lịch sử mua hàng mới nhất.
5. Xem trạng thái ở các ô `Backend / Loaded / Rows / Message`.

Lưu ý:
- Máy chạy API cần cài thêm package:
  - `pip install -e '.[bigquery]'`
- Cần có quyền truy cập BigQuery (ADC/service account).

### Recommendations
```bash
curl -X POST http://127.0.0.1:8000/v1/recommendations \
  -H 'Content-Type: application/json' \
  -d '{
    "request_id": "ad6d5ca9-c73a-4d28-a170-05d8fef6f8b8",
    "timestamp": "2026-03-04T09:00:00Z",
    "channel": "web",
    "placement": "pdp",
    "strategy": "cross_sell",
    "user": {"user_id": "u1", "device_id": "d1"},
    "context": {
      "sku_id": "sku_cleanser_01",
      "category_id": "skincare",
      "cart_items": [{"sku_id":"sku_cleanser_01","qty":1,"price":120000}],
      "price_band": "mid"
    },
    "limit": 8
  }'
```

### Events
```bash
curl -X POST http://127.0.0.1:8000/v1/events \
  -H 'Content-Type: application/json' \
  -d '{
    "event_id": "f64b2849-b5ec-4abf-b4ba-7892f717f8d8",
    "event_time": "2026-03-04T09:03:00Z",
    "event_type": "click",
    "user": {"user_id": "u1", "device_id": "d1"},
    "placement": "pdp",
    "request_id": "ad6d5ca9-c73a-4d28-a170-05d8fef6f8b8",
    "tracking_token": "token",
    "sku_id": "sku_toner_01",
    "order_id": null,
    "qty": 1,
    "price": 90000
  }'
```

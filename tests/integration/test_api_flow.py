from __future__ import annotations

import time
import uuid
from typing import Optional

from app.dependencies import get_event_store


def _recommendation_payload(*, strategy: str = "cross_sell", request_id: Optional[str] = None) -> dict:
    return {
        "request_id": request_id or str(uuid.uuid4()),
        "timestamp": "2026-03-04T09:00:00Z",
        "channel": "web",
        "placement": "pdp",
        "strategy": strategy,
        "user": {"user_id": "u1", "device_id": "d1"},
        "context": {
            "sku_id": "sku_cleanser_01",
            "category_id": "skincare",
            "cart_items": [{"sku_id": "sku_cleanser_01", "qty": 1, "price": 120000}],
            "price_band": "mid",
        },
        "limit": 8,
    }


def _event_payload(*, tracking_token: str, request_id: str) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "event_time": "2026-03-04T09:03:00Z",
        "event_type": "add_to_cart",
        "user": {"user_id": "u1", "device_id": "d1"},
        "placement": "pdp",
        "request_id": request_id,
        "tracking_token": tracking_token,
        "sku_id": "sku_sunscreen_01",
        "order_id": None,
        "qty": 2,
        "price": 220000,
    }


def test_recommendation_contract_and_model_versions(client) -> None:
    response = client.post("/v1/recommendations", json=_recommendation_payload())
    assert response.status_code == 200

    payload = response.json()
    assert payload["model_version"] == "rec-hybrid-v1.0.0"
    assert payload["ranker_version"] == "ranker-v1.0.0"
    assert payload["ttl_seconds"] == 300
    assert payload["experiment_bucket"] in {"control", "treatment_10", "treatment_50"}


def test_root_serves_end_user_frontend(client) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "Conversion Pilot Console" in response.text


def test_event_to_feature_to_recommendation_flow(client) -> None:
    request_id = str(uuid.uuid4())
    rec = client.post("/v1/recommendations", json=_recommendation_payload(request_id=request_id))
    token = rec.json()["tracking_token"]

    event = client.post("/v1/events", json=_event_payload(tracking_token=token, request_id=request_id))
    assert event.status_code == 200

    rec_after = client.post("/v1/recommendations", json=_recommendation_payload())
    assert rec_after.status_code == 200
    sku_ids = [item["sku_id"] for item in rec_after.json()["items"]]
    assert "sku_sunscreen_01" in sku_ids


def test_ab_assignment_stable_for_same_identity(client) -> None:
    r1 = client.post("/v1/recommendations", json=_recommendation_payload(request_id=str(uuid.uuid4())))
    r2 = client.post("/v1/recommendations", json=_recommendation_payload(request_id=str(uuid.uuid4())))
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["experiment_bucket"] == r2.json()["experiment_bucket"]


def test_redis_unavailable_fallback_within_400ms(client) -> None:
    status = client.get("/internal/cache").json()["redis_available"]
    if status:
        client.post("/internal/cache/toggle")

    start = time.perf_counter()
    rec = client.post("/v1/recommendations", json=_recommendation_payload())
    elapsed = time.perf_counter() - start

    assert rec.status_code == 200
    assert elapsed < 0.4

    status_after = client.get("/internal/cache").json()["redis_available"]
    if not status_after:
        client.post("/internal/cache/toggle")


def test_pdp_cross_sell_returns_at_least_four_items(client) -> None:
    rec = client.post("/v1/recommendations", json=_recommendation_payload(strategy="cross_sell"))
    assert rec.status_code == 200
    assert len(rec.json()["items"]) >= 4


def test_cart_upsell_respects_price_band(client) -> None:
    payload = _recommendation_payload(strategy="upsell")
    rec = client.post("/v1/recommendations", json=payload)
    assert rec.status_code == 200

    items = rec.json()["items"]
    assert len(items) >= 1
    source_price = payload["context"]["cart_items"][0]["price"]
    for item in items:
        assert source_price * 1.10 <= item["price"] <= source_price * 1.40


def test_attribution_join_by_request_id_or_tracking_token(client) -> None:
    request_id = str(uuid.uuid4())
    rec = client.post("/v1/recommendations", json=_recommendation_payload(request_id=request_id))
    token = rec.json()["tracking_token"]

    click_event = {
        "event_id": str(uuid.uuid4()),
        "event_time": "2026-03-04T09:05:00Z",
        "event_type": "click",
        "user": {"user_id": "u1", "device_id": "d1"},
        "placement": "pdp",
        "request_id": request_id,
        "tracking_token": token,
        "sku_id": "sku_toner_01",
        "order_id": None,
        "qty": 1,
        "price": 90000,
    }
    response = client.post("/v1/events", json=click_event)
    assert response.status_code == 200

    event_store = get_event_store()
    attributed = event_store.find_attributed_events(request_id=request_id, tracking_token=token)
    assert len(attributed) >= 1


def test_internal_metrics_exposes_p95_and_error_rate(client) -> None:
    client.post("/v1/recommendations", json=_recommendation_payload())
    response = client.get("/internal/metrics")
    assert response.status_code == 200
    payload = response.json()
    assert payload["request_count"] >= 1
    assert "latency_p95_ms" in payload
    assert "error_rate" in payload


def test_internal_history_model_status_and_reload(client) -> None:
    status_resp = client.get("/internal/history-model")
    assert status_resp.status_code == 200
    status_body = status_resp.json()
    assert "backend" in status_body
    assert "status" in status_body

    reload_resp = client.post("/internal/history-model/reload")
    assert reload_resp.status_code == 200
    reload_body = reload_resp.json()
    assert "loaded" in reload_body


def test_public_bigquery_setup_status_endpoint(client) -> None:
    response = client.get("/v1/setup/bigquery/status")
    assert response.status_code == 200
    body = response.json()
    assert "connected" in body
    assert "loaded" in body
    assert "backend" in body


def test_public_bigquery_setup_config_and_disable(client) -> None:
    setup_payload = {
        "enabled": True,
        "project": "demo-project",
        "table": "demo-project.analytics.order_line",
        "user_id_column": "user_id",
        "order_id_column": "order_id",
        "sku_id_column": "sku_id",
        "order_time_column": "order_time",
        "qty_column": "qty",
        "lookback_days": 365,
        "max_rows": 1000000,
        "location": None,
        "auto_reload": False,
    }
    setup_resp = client.post("/v1/setup/bigquery", json=setup_payload)
    assert setup_resp.status_code == 200
    setup_body = setup_resp.json()
    assert setup_body["connected"] is True
    assert setup_body["backend"] == "bigquery"

    disable_resp = client.post("/v1/setup/bigquery", json={"enabled": False, "table": "demo.a.b"})
    assert disable_resp.status_code == 200
    disable_body = disable_resp.json()
    assert disable_body["connected"] is False


def test_public_bigquery_setup_rejects_invalid_table_reference(client) -> None:
    payload = {
        "enabled": True,
        "table": "invalid-table-name",
        "auto_reload": False,
    }
    response = client.post("/v1/setup/bigquery", json=payload)
    assert response.status_code == 400

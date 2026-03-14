from __future__ import annotations

import uuid

from app.dependencies import get_event_store, get_model_registry
from app.services.ab_testing import assign_bucket
from app.services.identity import build_identity_key


def test_model_registry_latest_entry_is_served(client) -> None:
    payload = {
        "request_id": str(uuid.uuid4()),
        "timestamp": "2026-03-04T09:00:00Z",
        "channel": "app",
        "placement": "home",
        "strategy": "personalized",
        "user": {"user_id": "u1", "device_id": "d1"},
        "context": {"sku_id": None, "category_id": "skincare", "cart_items": [], "price_band": "mid"},
        "limit": 6,
    }
    response = client.post("/v1/recommendations", json=payload)
    assert response.status_code == 200

    registry = get_model_registry().latest()
    body = response.json()
    assert body["model_version"] == registry.model_version
    assert body["ranker_version"] == registry.ranker_version
    assert registry.artifact_uri.startswith("gs://")


def test_experiment_assignment_is_logged_stably(client) -> None:
    identity_key = build_identity_key("u1", "d1")
    expected_bucket = assign_bucket(identity_key)

    payload = {
        "request_id": str(uuid.uuid4()),
        "timestamp": "2026-03-04T09:00:00Z",
        "channel": "app",
        "placement": "home",
        "strategy": "personalized",
        "user": {"user_id": "u1", "device_id": "d1"},
        "context": {"sku_id": None, "category_id": "skincare", "cart_items": [], "price_band": "mid"},
        "limit": 6,
    }

    response = client.post("/v1/recommendations", json=payload)
    assert response.status_code == 200

    event_store = get_event_store()
    assert event_store.experiment_assignments[identity_key] == expected_bucket

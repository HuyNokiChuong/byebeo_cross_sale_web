from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import dependencies
from app.main import app


@pytest.fixture(autouse=True)
def reset_singletons() -> None:
    dependencies.get_event_service.cache_clear()
    dependencies.get_recommendation_service.cache_clear()
    dependencies.get_feature_store.cache_clear()
    dependencies.get_event_store.cache_clear()
    dependencies.get_purchase_history_loader.cache_clear()
    dependencies.get_catalog_repo.cache_clear()
    dependencies.get_model_registry.cache_clear()
    dependencies.get_cache.cache_clear()
    dependencies.get_metrics_store.cache_clear()
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)

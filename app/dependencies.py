"""Application dependency wiring."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from app.config import (
    BIGQUERY_LOCATION,
    BIGQUERY_LOOKBACK_DAYS,
    BIGQUERY_MAX_ROWS,
    BIGQUERY_ORDER_ID_COLUMN,
    BIGQUERY_ORDER_LINE_TABLE,
    BIGQUERY_ORDER_TIME_COLUMN,
    BIGQUERY_PROJECT,
    BIGQUERY_QTY_COLUMN,
    BIGQUERY_SKU_ID_COLUMN,
    BIGQUERY_USER_ID_COLUMN,
    FEATURE_BACKEND,
)
from app.repositories.cache import RedisLikeCache
from app.repositories.catalog import CatalogRepository
from app.repositories.event_store import EventStore
from app.repositories.feature_store import FeatureStore
from app.repositories.model_registry import ModelRegistryRepository
from app.repositories.purchase_history import BigQueryPurchaseHistoryLoader
from app.services.event_service import EventService
from app.services.metrics import MetricsStore
from app.services.recommendation_service import RecommendationService


@lru_cache(maxsize=1)
def get_cache() -> RedisLikeCache:
    return RedisLikeCache()


@lru_cache(maxsize=1)
def get_catalog_repo() -> CatalogRepository:
    return CatalogRepository()


@lru_cache(maxsize=1)
def get_event_store() -> EventStore:
    return EventStore()


@lru_cache(maxsize=1)
def get_purchase_history_loader() -> Optional[BigQueryPurchaseHistoryLoader]:
    if FEATURE_BACKEND != "bigquery":
        return None
    if not BIGQUERY_ORDER_LINE_TABLE:
        return None

    return BigQueryPurchaseHistoryLoader(
        project=BIGQUERY_PROJECT,
        table=BIGQUERY_ORDER_LINE_TABLE,
        user_id_column=BIGQUERY_USER_ID_COLUMN,
        order_id_column=BIGQUERY_ORDER_ID_COLUMN,
        sku_id_column=BIGQUERY_SKU_ID_COLUMN,
        order_time_column=BIGQUERY_ORDER_TIME_COLUMN or None,
        qty_column=BIGQUERY_QTY_COLUMN or None,
        lookback_days=BIGQUERY_LOOKBACK_DAYS,
        max_rows=BIGQUERY_MAX_ROWS,
        location=BIGQUERY_LOCATION,
    )


@lru_cache(maxsize=1)
def get_feature_store() -> FeatureStore:
    return FeatureStore(get_cache(), purchase_history_loader=get_purchase_history_loader())


@lru_cache(maxsize=1)
def get_model_registry() -> ModelRegistryRepository:
    return ModelRegistryRepository()


@lru_cache(maxsize=1)
def get_recommendation_service() -> RecommendationService:
    return RecommendationService(
        catalog_repo=get_catalog_repo(),
        feature_store=get_feature_store(),
        event_store=get_event_store(),
        model_registry=get_model_registry(),
    )


@lru_cache(maxsize=1)
def get_event_service() -> EventService:
    return EventService(event_store=get_event_store(), feature_store=get_feature_store())


@lru_cache(maxsize=1)
def get_metrics_store() -> MetricsStore:
    return MetricsStore()

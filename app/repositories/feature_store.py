"""Feature access layer with Redis fallback to BigQuery snapshots."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from app.config import REDIS_FEATURE_TTL_SECONDS
from app.data.bootstrap import (
    build_co_buy,
    build_item_embeddings,
    build_popularity,
    build_realtime_counters,
    build_user_features,
)
from app.models import UserFeatures
from app.repositories.cache import RedisLikeCache, RedisUnavailableError
from app.repositories.purchase_history import BigQueryPurchaseHistoryLoader, PurchaseHistoryModel

LOGGER = logging.getLogger(__name__)


def _dot(left: Sequence[float], right: Sequence[float]) -> float:
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    return sum(left[index] * right[index] for index in range(size))


class FeatureStore:
    def __init__(
        self,
        cache: RedisLikeCache,
        *,
        purchase_history_loader: Optional[BigQueryPurchaseHistoryLoader] = None,
    ) -> None:
        self._cache = cache
        self._user_features_daily = build_user_features()
        self._item_embeddings = build_item_embeddings()
        self._co_buy = build_co_buy()
        self._popularity = build_popularity()
        self._rt_counters = build_realtime_counters()
        self._purchase_history_loader = purchase_history_loader
        self._purchase_history_model = PurchaseHistoryModel.empty("bootstrap")

        if self._purchase_history_loader:
            self.reload_purchase_history_model()

    def configure_purchase_history_loader(
        self,
        loader: Optional[BigQueryPurchaseHistoryLoader],
        *,
        reset_model_if_disabled: bool = True,
    ) -> Dict[str, object]:
        self._purchase_history_loader = loader
        if loader is None and reset_model_if_disabled:
            self._purchase_history_model = PurchaseHistoryModel.empty("local-disabled")
        return self.purchase_history_status()

    def get_user_features(self, identity_key: str) -> UserFeatures:
        cache_key = f"uf:{identity_key}"
        try:
            cached = self._cache.get(cache_key)
            if cached is not None:
                return cached
        except RedisUnavailableError:
            pass

        default = UserFeatures(identity_key=identity_key, segment="general")
        features = self._user_features_daily.get(identity_key, default)
        copied = replace(features)

        try:
            self._cache.set(cache_key, copied, REDIS_FEATURE_TTL_SECONDS)
        except RedisUnavailableError:
            pass
        return copied

    def get_embedding_candidates(
        self,
        user_features: UserFeatures,
        *,
        limit: int,
        exclude_skus: Optional[Iterable[str]] = None,
    ) -> List[Tuple[str, float]]:
        excluded = set(exclude_skus or [])
        scored: List[Tuple[str, float]] = []
        for sku_id, embedding in self._item_embeddings.items():
            if sku_id in excluded:
                continue
            score = _dot(user_features.embedding, embedding)
            if score > 0:
                scored.append((sku_id, min(score, 1.0)))
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]

    def get_co_buy_candidates(self, source_sku: Optional[str], *, limit: int) -> List[Tuple[str, float]]:
        if not source_sku:
            return []
        return self._co_buy.get(source_sku, [])[:limit]

    def get_popularity_candidates(self, segment: str, *, limit: int) -> List[str]:
        prioritized = self._popularity.get(segment) or self._popularity["general"]
        return prioritized[:limit]

    def get_session_intent(self, sku_id: str) -> float:
        counters = self._rt_counters.get(sku_id)
        if not counters:
            return 0.0
        return min(1.0, float(counters["purchase_intent"]))

    @staticmethod
    def _extract_user_id(identity_key: str) -> Optional[str]:
        if not identity_key.startswith("user:"):
            return None
        main = identity_key.split("|", 1)[0]
        return main.split(":", 1)[1] if ":" in main else None

    def get_purchase_history_candidates(
        self,
        identity_key: str,
        source_sku: Optional[str],
        *,
        limit: int,
        exclude_skus: Optional[Iterable[str]] = None,
    ) -> List[Tuple[str, float]]:
        user_id = self._extract_user_id(identity_key)
        return self._purchase_history_model.recommend(
            user_id=user_id,
            source_sku=source_sku,
            limit=limit,
            exclude_skus=exclude_skus,
        )

    def update_realtime_counter(self, sku_id: str, event_type: str, qty: int) -> None:
        counters = self._rt_counters[sku_id]
        if event_type == "impression":
            counters["view_count_15m"] += qty
            counters["purchase_intent"] += 0.01 * qty
        elif event_type == "click":
            counters["view_count_15m"] += qty
            counters["purchase_intent"] += 0.05 * qty
        elif event_type == "add_to_cart":
            counters["add_to_cart_count_15m"] += qty
            counters["purchase_intent"] += 0.18 * qty
        elif event_type == "purchase":
            counters["purchase_intent"] += 0.25 * qty

        counters["purchase_intent"] = min(counters["purchase_intent"], 1.0)

    def reload_purchase_history_model(self) -> Dict[str, object]:
        if not self._purchase_history_loader:
            return {
                "loaded": False,
                "backend": "local",
                "reason": "bigquery loader not configured",
                "status": self._purchase_history_model.status(),
            }

        try:
            self._purchase_history_model = self._purchase_history_loader.load()
            return {
                "loaded": True,
                "backend": "bigquery",
                "status": self._purchase_history_model.status(),
            }
        except Exception as exc:  # broad catch to keep API alive with fallback behavior
            LOGGER.exception("failed to load purchase history model from BigQuery")
            self._purchase_history_model = PurchaseHistoryModel.empty("empty-fallback")
            return {
                "loaded": False,
                "backend": "bigquery",
                "reason": str(exc),
                "status": self._purchase_history_model.status(),
            }

    def purchase_history_status(self) -> Dict[str, object]:
        backend = "bigquery" if self._purchase_history_loader else "local"
        loader_config = self._purchase_history_loader.config() if self._purchase_history_loader else None
        return {
            "backend": backend,
            "config": loader_config,
            "status": self._purchase_history_model.status(),
        }

    def availability_snapshot(self) -> Dict[str, object]:
        return {
            "redis_available": self._cache.available,
            "purchase_history": self.purchase_history_status(),
        }

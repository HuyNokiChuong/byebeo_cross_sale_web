"""Recommendation orchestration service."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.config import DEFAULT_EXPERIMENT_NAME, DEFAULT_TTL_SECONDS
from app.models import Candidate
from app.repositories.catalog import CatalogRepository
from app.repositories.event_store import EventStore, RecommendationLog
from app.repositories.feature_store import FeatureStore
from app.repositories.model_registry import ModelRegistryRepository
from app.schemas import RecommendationItem, RecommendationRequest, RecommendationResponse
from app.services.ab_testing import assign_bucket
from app.services.identity import build_identity_key
from app.services.ranker import rank_candidates


class RecommendationService:
    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        feature_store: FeatureStore,
        event_store: EventStore,
        model_registry: ModelRegistryRepository,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._feature_store = feature_store
        self._event_store = event_store
        self._model_registry = model_registry

    @staticmethod
    def _generate_tracking_token(request_id: str, identity_key: str, now: datetime) -> str:
        raw = f"{request_id}:{identity_key}:{now.isoformat()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]

    @staticmethod
    def _infer_domain(category_id: Optional[str]) -> str:
        if category_id in {"skincare", "suncare", "makeup"}:
            return "cosmetics"
        if category_id in {"top", "bottom", "outerwear", "shoes", "accessories"}:
            return "outfit"
        return "consumer"

    def _build_candidate_pool(self, payload: RecommendationRequest, identity_key: str) -> List[Candidate]:
        user_features = self._feature_store.get_user_features(identity_key)

        excluded = {item.sku_id for item in payload.context.cart_items}
        if payload.context.sku_id:
            excluded.add(payload.context.sku_id)

        candidate_map: Dict[str, Candidate] = {}

        history_rows = self._feature_store.get_purchase_history_candidates(
            identity_key,
            payload.context.sku_id,
            limit=payload.limit * 5,
            exclude_skus=excluded,
        )
        for sku_id, score in history_rows:
            candidate = candidate_map.setdefault(sku_id, Candidate(sku_id=sku_id, strategy=payload.strategy.value))
            candidate.co_buy_score = max(candidate.co_buy_score, score)
            candidate.business_priority = max(candidate.business_priority, score * 0.65)
            if "purchase_history_next" not in candidate.reason_codes:
                candidate.reason_codes.append("purchase_history_next")

        embedding_rows = self._feature_store.get_embedding_candidates(user_features, limit=payload.limit * 4, exclude_skus=excluded)
        for sku_id, score in embedding_rows:
            candidate = candidate_map.setdefault(sku_id, Candidate(sku_id=sku_id, strategy=payload.strategy.value))
            candidate.embedding_score = max(candidate.embedding_score, score)
            if "similar_taste" not in candidate.reason_codes:
                candidate.reason_codes.append("similar_taste")

        co_buy_rows = self._feature_store.get_co_buy_candidates(payload.context.sku_id, limit=payload.limit * 3)
        for sku_id, score in co_buy_rows:
            if sku_id in excluded:
                continue
            candidate = candidate_map.setdefault(sku_id, Candidate(sku_id=sku_id, strategy=payload.strategy.value))
            candidate.co_buy_score = max(candidate.co_buy_score, score)
            if "co_buy" not in candidate.reason_codes:
                candidate.reason_codes.append("co_buy")

        for sku_id in self._feature_store.get_popularity_candidates(user_features.segment, limit=payload.limit * 2):
            if sku_id in excluded:
                continue
            candidate = candidate_map.setdefault(sku_id, Candidate(sku_id=sku_id, strategy=payload.strategy.value))
            candidate.business_priority = max(candidate.business_priority, 0.6)
            if "popular_fallback" not in candidate.reason_codes:
                candidate.reason_codes.append("popular_fallback")

        for candidate in candidate_map.values():
            candidate.session_intent = self._feature_store.get_session_intent(candidate.sku_id)

        return list(candidate_map.values())

    def recommend(self, payload: RecommendationRequest) -> RecommendationResponse:
        now = datetime.now(timezone.utc)
        identity_key = build_identity_key(payload.user.user_id, payload.user.device_id)
        bucket = assign_bucket(identity_key, DEFAULT_EXPERIMENT_NAME)
        self._event_store.log_experiment_assignment(identity_key, bucket)

        candidates = self._build_candidate_pool(payload, identity_key)
        catalog = self._catalog_repo.all_items()
        source_sku = payload.context.sku_id or (payload.context.cart_items[0].sku_id if payload.context.cart_items else None)
        source_price = None

        if payload.context.cart_items:
            source_price = payload.context.cart_items[0].price
        elif source_sku and source_sku in catalog:
            source_price = catalog[source_sku].price

        ranked = rank_candidates(
            candidates,
            catalog,
            payload.strategy.value,
            domain=self._infer_domain(payload.context.category_id),
            user_features=self._feature_store.get_user_features(identity_key),
            source_sku=source_sku,
            source_price=source_price,
            limit=payload.limit,
        )

        response_items: List[RecommendationItem] = []
        for candidate, score in ranked:
            item = catalog[candidate.sku_id]
            response_items.append(
                RecommendationItem(
                    sku_id=item.sku_id,
                    score=round(score, 6),
                    reason_codes=sorted(set(candidate.reason_codes)),
                    strategy=payload.strategy,
                    price=item.price,
                    currency=item.currency,
                )
            )

        tracking_token = self._generate_tracking_token(str(payload.request_id), identity_key, now)
        model_entry = self._model_registry.latest()

        self._event_store.log_recommendation(
            RecommendationLog(
                request_id=str(payload.request_id),
                tracking_token=tracking_token,
                identity_key=identity_key,
                placement=payload.placement.value,
                strategy=payload.strategy.value,
                bucket=bucket,
                sku_ids=[item.sku_id for item in response_items],
                timestamp=now,
            )
        )

        return RecommendationResponse(
            request_id=payload.request_id,
            model_version=model_entry.model_version,
            ranker_version=model_entry.ranker_version,
            items=response_items,
            tracking_token=tracking_token,
            ttl_seconds=DEFAULT_TTL_SECONDS,
            experiment_bucket=bucket,
        )

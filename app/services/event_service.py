"""Event ingestion service."""

from __future__ import annotations

from datetime import datetime, timezone

from app.repositories.event_store import EventStore
from app.repositories.feature_store import FeatureStore
from app.schemas import EventAck, EventRequest
from app.services.identity import build_identity_key


class EventService:
    def __init__(self, *, event_store: EventStore, feature_store: FeatureStore) -> None:
        self._event_store = event_store
        self._feature_store = feature_store

    def ingest(self, payload: EventRequest) -> EventAck:
        identity_key = build_identity_key(payload.user.user_id, payload.user.device_id)
        event_dict = {
            "event_id": str(payload.event_id),
            "event_time": payload.event_time,
            "event_type": payload.event_type.value,
            "identity_key": identity_key,
            "placement": payload.placement.value,
            "request_id": str(payload.request_id) if payload.request_id else None,
            "tracking_token": payload.tracking_token,
            "sku_id": payload.sku_id,
            "order_id": payload.order_id,
            "qty": payload.qty,
            "price": payload.price,
        }

        inserted = self._event_store.ingest_event(event_dict)
        if inserted:
            self._feature_store.update_realtime_counter(payload.sku_id, payload.event_type.value, payload.qty)

        return EventAck(status="ok", ingested_at=datetime.now(timezone.utc))

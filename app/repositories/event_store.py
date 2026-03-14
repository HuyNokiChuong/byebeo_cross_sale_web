"""Event ingestion and attribution logs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class RecommendationLog:
    request_id: str
    tracking_token: str
    identity_key: str
    placement: str
    strategy: str
    bucket: str
    sku_ids: List[str]
    timestamp: datetime


class EventStore:
    def __init__(self) -> None:
        self.events_raw: List[Dict[str, object]] = []
        self._dedup_ids: set[str] = set()
        self.recommendation_logs: List[RecommendationLog] = []
        self.experiment_assignments: Dict[str, str] = {}

    def ingest_event(self, payload: Dict[str, object]) -> bool:
        event_id = str(payload["event_id"])
        if event_id in self._dedup_ids:
            return False
        self._dedup_ids.add(event_id)
        self.events_raw.append(payload)
        return True

    def log_recommendation(self, record: RecommendationLog) -> None:
        self.recommendation_logs.append(record)

    def log_experiment_assignment(self, identity_key: str, bucket: str) -> None:
        self.experiment_assignments[identity_key] = bucket

    def find_attributed_events(self, request_id: Optional[str], tracking_token: Optional[str]) -> List[Dict[str, object]]:
        output: List[Dict[str, object]] = []
        for event in self.events_raw:
            event_request = event.get("request_id")
            event_tracking = event.get("tracking_token")
            if request_id and str(event_request) == request_id:
                output.append(event)
                continue
            if tracking_token and event_tracking == tracking_token:
                output.append(event)
        return output

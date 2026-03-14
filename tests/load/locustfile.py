from __future__ import annotations

import uuid

from locust import HttpUser, between, task


class RecommendationUser(HttpUser):
    wait_time = between(0.01, 0.05)

    @task(3)
    def recommendations(self) -> None:
        self.client.post(
            "/v1/recommendations",
            json={
                "request_id": str(uuid.uuid4()),
                "timestamp": "2026-03-04T09:00:00Z",
                "channel": "web",
                "placement": "pdp",
                "strategy": "cross_sell",
                "user": {"user_id": "u1", "device_id": "d1"},
                "context": {
                    "sku_id": "sku_cleanser_01",
                    "category_id": "skincare",
                    "cart_items": [{"sku_id": "sku_cleanser_01", "qty": 1, "price": 120000}],
                    "price_band": "mid",
                },
                "limit": 8,
            },
        )

    @task(2)
    def events(self) -> None:
        self.client.post(
            "/v1/events",
            json={
                "event_id": str(uuid.uuid4()),
                "event_time": "2026-03-04T09:03:00Z",
                "event_type": "click",
                "user": {"user_id": "u1", "device_id": "d1"},
                "placement": "pdp",
                "request_id": str(uuid.uuid4()),
                "tracking_token": str(uuid.uuid4()),
                "sku_id": "sku_sunscreen_01",
                "order_id": None,
                "qty": 1,
                "price": 220000,
            },
        )

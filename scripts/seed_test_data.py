#!/usr/bin/env python3
"""Seed local recommendation service with synthetic test traffic."""

from __future__ import annotations

import argparse
import json
import random
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass
class Scenario:
    channel: str
    placement: str
    strategy: str
    user_id: Optional[str]
    device_id: str
    context: Dict[str, Any]


SCENARIOS: List[Scenario] = [
    Scenario(
        channel="web",
        placement="pdp",
        strategy="cross_sell",
        user_id="u1",
        device_id="d1",
        context={
            "sku_id": "sku_cleanser_01",
            "category_id": "skincare",
            "cart_items": [{"sku_id": "sku_cleanser_01", "qty": 1, "price": 120000}],
            "price_band": "mid",
        },
    ),
    Scenario(
        channel="web",
        placement="cart",
        strategy="upsell",
        user_id="u1",
        device_id="d1",
        context={
            "sku_id": "sku_cleanser_01",
            "category_id": "skincare",
            "cart_items": [{"sku_id": "sku_cleanser_01", "qty": 1, "price": 120000}],
            "price_band": "mid",
        },
    ),
    Scenario(
        channel="app",
        placement="home",
        strategy="personalized",
        user_id="u2",
        device_id="d2",
        context={
            "sku_id": None,
            "category_id": "top",
            "cart_items": [],
            "price_band": "mid",
        },
    ),
    Scenario(
        channel="app",
        placement="pdp",
        strategy="similar",
        user_id="u3",
        device_id="d3",
        context={
            "sku_id": "sku_tee_01",
            "category_id": "top",
            "cart_items": [{"sku_id": "sku_tee_01", "qty": 1, "price": 190000}],
            "price_band": "mid",
        },
    ),
    Scenario(
        channel="web",
        placement="checkout",
        strategy="cross_sell",
        user_id=None,
        device_id="gd-01",
        context={
            "sku_id": "sku_snack_01",
            "category_id": "fmcg",
            "cart_items": [{"sku_id": "sku_snack_01", "qty": 2, "price": 45000}],
            "price_band": "low",
        },
    ),
    Scenario(
        channel="web",
        placement="post_purchase",
        strategy="cross_sell",
        user_id="u4",
        device_id="d4",
        context={
            "sku_id": "sku_jeans_01",
            "category_id": "bottom",
            "cart_items": [{"sku_id": "sku_jeans_01", "qty": 1, "price": 450000}],
            "price_band": "high",
        },
    ),
]


def _post_json(base_url: str, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    encoded = json.dumps(payload).encode("utf-8")
    req = Request(
        url=f"{base_url}{path}",
        data=encoded,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=5) as response:
        raw = response.read().decode("utf-8")
        return json.loads(raw)


def _get_json(base_url: str, path: str) -> Dict[str, Any]:
    req = Request(url=f"{base_url}{path}", method="GET")
    with urlopen(req, timeout=5) as response:
        return json.loads(response.read().decode("utf-8"))


def seed(base_url: str, sessions: int, random_seed: int) -> int:
    random.seed(random_seed)
    now = datetime.now(timezone.utc)

    stats = {
        "recommendation_requests": 0,
        "recommendation_failures": 0,
        "events_sent": 0,
        "impressions": 0,
        "clicks": 0,
        "add_to_cart": 0,
        "purchases": 0,
    }

    for index in range(sessions):
        scenario = random.choice(SCENARIOS)
        request_id = str(uuid.uuid4())
        timestamp = (now + timedelta(seconds=index)).isoformat().replace("+00:00", "Z")

        request_payload: Dict[str, Any] = {
            "request_id": request_id,
            "timestamp": timestamp,
            "channel": scenario.channel,
            "placement": scenario.placement,
            "strategy": scenario.strategy,
            "user": {
                "user_id": scenario.user_id,
                "device_id": scenario.device_id,
            },
            "context": scenario.context,
            "limit": random.choice([6, 8, 10, 12]),
        }

        try:
            rec = _post_json(base_url, "/v1/recommendations", request_payload)
        except (HTTPError, URLError, TimeoutError) as exc:
            stats["recommendation_failures"] += 1
            print(f"[warn] recommendation request failed at index {index}: {exc}", file=sys.stderr)
            continue

        stats["recommendation_requests"] += 1
        items = rec.get("items", [])
        if not items:
            continue

        tracking_token = rec["tracking_token"]
        event_time = timestamp

        def send_event(event_type: str, sku_id: str, qty: int, price: float, order_id: Optional[str] = None) -> None:
            payload = {
                "event_id": str(uuid.uuid4()),
                "event_time": event_time,
                "event_type": event_type,
                "user": {"user_id": scenario.user_id, "device_id": scenario.device_id},
                "placement": scenario.placement,
                "request_id": request_id,
                "tracking_token": tracking_token,
                "sku_id": sku_id,
                "order_id": order_id,
                "qty": qty,
                "price": price,
            }
            _post_json(base_url, "/v1/events", payload)
            stats["events_sent"] += 1
            key_map = {
                "impression": "impressions",
                "click": "clicks",
                "add_to_cart": "add_to_cart",
                "purchase": "purchases",
            }
            stats[key_map[event_type]] += 1

        top_items = items[: min(3, len(items))]

        # Always record at least one impression for attribution coverage.
        send_event("impression", top_items[0]["sku_id"], 1, float(top_items[0]["price"]))

        # Optional impression for additional candidate coverage.
        if len(top_items) > 1 and random.random() < 0.5:
            send_event("impression", top_items[1]["sku_id"], 1, float(top_items[1]["price"]))

        if random.random() < 0.60:
            send_event("click", top_items[0]["sku_id"], 1, float(top_items[0]["price"]))

        if random.random() < 0.35:
            send_event("add_to_cart", top_items[0]["sku_id"], 1, float(top_items[0]["price"]))

        if random.random() < 0.18:
            order_id = f"ord-{uuid.uuid4().hex[:10]}"
            send_event("purchase", top_items[0]["sku_id"], 1, float(top_items[0]["price"]), order_id=order_id)

    print(json.dumps(stats, indent=2))
    metrics = _get_json(base_url, "/internal/metrics")
    print("\ninternal_metrics:")
    print(json.dumps(metrics, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed local API with synthetic recommendation traffic")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="API base URL")
    parser.add_argument("--sessions", type=int, default=150, help="Number of recommendation sessions to simulate")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    try:
        health = _get_json(args.base_url, "/health")
    except Exception as exc:
        print(f"[error] failed to reach service at {args.base_url}: {exc}", file=sys.stderr)
        return 1

    print(f"service_health={health}")
    return seed(args.base_url, args.sessions, args.seed)


if __name__ == "__main__":
    raise SystemExit(main())

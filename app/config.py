"""Application constants and defaults."""

from __future__ import annotations

import os

MODEL_VERSION = "rec-hybrid-v1.0.0"
RANKER_VERSION = "ranker-v1.0.0"
DEFAULT_TTL_SECONDS = 300
MAX_RESULTS = 50
DEFAULT_EXPERIMENT_NAME = "recommendation_v1"

RANKER_WEIGHTS = {
    "embedding_score": 0.45,
    "co_buy_score": 0.25,
    "session_intent": 0.15,
    "business_priority": 0.10,
    "diversity_penalty": 0.05,
}

UPSELL_MIN_BAND = 0.10
UPSELL_MAX_BAND = 0.40
MAX_CONSECUTIVE_BRAND = 2

REDIS_FEATURE_TTL_SECONDS = 900


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


FEATURE_BACKEND = os.getenv("FEATURE_BACKEND", "local").strip().lower()

BIGQUERY_PROJECT = os.getenv("BIGQUERY_PROJECT")
BIGQUERY_ORDER_LINE_TABLE = os.getenv("BIGQUERY_ORDER_LINE_TABLE", "").strip()
BIGQUERY_USER_ID_COLUMN = os.getenv("BIGQUERY_USER_ID_COLUMN", "user_id").strip()
BIGQUERY_ORDER_ID_COLUMN = os.getenv("BIGQUERY_ORDER_ID_COLUMN", "order_id").strip()
BIGQUERY_SKU_ID_COLUMN = os.getenv("BIGQUERY_SKU_ID_COLUMN", "sku_id").strip()
BIGQUERY_ORDER_TIME_COLUMN = os.getenv("BIGQUERY_ORDER_TIME_COLUMN", "order_time").strip()
BIGQUERY_QTY_COLUMN = os.getenv("BIGQUERY_QTY_COLUMN", "qty").strip()
BIGQUERY_LOOKBACK_DAYS = _env_int("BIGQUERY_LOOKBACK_DAYS", 365)
BIGQUERY_MAX_ROWS = _env_int("BIGQUERY_MAX_ROWS", 1000000)
BIGQUERY_LOCATION = os.getenv("BIGQUERY_LOCATION")

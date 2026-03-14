#!/usr/bin/env python3
"""Preview next-SKU recommendations directly from BigQuery order_line."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.repositories.purchase_history import BigQueryPurchaseHistoryLoader


def build_loader_from_env() -> BigQueryPurchaseHistoryLoader:
    table = os.getenv("BIGQUERY_ORDER_LINE_TABLE", "").strip()
    if not table:
        raise RuntimeError("BIGQUERY_ORDER_LINE_TABLE is required")

    return BigQueryPurchaseHistoryLoader(
        project=os.getenv("BIGQUERY_PROJECT"),
        table=table,
        user_id_column=os.getenv("BIGQUERY_USER_ID_COLUMN", "user_id"),
        order_id_column=os.getenv("BIGQUERY_ORDER_ID_COLUMN", "order_id"),
        sku_id_column=os.getenv("BIGQUERY_SKU_ID_COLUMN", "sku_id"),
        order_time_column=os.getenv("BIGQUERY_ORDER_TIME_COLUMN", "order_time"),
        qty_column=os.getenv("BIGQUERY_QTY_COLUMN", "qty"),
        lookback_days=int(os.getenv("BIGQUERY_LOOKBACK_DAYS", "365")),
        max_rows=int(os.getenv("BIGQUERY_MAX_ROWS", "1000000")),
        location=os.getenv("BIGQUERY_LOCATION"),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview recommendations from BigQuery order history")
    parser.add_argument("--user-id", default=None, help="user_id in order_line")
    parser.add_argument("--source-sku", default=None, help="currently viewed/purchased sku")
    parser.add_argument("--limit", type=int, default=10, help="number of sku suggestions")
    args = parser.parse_args()

    try:
        loader = build_loader_from_env()
        model = loader.load()
    except Exception as exc:
        print(f"[error] failed to load model: {exc}", file=sys.stderr)
        return 1

    recommendations = model.recommend(
        user_id=args.user_id,
        source_sku=args.source_sku,
        limit=max(1, args.limit),
    )

    print("model_status=")
    print(json.dumps(model.status(), indent=2))
    print("\nrecommendations=")
    print(json.dumps(recommendations, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

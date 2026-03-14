"""Purchase-history model and BigQuery loader."""

from __future__ import annotations

import logging
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import DefaultDict, Dict, Iterable, List, Optional, Sequence, Tuple

LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class OrderLineRecord:
    user_id: str
    order_id: str
    sku_id: str
    order_time: Optional[datetime]
    qty: int


@dataclass
class _OrderAggregate:
    order_time: Optional[datetime]
    sku_counter: Counter


def _safe_iso_to_datetime(value: object) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None


def _normalize_counter(counter: Counter, *, limit: int) -> List[Tuple[str, float]]:
    if not counter:
        return []
    top_items = counter.most_common(limit)
    max_value = max(counter.values()) or 1
    return [(sku, min(1.0, value / max_value)) for sku, value in top_items]


class PurchaseHistoryModel:
    """In-memory model for next-SKU recommendation from purchase history."""

    def __init__(
        self,
        *,
        source_name: str,
        trained_at: Optional[datetime] = None,
        row_count: int = 0,
    ) -> None:
        self.source_name = source_name
        self.trained_at = trained_at or datetime.now(timezone.utc)
        self.row_count = row_count

        self.user_affinity: Dict[str, List[Tuple[str, float]]] = {}
        self.user_next: Dict[str, Dict[str, List[Tuple[str, float]]]] = {}
        self.global_next: Dict[str, List[Tuple[str, float]]] = {}
        self.global_popular: List[str] = []
        self.user_last_sku: Dict[str, str] = {}

    @classmethod
    def empty(cls, source_name: str = "empty") -> "PurchaseHistoryModel":
        return cls(source_name=source_name, row_count=0)

    @classmethod
    def build(cls, records: Sequence[OrderLineRecord], *, source_name: str) -> "PurchaseHistoryModel":
        model = cls(source_name=source_name, row_count=len(records))

        user_sku_counts: DefaultDict[str, Counter] = defaultdict(Counter)
        global_sku_counts: Counter = Counter()
        orders_by_user: DefaultDict[str, Dict[str, _OrderAggregate]] = defaultdict(dict)

        for row in records:
            if not row.user_id or not row.sku_id or not row.order_id:
                continue

            qty = row.qty if row.qty > 0 else 1
            user_sku_counts[row.user_id][row.sku_id] += qty
            global_sku_counts[row.sku_id] += qty

            user_orders = orders_by_user[row.user_id]
            aggregate = user_orders.get(row.order_id)
            if aggregate is None:
                aggregate = _OrderAggregate(order_time=row.order_time, sku_counter=Counter())
                user_orders[row.order_id] = aggregate

            aggregate.sku_counter[row.sku_id] += qty
            if aggregate.order_time is None and row.order_time is not None:
                aggregate.order_time = row.order_time

        user_transition_counts: DefaultDict[str, DefaultDict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
        global_transition_counts: DefaultDict[str, Counter] = defaultdict(Counter)

        for user_id, orders in orders_by_user.items():
            sorted_orders = sorted(
                orders.values(),
                key=lambda item: (
                    item.order_time or datetime(1970, 1, 1, tzinfo=timezone.utc),
                    tuple(sorted(item.sku_counter.keys())),
                ),
            )
            if not sorted_orders:
                continue

            last_order_sku = sorted_orders[-1].sku_counter.most_common(1)
            if last_order_sku:
                model.user_last_sku[user_id] = last_order_sku[0][0]

            for index in range(len(sorted_orders) - 1):
                current_order = sorted_orders[index].sku_counter
                next_order = sorted_orders[index + 1].sku_counter

                for source_sku in current_order.keys():
                    for target_sku in next_order.keys():
                        if source_sku == target_sku:
                            continue
                        user_transition_counts[user_id][source_sku][target_sku] += 1
                        global_transition_counts[source_sku][target_sku] += 1

        for user_id, counter in user_sku_counts.items():
            model.user_affinity[user_id] = _normalize_counter(counter, limit=200)

        for user_id, source_map in user_transition_counts.items():
            normalized_source_map: Dict[str, List[Tuple[str, float]]] = {}
            for source_sku, counter in source_map.items():
                normalized_source_map[source_sku] = _normalize_counter(counter, limit=100)
            model.user_next[user_id] = normalized_source_map

        for source_sku, counter in global_transition_counts.items():
            model.global_next[source_sku] = _normalize_counter(counter, limit=100)

        model.global_popular = [sku for sku, _ in global_sku_counts.most_common(500)]
        return model

    def recommend(
        self,
        *,
        user_id: Optional[str],
        source_sku: Optional[str],
        limit: int,
        exclude_skus: Optional[Iterable[str]] = None,
    ) -> List[Tuple[str, float]]:
        excluded = set(exclude_skus or [])
        scores: DefaultDict[str, float] = defaultdict(float)

        if user_id and user_id in self.user_affinity:
            for sku_id, score in self.user_affinity[user_id][: limit * 8]:
                if sku_id in excluded:
                    continue
                scores[sku_id] += 0.55 * score

        resolved_source = source_sku
        if not resolved_source and user_id:
            resolved_source = self.user_last_sku.get(user_id)

        if resolved_source:
            if user_id and user_id in self.user_next:
                for sku_id, score in self.user_next[user_id].get(resolved_source, [])[: limit * 6]:
                    if sku_id in excluded:
                        continue
                    scores[sku_id] += 0.30 * score

            for sku_id, score in self.global_next.get(resolved_source, [])[: limit * 6]:
                if sku_id in excluded:
                    continue
                scores[sku_id] += 0.20 * score

        for rank, sku_id in enumerate(self.global_popular[: limit * 8]):
            if sku_id in excluded:
                continue
            prior = max(0.0, 1.0 - (rank / max(1, limit * 8)))
            scores[sku_id] += 0.10 * prior

        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        return [(sku_id, min(1.0, score)) for sku_id, score in ranked[:limit]]

    def status(self) -> Dict[str, object]:
        return {
            "source": self.source_name,
            "row_count": self.row_count,
            "trained_at": self.trained_at.isoformat(),
            "users": len(self.user_affinity),
            "source_skus_with_transition": len(self.global_next),
        }


class BigQueryPurchaseHistoryLoader:
    """Loads order history from BigQuery and builds PurchaseHistoryModel."""

    _IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
    _TABLE_RE = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+$")

    def __init__(
        self,
        *,
        project: Optional[str],
        table: str,
        user_id_column: str,
        order_id_column: str,
        sku_id_column: str,
        order_time_column: Optional[str],
        qty_column: Optional[str],
        lookback_days: int,
        max_rows: int,
        location: Optional[str] = None,
    ) -> None:
        self.project = project
        self.table = self._sanitize_table_reference(table)
        self.user_id_column = self._sanitize_identifier(user_id_column, "user_id")
        self.order_id_column = self._sanitize_identifier(order_id_column, "order_id")
        self.sku_id_column = self._sanitize_identifier(sku_id_column, "sku_id")
        self.order_time_column = self._sanitize_optional_identifier(order_time_column)
        self.qty_column = self._sanitize_optional_identifier(qty_column)
        self.lookback_days = max(1, lookback_days)
        self.max_rows = max(1000, max_rows)
        self.location = location

    @classmethod
    def _sanitize_identifier(cls, value: str, fallback: str) -> str:
        if not value:
            return fallback
        candidate = value.strip()
        if cls._IDENTIFIER_RE.match(candidate):
            return candidate
        return fallback

    @classmethod
    def _sanitize_optional_identifier(cls, value: Optional[str]) -> Optional[str]:
        if not value:
            return None
        candidate = value.strip()
        if cls._IDENTIFIER_RE.match(candidate):
            return candidate
        return None

    @classmethod
    def _sanitize_table_reference(cls, value: str) -> str:
        candidate = (value or "").strip().replace("`", "")
        if not candidate:
            raise ValueError("BigQuery table reference is required")
        if not cls._TABLE_RE.match(candidate):
            raise ValueError("BigQuery table must follow project.dataset.table")
        return candidate

    def config(self) -> Dict[str, object]:
        return {
            "project": self.project,
            "table": self.table,
            "user_id_column": self.user_id_column,
            "order_id_column": self.order_id_column,
            "sku_id_column": self.sku_id_column,
            "order_time_column": self.order_time_column,
            "qty_column": self.qty_column,
            "lookback_days": self.lookback_days,
            "max_rows": self.max_rows,
            "location": self.location,
        }

    def _query_sql(self) -> str:
        qty_expr = f"COALESCE(CAST({self.qty_column} AS INT64), 1)" if self.qty_column else "1"
        time_expr = f"CAST({self.order_time_column} AS TIMESTAMP) AS order_time" if self.order_time_column else "NULL AS order_time"
        time_filter = (
            f"AND CAST({self.order_time_column} AS TIMESTAMP) >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL {self.lookback_days} DAY)"
            if self.order_time_column
            else ""
        )

        return f"""
        SELECT
          CAST({self.user_id_column} AS STRING) AS user_id,
          CAST({self.order_id_column} AS STRING) AS order_id,
          CAST({self.sku_id_column} AS STRING) AS sku_id,
          {time_expr},
          {qty_expr} AS qty
        FROM `{self.table}`
        WHERE {self.user_id_column} IS NOT NULL
          AND {self.order_id_column} IS NOT NULL
          AND {self.sku_id_column} IS NOT NULL
          {time_filter}
        LIMIT {self.max_rows}
        """

    def load(self) -> PurchaseHistoryModel:
        try:
            from google.cloud import bigquery
        except ImportError as exc:
            raise RuntimeError("google-cloud-bigquery is not installed") from exc

        client = bigquery.Client(project=self.project, location=self.location or None)
        query_job = client.query(self._query_sql())

        rows: List[OrderLineRecord] = []

        def value_from_row(row_obj: object, field: str) -> object:
            try:
                return row_obj.get(field)  # type: ignore[attr-defined]
            except AttributeError:
                pass
            try:
                return row_obj[field]  # type: ignore[index]
            except Exception:
                return None

        for row in query_job.result():
            user_id = str(value_from_row(row, "user_id") or "").strip()
            order_id = str(value_from_row(row, "order_id") or "").strip()
            sku_id = str(value_from_row(row, "sku_id") or "").strip()
            qty_raw = value_from_row(row, "qty")

            try:
                qty = int(qty_raw or 1)
            except (TypeError, ValueError):
                qty = 1

            rows.append(
                OrderLineRecord(
                    user_id=user_id,
                    order_id=order_id,
                    sku_id=sku_id,
                    order_time=_safe_iso_to_datetime(value_from_row(row, "order_time")),
                    qty=max(1, qty),
                )
            )

        LOGGER.info("loaded %s order_line rows from BigQuery table %s", len(rows), self.table)
        return PurchaseHistoryModel.build(rows, source_name=f"bigquery:{self.table}")

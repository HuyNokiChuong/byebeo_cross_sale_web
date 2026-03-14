from __future__ import annotations

from datetime import datetime, timezone

from app.repositories.purchase_history import OrderLineRecord, PurchaseHistoryModel


def _row(user_id: str, order_id: str, sku_id: str, day: int, qty: int = 1) -> OrderLineRecord:
    return OrderLineRecord(
        user_id=user_id,
        order_id=order_id,
        sku_id=sku_id,
        qty=qty,
        order_time=datetime(2026, 1, day, tzinfo=timezone.utc),
    )


def test_purchase_history_model_prefers_user_next_sku() -> None:
    rows = [
        _row("u1", "o1", "sku_a", 1),
        _row("u1", "o2", "sku_b", 2),
        _row("u1", "o3", "sku_c", 3),
        _row("u2", "o4", "sku_a", 1),
        _row("u2", "o5", "sku_b", 2),
        _row("u2", "o6", "sku_d", 3),
    ]
    model = PurchaseHistoryModel.build(rows, source_name="test")

    recs = model.recommend(user_id="u1", source_sku="sku_a", limit=5)
    assert len(recs) >= 1
    assert recs[0][0] == "sku_b"


def test_purchase_history_model_guest_fallback_to_popular() -> None:
    rows = [
        _row("u1", "o1", "sku_x", 1, qty=3),
        _row("u1", "o2", "sku_y", 2, qty=1),
        _row("u2", "o3", "sku_x", 3, qty=2),
    ]
    model = PurchaseHistoryModel.build(rows, source_name="test")

    recs = model.recommend(user_id=None, source_sku=None, limit=3)
    assert len(recs) >= 1
    assert recs[0][0] == "sku_x"


def test_purchase_history_status_has_metadata() -> None:
    model = PurchaseHistoryModel.empty("empty")
    status = model.status()
    assert status["source"] == "empty"
    assert "trained_at" in status
    assert status["row_count"] == 0

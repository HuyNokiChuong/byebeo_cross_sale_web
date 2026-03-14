from app.models import Candidate, CatalogItem, UserFeatures
from app.services.ranker import rank_candidates


def test_ranker_weight_formula_single_candidate() -> None:
    catalog = {
        "sku": CatalogItem("sku", "cat", "brand", 100.0),
    }
    candidate = Candidate(
        sku_id="sku",
        strategy="personalized",
        embedding_score=1.0,
        co_buy_score=0.5,
        session_intent=0.2,
        business_priority=0.3,
    )

    ranked = rank_candidates(
        [candidate],
        catalog,
        strategy="personalized",
        domain="consumer",
        user_features=UserFeatures(identity_key="guest:d1"),
        limit=5,
    )

    assert len(ranked) == 1
    _, score = ranked[0]
    assert round(score, 6) == round(0.45 + 0.125 + 0.03 + 0.03, 6)


def test_ranker_filters_out_stock_and_blacklisted() -> None:
    catalog = {
        "ok": CatalogItem("ok", "cat", "b1", 100.0, in_stock=True, blacklisted=False),
        "oos": CatalogItem("oos", "cat", "b2", 100.0, in_stock=False),
        "blk": CatalogItem("blk", "cat", "b3", 100.0, blacklisted=True),
    }
    candidates = [
        Candidate("ok", "cross_sell", embedding_score=0.9),
        Candidate("oos", "cross_sell", embedding_score=0.9),
        Candidate("blk", "cross_sell", embedding_score=0.9),
    ]

    ranked = rank_candidates(
        candidates,
        catalog,
        strategy="cross_sell",
        domain="consumer",
        user_features=UserFeatures(identity_key="guest:d1"),
        limit=5,
    )

    assert [candidate.sku_id for candidate, _ in ranked] == ["ok"]


def test_ranker_enforces_upsell_band() -> None:
    catalog = {
        "low": CatalogItem("low", "cat", "b1", 105.0),
        "in": CatalogItem("in", "cat", "b2", 120.0),
        "high": CatalogItem("high", "cat", "b3", 145.0),
    }
    candidates = [
        Candidate("low", "upsell", embedding_score=0.9),
        Candidate("in", "upsell", embedding_score=0.8),
        Candidate("high", "upsell", embedding_score=0.7),
    ]

    ranked = rank_candidates(
        candidates,
        catalog,
        strategy="upsell",
        domain="consumer",
        user_features=UserFeatures(identity_key="guest:d1"),
        source_price=100.0,
        limit=5,
    )

    assert [candidate.sku_id for candidate, _ in ranked] == ["in"]


def test_ranker_cosmetics_ingredient_conflict() -> None:
    catalog = {
        "source": CatalogItem("source", "skincare", "b1", 200.0, tags=["retinol"]),
        "conflict": CatalogItem("conflict", "skincare", "b2", 180.0, tags=["aha"]),
        "safe": CatalogItem("safe", "skincare", "b3", 170.0, tags=["barrier"]),
    }
    candidates = [
        Candidate("conflict", "cross_sell", embedding_score=0.95),
        Candidate("safe", "cross_sell", embedding_score=0.9),
    ]

    ranked = rank_candidates(
        candidates,
        catalog,
        strategy="cross_sell",
        domain="cosmetics",
        user_features=UserFeatures(identity_key="guest:d1"),
        source_sku="source",
        limit=5,
    )

    assert [candidate.sku_id for candidate, _ in ranked] == ["safe"]


def test_ranker_limits_consecutive_same_brand() -> None:
    catalog = {
        "a1": CatalogItem("a1", "c1", "brandA", 120.0),
        "a2": CatalogItem("a2", "c2", "brandA", 121.0),
        "a3": CatalogItem("a3", "c3", "brandA", 122.0),
        "b1": CatalogItem("b1", "c4", "brandB", 130.0),
    }
    candidates = [
        Candidate("a1", "cross_sell", embedding_score=0.95),
        Candidate("a2", "cross_sell", embedding_score=0.93),
        Candidate("a3", "cross_sell", embedding_score=0.91),
        Candidate("b1", "cross_sell", embedding_score=0.89),
    ]

    ranked = rank_candidates(
        candidates,
        catalog,
        strategy="cross_sell",
        domain="consumer",
        user_features=UserFeatures(identity_key="guest:d1"),
        limit=10,
    )

    brands = [catalog[candidate.sku_id].brand for candidate, _ in ranked]
    for index in range(len(brands) - 2):
        assert not (brands[index] == brands[index + 1] == brands[index + 2])

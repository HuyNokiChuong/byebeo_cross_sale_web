"""Candidate scoring and hard-constraint enforcement."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Tuple

from app.config import (
    MAX_CONSECUTIVE_BRAND,
    RANKER_WEIGHTS,
    UPSELL_MAX_BAND,
    UPSELL_MIN_BAND,
)
from app.domain_rules.packs import apply_domain_rule_pack
from app.models import Candidate, CatalogItem, UserFeatures


def _within_upsell_band(candidate_price: float, source_price: float) -> bool:
    lower = source_price * (1 + UPSELL_MIN_BAND)
    upper = source_price * (1 + UPSELL_MAX_BAND)
    return lower <= candidate_price <= upper


def _raw_score(candidate: Candidate) -> float:
    return (
        RANKER_WEIGHTS["embedding_score"] * candidate.embedding_score
        + RANKER_WEIGHTS["co_buy_score"] * candidate.co_buy_score
        + RANKER_WEIGHTS["session_intent"] * candidate.session_intent
        + RANKER_WEIGHTS["business_priority"] * candidate.business_priority
        + RANKER_WEIGHTS["diversity_penalty"] * candidate.diversity_penalty
    )


def _apply_diversity_penalty(candidates: Iterable[Candidate], catalog_by_sku: Dict[str, CatalogItem]) -> None:
    category_counts = defaultdict(int)
    for candidate in candidates:
        item = catalog_by_sku[candidate.sku_id]
        count = category_counts[item.category_id]
        if count == 0:
            candidate.diversity_penalty = 0.0
        elif count == 1:
            candidate.diversity_penalty = -0.2
        else:
            candidate.diversity_penalty = -0.4
        category_counts[item.category_id] += 1


def rank_candidates(
    candidates: List[Candidate],
    catalog_by_sku: Dict[str, CatalogItem],
    strategy: str,
    domain: str,
    user_features: UserFeatures,
    source_sku: Optional[str] = None,
    source_price: Optional[float] = None,
    limit: int = 12,
) -> List[Tuple[Candidate, float]]:
    """Apply constraints and compute final ranking scores."""
    valid: List[Candidate] = []
    source_item = catalog_by_sku.get(source_sku) if source_sku else None

    for candidate in candidates:
        item = catalog_by_sku.get(candidate.sku_id)
        if item is None:
            continue
        if not item.in_stock:
            continue
        if item.blacklisted or item.legal_blocked:
            continue

        if strategy == "upsell" and source_price is not None:
            if not _within_upsell_band(item.price, source_price):
                continue
            candidate.reason_codes.append("upsell_margin")

        domain_result = apply_domain_rule_pack(candidate, item, user_features, source_item, domain)
        if not domain_result.keep:
            continue
        candidate.reason_codes.extend(domain_result.reason_codes)
        candidate.business_priority += domain_result.business_priority_delta

        valid.append(candidate)

    if not valid:
        return []

    _apply_diversity_penalty(valid, catalog_by_sku)
    scored = sorted(((candidate, _raw_score(candidate)) for candidate in valid), key=lambda pair: pair[1], reverse=True)

    # Enforce max two consecutive items from the same brand.
    final_ranked: List[Tuple[Candidate, float]] = []
    consecutive_brand: Optional[str] = None
    consecutive_count = 0
    overflow: List[Tuple[Candidate, float]] = []

    for candidate, score in scored:
        brand = catalog_by_sku[candidate.sku_id].brand
        if brand == consecutive_brand:
            if consecutive_count < MAX_CONSECUTIVE_BRAND:
                final_ranked.append((candidate, score))
                consecutive_count += 1
            else:
                overflow.append((candidate, score))
        else:
            final_ranked.append((candidate, score))
            consecutive_brand = brand
            consecutive_count = 1

    for candidate, score in overflow:
        if len(final_ranked) >= limit:
            break
        final_ranked.append((candidate, score))

    return final_ranked[:limit]

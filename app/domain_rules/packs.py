"""Rule packs for cosmetics and outfit domains."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Set, Tuple

from app.models import Candidate, CatalogItem, UserFeatures


@dataclass(frozen=True)
class DomainRuleResult:
    keep: bool
    reason_codes: List[str]
    business_priority_delta: float = 0.0


INGREDIENT_CONFLICTS: Set[Tuple[str, str]] = {
    ("retinol", "aha"),
    ("retinol", "bha"),
    ("retinol", "benzoyl_peroxide"),
    ("vitamin_c", "aha"),
}


def _has_conflict(source_tags: Iterable[str], candidate_tags: Iterable[str]) -> bool:
    source = {tag.lower() for tag in source_tags}
    target = {tag.lower() for tag in candidate_tags}
    for left, right in INGREDIENT_CONFLICTS:
        if (left in source and right in target) or (right in source and left in target):
            return True
    return False


def apply_cosmetics_rules(
    candidate: Candidate,
    catalog_item: CatalogItem,
    user_features: UserFeatures,
    source_item: Optional[CatalogItem],
) -> DomainRuleResult:
    reason_codes: List[str] = []
    delta = 0.0

    if user_features.skin_type and user_features.skin_type not in catalog_item.tags:
        # Keep the item but lower priority if it does not match skin profile.
        delta -= 0.1
        reason_codes.append("skin_type_mismatch")

    concern_matches = set(user_features.concerns).intersection(set(catalog_item.tags))
    if concern_matches:
        delta += 0.15
        reason_codes.append("concern_match")

    if source_item and _has_conflict(source_item.tags, catalog_item.tags):
        return DomainRuleResult(keep=False, reason_codes=["ingredient_conflict"])

    return DomainRuleResult(keep=True, reason_codes=reason_codes, business_priority_delta=delta)


def apply_outfit_rules(
    candidate: Candidate,
    catalog_item: CatalogItem,
    user_features: UserFeatures,
    source_item: Optional[CatalogItem],
) -> DomainRuleResult:
    reason_codes: List[str] = []
    delta = 0.0

    if user_features.style_profile and user_features.style_profile in catalog_item.tags:
        delta += 0.2
        reason_codes.append("style_match")

    if source_item and source_item.category_id != catalog_item.category_id:
        # Encourage outfit set completeness by giving accessory/outerwear mix a slight boost.
        delta += 0.1
        reason_codes.append("set_completion")

    return DomainRuleResult(keep=True, reason_codes=reason_codes, business_priority_delta=delta)


def apply_domain_rule_pack(
    candidate: Candidate,
    catalog_item: CatalogItem,
    user_features: UserFeatures,
    source_item: Optional[CatalogItem],
    domain: str,
) -> DomainRuleResult:
    normalized_domain = domain.lower().strip()
    if normalized_domain == "cosmetics":
        return apply_cosmetics_rules(candidate, catalog_item, user_features, source_item)
    if normalized_domain == "outfit":
        return apply_outfit_rules(candidate, catalog_item, user_features, source_item)
    return DomainRuleResult(keep=True, reason_codes=[])

"""Internal domain models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class CatalogItem:
    sku_id: str
    category_id: str
    brand: str
    price: float
    currency: str = "VND"
    in_stock: bool = True
    blacklisted: bool = False
    legal_blocked: bool = False
    tags: List[str] = field(default_factory=list)


@dataclass
class Candidate:
    sku_id: str
    strategy: str
    embedding_score: float = 0.0
    co_buy_score: float = 0.0
    session_intent: float = 0.0
    business_priority: float = 0.0
    diversity_penalty: float = 0.0
    reason_codes: List[str] = field(default_factory=list)


@dataclass
class UserFeatures:
    identity_key: str
    segment: str = "general"
    embedding: List[float] = field(default_factory=list)
    skin_type: Optional[str] = None
    concerns: List[str] = field(default_factory=list)
    style_profile: Optional[str] = None
    updated_at: Optional[datetime] = None


@dataclass
class SessionSignal:
    sku_id: str
    view_count_15m: int = 0
    add_to_cart_count_15m: int = 0
    purchase_intent_score: float = 0.0


@dataclass
class ModelRegistryEntry:
    model_version: str
    ranker_version: str
    artifact_uri: str
    created_at: datetime
    metadata: Dict[str, str] = field(default_factory=dict)

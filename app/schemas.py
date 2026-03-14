"""API schemas for requests and responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.config import MAX_RESULTS


class Channel(str, Enum):
    WEB = "web"
    APP = "app"


class Placement(str, Enum):
    HOME = "home"
    PLP = "plp"
    PDP = "pdp"
    CART = "cart"
    CHECKOUT = "checkout"
    POST_PURCHASE = "post_purchase"


class Strategy(str, Enum):
    PERSONALIZED = "personalized"
    SIMILAR = "similar"
    CROSS_SELL = "cross_sell"
    UPSELL = "upsell"


class EventType(str, Enum):
    IMPRESSION = "impression"
    CLICK = "click"
    ADD_TO_CART = "add_to_cart"
    PURCHASE = "purchase"


class PriceBand(str, Enum):
    LOW = "low"
    MID = "mid"
    HIGH = "high"


class UserRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: Optional[str] = None
    device_id: str = Field(..., min_length=1, max_length=256)


class CartItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: str
    qty: int = Field(..., ge=1)
    price: float = Field(..., gt=0)


class RecommendationContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: Optional[str] = None
    category_id: Optional[str] = None
    cart_items: List[CartItem] = Field(default_factory=list)
    price_band: Optional[PriceBand] = None


class RecommendationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: UUID
    timestamp: datetime
    channel: Channel
    placement: Placement
    strategy: Strategy
    user: UserRef
    context: RecommendationContext
    limit: int = Field(default=12, ge=1, le=MAX_RESULTS)


class RecommendationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku_id: str
    score: float
    reason_codes: List[str]
    strategy: Strategy
    price: float
    currency: str


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: UUID
    model_version: str
    ranker_version: str
    items: List[RecommendationItem]
    tracking_token: str
    ttl_seconds: int
    experiment_bucket: str


class EventRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    event_time: datetime
    event_type: EventType
    user: UserRef
    placement: Placement
    request_id: Optional[UUID] = None
    tracking_token: Optional[str] = None
    sku_id: str
    order_id: Optional[str] = None
    qty: int = Field(..., ge=1)
    price: float = Field(..., gt=0)

    @field_validator("tracking_token")
    @classmethod
    def validate_link_fields(cls, value: Optional[str], info):
        # For attribution, at least one of request_id or tracking_token should exist.
        request_id = info.data.get("request_id")
        if not value and request_id is None:
            raise ValueError("Either request_id or tracking_token must be provided")
        return value


class EventAck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = "ok"
    ingested_at: datetime


class BigQuerySetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool = True
    project: Optional[str] = None
    table: str = Field(..., min_length=5, max_length=256)
    user_id_column: str = Field(default="user_id", min_length=1, max_length=128)
    order_id_column: str = Field(default="order_id", min_length=1, max_length=128)
    sku_id_column: str = Field(default="sku_id", min_length=1, max_length=128)
    order_time_column: Optional[str] = Field(default="order_time", min_length=1, max_length=128)
    qty_column: Optional[str] = Field(default="qty", min_length=1, max_length=128)
    lookback_days: int = Field(default=365, ge=1, le=3650)
    max_rows: int = Field(default=1000000, ge=1000, le=50000000)
    location: Optional[str] = Field(default=None, max_length=64)
    auto_reload: bool = True


class BigQuerySetupResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connected: bool
    loaded: bool
    backend: str
    message: str
    config: Optional[dict] = None
    status: dict

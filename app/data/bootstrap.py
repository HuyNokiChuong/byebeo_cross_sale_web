"""Seed data used by local adapters and tests."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Tuple

from app.models import CatalogItem, ModelRegistryEntry, UserFeatures


def build_catalog() -> Dict[str, CatalogItem]:
    return {
        # Cosmetics
        "sku_cleanser_01": CatalogItem("sku_cleanser_01", "skincare", "AquaLab", 120000, tags=["oily", "acne", "gentle"]),
        "sku_toner_01": CatalogItem("sku_toner_01", "skincare", "AquaLab", 90000, tags=["oily", "pore", "soothing"]),
        "sku_essence_01": CatalogItem("sku_essence_01", "skincare", "AquaLab", 150000, tags=["oily", "hydrating", "barrier"]),
        "sku_serum_vitc": CatalogItem("sku_serum_vitc", "skincare", "DermaOne", 250000, tags=["vitamin_c", "brightening", "dry"]),
        "sku_serum_retinol": CatalogItem("sku_serum_retinol", "skincare", "DermaOne", 320000, tags=["retinol", "anti_aging", "dry"]),
        "sku_exfol_aha": CatalogItem("sku_exfol_aha", "skincare", "SkinDeep", 280000, tags=["aha", "texture", "oily"]),
        "sku_moist_01": CatalogItem("sku_moist_01", "skincare", "PureSkin", 180000, tags=["dry", "sensitive", "barrier"]),
        "sku_sunscreen_01": CatalogItem("sku_sunscreen_01", "suncare", "PureSkin", 220000, tags=["daily", "sensitive", "acne"]),
        # Outfit
        "sku_tee_01": CatalogItem("sku_tee_01", "top", "UrbanFit", 190000, tags=["casual", "summer"]),
        "sku_jeans_01": CatalogItem("sku_jeans_01", "bottom", "UrbanFit", 450000, tags=["casual", "all_season"]),
        "sku_jacket_01": CatalogItem("sku_jacket_01", "outerwear", "Nordic", 620000, tags=["street", "winter"]),
        "sku_sneaker_01": CatalogItem("sku_sneaker_01", "shoes", "Stride", 700000, tags=["casual", "street"]),
        "sku_bag_01": CatalogItem("sku_bag_01", "accessories", "CarryCo", 380000, tags=["casual", "utility"]),
        # Consumer goods generic
        "sku_snack_01": CatalogItem("sku_snack_01", "fmcg", "DailyJoy", 45000, tags=["snack"]),
        "sku_drink_01": CatalogItem("sku_drink_01", "fmcg", "DailyJoy", 30000, tags=["drink"]),
        "sku_bundle_household": CatalogItem("sku_bundle_household", "fmcg", "HomeMate", 160000, tags=["household", "bundle"]),
    }


def build_user_features() -> Dict[str, UserFeatures]:
    return {
        "user:u1|device:d1": UserFeatures(
            identity_key="user:u1|device:d1",
            segment="skincare_frequent",
            embedding=[0.9, 0.2, 0.1],
            skin_type="oily",
            concerns=["acne", "pore"],
            updated_at=datetime.now(timezone.utc),
        ),
        "guest:d2": UserFeatures(
            identity_key="guest:d2",
            segment="fashion_guest",
            embedding=[0.1, 0.9, 0.4],
            style_profile="casual",
            updated_at=datetime.now(timezone.utc),
        ),
    }


def build_item_embeddings() -> Dict[str, List[float]]:
    return {
        "sku_cleanser_01": [0.88, 0.18, 0.08],
        "sku_toner_01": [0.84, 0.22, 0.10],
        "sku_essence_01": [0.86, 0.19, 0.14],
        "sku_serum_vitc": [0.70, 0.30, 0.20],
        "sku_serum_retinol": [0.74, 0.25, 0.18],
        "sku_exfol_aha": [0.72, 0.19, 0.15],
        "sku_moist_01": [0.65, 0.10, 0.30],
        "sku_sunscreen_01": [0.76, 0.21, 0.24],
        "sku_tee_01": [0.10, 0.86, 0.38],
        "sku_jeans_01": [0.12, 0.81, 0.35],
        "sku_jacket_01": [0.05, 0.79, 0.60],
        "sku_sneaker_01": [0.08, 0.83, 0.44],
        "sku_bag_01": [0.11, 0.76, 0.41],
        "sku_snack_01": [0.34, 0.20, 0.05],
        "sku_drink_01": [0.32, 0.18, 0.08],
        "sku_bundle_household": [0.20, 0.14, 0.12],
    }


def build_co_buy() -> Dict[str, List[Tuple[str, float]]]:
    return {
        "sku_cleanser_01": [
            ("sku_toner_01", 0.95),
            ("sku_essence_01", 0.91),
            ("sku_sunscreen_01", 0.88),
            ("sku_serum_vitc", 0.84),
            ("sku_moist_01", 0.80),
            ("sku_serum_retinol", 0.72),
        ],
        "sku_tee_01": [
            ("sku_jeans_01", 0.92),
            ("sku_sneaker_01", 0.91),
            ("sku_bag_01", 0.82),
            ("sku_jacket_01", 0.70),
        ],
        "sku_snack_01": [
            ("sku_drink_01", 0.89),
            ("sku_bundle_household", 0.65),
        ],
    }


def build_popularity() -> Dict[str, List[str]]:
    return {
        "general": ["sku_sunscreen_01", "sku_toner_01", "sku_essence_01", "sku_jeans_01", "sku_sneaker_01"],
        "skincare_frequent": ["sku_toner_01", "sku_essence_01", "sku_sunscreen_01", "sku_serum_vitc"],
        "fashion_guest": ["sku_jeans_01", "sku_sneaker_01", "sku_bag_01", "sku_jacket_01"],
    }


def build_model_registry() -> Dict[str, ModelRegistryEntry]:
    now = datetime.now(timezone.utc)
    return {
        "rec-hybrid-v1.0.0": ModelRegistryEntry(
            model_version="rec-hybrid-v1.0.0",
            ranker_version="ranker-v1.0.0",
            artifact_uri="gs://ml-models/rec-hybrid/v1/model.bin",
            created_at=now,
            metadata={"framework": "embedding+rules", "owner": "ml-platform"},
        )
    }


def build_realtime_counters() -> Dict[str, Dict[str, float]]:
    return defaultdict(lambda: {"view_count_15m": 0.0, "add_to_cart_count_15m": 0.0, "purchase_intent": 0.0})

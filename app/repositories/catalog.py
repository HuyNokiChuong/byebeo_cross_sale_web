"""Catalog repository."""

from __future__ import annotations

from typing import Dict, List, Optional

from app.data.bootstrap import build_catalog
from app.models import CatalogItem


class CatalogRepository:
    def __init__(self) -> None:
        self._catalog: Dict[str, CatalogItem] = build_catalog()

    def get(self, sku_id: str) -> Optional[CatalogItem]:
        return self._catalog.get(sku_id)

    def all_items(self) -> Dict[str, CatalogItem]:
        return self._catalog

    def list_by_category(self, category_id: str) -> List[CatalogItem]:
        return [item for item in self._catalog.values() if item.category_id == category_id]

    def list_available_skus(self) -> List[str]:
        return [sku for sku, item in self._catalog.items() if item.in_stock and not item.blacklisted and not item.legal_blocked]

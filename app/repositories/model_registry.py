"""Model registry repository."""

from __future__ import annotations

from typing import Dict, Optional

from app.data.bootstrap import build_model_registry
from app.models import ModelRegistryEntry


class ModelRegistryRepository:
    def __init__(self) -> None:
        self._entries: Dict[str, ModelRegistryEntry] = build_model_registry()

    def get(self, model_version: str) -> Optional[ModelRegistryEntry]:
        return self._entries.get(model_version)

    def latest(self) -> ModelRegistryEntry:
        # Local fixture only stores one explicit model version.
        return next(iter(self._entries.values()))

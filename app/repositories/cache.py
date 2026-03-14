"""Minimal Redis-like cache abstraction."""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple


class RedisUnavailableError(RuntimeError):
    """Raised when cache is unavailable."""


class RedisLikeCache:
    def __init__(self) -> None:
        self._store: Dict[str, Tuple[Any, int]] = {}
        self.available = True

    def get(self, key: str) -> Optional[Any]:
        if not self.available:
            raise RedisUnavailableError("redis unavailable")
        value_ttl = self._store.get(key)
        if value_ttl is None:
            return None
        return value_ttl[0]

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        if not self.available:
            raise RedisUnavailableError("redis unavailable")
        self._store[key] = (value, ttl_seconds)

    def clear(self) -> None:
        self._store.clear()

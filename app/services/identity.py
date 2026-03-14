"""Identity helpers for web/app users."""

from __future__ import annotations

from typing import Optional


def build_identity_key(user_id: Optional[str], device_id: str) -> str:
    """Create a stable identity key supporting user and guest traffic."""
    normalized_device = device_id.strip()
    if user_id:
        return f"user:{user_id.strip()}|device:{normalized_device}"
    return f"guest:{normalized_device}"

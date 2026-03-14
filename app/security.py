"""Security helpers for internal endpoints."""

from __future__ import annotations

import os
from typing import Optional

from fastapi import Header, HTTPException, status


async def verify_internal_api_key(x_internal_key: Optional[str] = Header(default=None)) -> None:
    """Protect internal routes when INTERNAL_API_KEY is configured."""
    expected = os.getenv("INTERNAL_API_KEY")
    if not expected:
        return
    if x_internal_key != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid internal api key")

"""Experiment bucket assignment."""

from __future__ import annotations

import hashlib


def assign_bucket(identity_key: str, experiment_name: str = "recommendation_v1") -> str:
    """Assign stable A/B bucket using a deterministic hash."""
    payload = f"{experiment_name}:{identity_key}".encode("utf-8")
    digest = hashlib.sha256(payload).hexdigest()
    bucket_value = int(digest[:8], 16) % 100

    if bucket_value < 10:
        return "treatment_10"
    if bucket_value < 50:
        return "treatment_50"
    return "control"

"""Batch and near-real-time job definitions for BigQuery pipelines."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List


@dataclass(frozen=True)
class PipelineJob:
    name: str
    schedule: str
    sql_path: Path
    mode: str


def build_jobs(root: Path) -> List[PipelineJob]:
    pipelines_dir = root / "sql" / "pipelines"
    return [
        PipelineJob(
            name="events_dedup_15m",
            schedule="every 15 minutes",
            sql_path=pipelines_dir / "events_dedup_15m.sql",
            mode="incremental",
        ),
        PipelineJob(
            name="user_features_rt_15m",
            schedule="every 15 minutes",
            sql_path=pipelines_dir / "user_features_rt_15m.sql",
            mode="incremental",
        ),
        PipelineJob(
            name="item_co_buy_daily",
            schedule="daily",
            sql_path=pipelines_dir / "item_co_buy_daily.sql",
            mode="batch",
        ),
        PipelineJob(
            name="user_features_daily",
            schedule="daily",
            sql_path=pipelines_dir / "user_features_daily.sql",
            mode="batch",
        ),
        PipelineJob(
            name="recommendation_kpi_daily",
            schedule="daily",
            sql_path=pipelines_dir / "recommendation_kpi_daily.sql",
            mode="batch",
        ),
    ]

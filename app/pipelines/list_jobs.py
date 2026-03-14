"""Helper script to print pipeline jobs."""

from __future__ import annotations

from pathlib import Path

from app.pipelines.jobs import build_jobs


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    for job in build_jobs(root):
        print(f"{job.name}\t{job.mode}\t{job.schedule}\t{job.sql_path}")

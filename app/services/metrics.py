"""In-memory service metrics for rollout guardrails."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class MetricsStore:
    latencies_ms: List[float] = field(default_factory=list)
    request_count: int = 0
    error_count: int = 0
    route_counts: Dict[str, int] = field(default_factory=dict)

    def record(self, route: str, latency_ms: float, is_error: bool) -> None:
        self.request_count += 1
        self.latencies_ms.append(latency_ms)
        self.route_counts[route] = self.route_counts.get(route, 0) + 1
        if is_error:
            self.error_count += 1

    def snapshot(self) -> Dict[str, object]:
        latencies = sorted(self.latencies_ms)
        p95 = 0.0
        if latencies:
            index = int(0.95 * (len(latencies) - 1))
            p95 = latencies[index]

        error_rate = (self.error_count / self.request_count) if self.request_count else 0.0
        return {
            "request_count": self.request_count,
            "error_count": self.error_count,
            "error_rate": round(error_rate, 6),
            "latency_p95_ms": round(p95, 2),
            "route_counts": dict(self.route_counts),
        }

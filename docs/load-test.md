# Load Test Plan

## Scenario A: Baseline 100 req/s for 30 minutes
- Tool: Locust.
- Mix: 60% `/v1/recommendations`, 40% `/v1/events`.
- Pass criteria:
  - Recommendation API P95 < 200ms.
  - Error rate < 0.5%.

## Scenario B: 3x spike for 5 minutes
- Ramp from baseline to 300 req/s in 60 seconds.
- Hold for 5 minutes.
- Pass criteria:
  - No 5xx burst over 1%.
  - Fallback path still returns recommendation payload.

## Command example
```bash
locust -f tests/load/locustfile.py --host=http://127.0.0.1:8000
```

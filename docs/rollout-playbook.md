# Rollout Playbook

## Stages
1. Shadow mode for 7 days.
2. A/B 10% treatment.
3. Expand to 50% if guardrails pass.
4. Expand to 100% after 14 stable days.

## Guardrails
- CVR drop >2% for 3 consecutive days.
- P95 latency >250ms.
- API error rate >0.5%.
- Coverage <90%.

## Incident response
1. Freeze rollout.
2. Route all traffic to control bucket.
3. Capture logs from recommendation and event services.
4. Backfill and re-run KPI table in BigQuery.

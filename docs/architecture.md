# Architecture Overview

## Request lifecycle
1. Client sends context to `POST /v1/recommendations`.
2. Service builds identity (`user_id + device_id`) and assigns stable experiment bucket.
3. Candidate pool is generated from:
   - purchase-history next-SKU model (BigQuery `order_line`),
   - embedding similarity,
   - co-buy pairs,
   - popularity fallback.
4. Ranker applies hard constraints and weighted scoring.
5. Response is returned with model metadata and `tracking_token`.
6. Client emits impression/click/add_to_cart/purchase to `POST /v1/events`.
7. Event ingestion updates near-real-time counters for session intent.

## Components in this repository
- `app/main.py`: FastAPI app + endpoints.
- `app/services/recommendation_service.py`: orchestration.
- `app/services/ranker.py`: rule enforcement and scoring.
- `app/domain_rules/packs.py`: cosmetics/outfit packs.
- `app/repositories/feature_store.py`: Redis fallback logic and feature snapshots.
- `app/repositories/purchase_history.py`: BigQuery loader + next-SKU history model.
- `app/services/metrics.py`: in-memory latency/error guardrail counters.
- `app/security.py`: optional API-key enforcement for internal routes.
- `sql/contracts/*`: BigQuery contract DDL.
- `sql/pipelines/*`: batch and 15-minute feature jobs.

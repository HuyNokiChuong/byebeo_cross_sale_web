"""FastAPI entrypoint."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.dependencies import (
    get_cache,
    get_event_service,
    get_feature_store,
    get_metrics_store,
    get_recommendation_service,
)
from app.repositories.purchase_history import BigQueryPurchaseHistoryLoader
from app.security import verify_internal_api_key
from app.schemas import (
    BigQuerySetupRequest,
    BigQuerySetupResponse,
    EventAck,
    EventRequest,
    RecommendationRequest,
    RecommendationResponse,
)
from app.services.event_service import EventService
from app.services.metrics import MetricsStore
from app.services.recommendation_service import RecommendationService

app = FastAPI(title="Personalized Conversion Platform", version="0.1.0")
STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/assets", StaticFiles(directory=str(STATIC_DIR)), name="assets")


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = perf_counter()
    response = await call_next(request)
    elapsed_ms = (perf_counter() - start) * 1000
    metrics = get_metrics_store()
    metrics.record(request.url.path, elapsed_ms, response.status_code >= 500)
    return response


@app.get("/", include_in_schema=False)
def root() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


@app.get("/internal/cache")
def cache_status(_: None = Depends(verify_internal_api_key)) -> dict[str, bool]:
    cache = get_cache()
    return {"redis_available": cache.available}


@app.post("/v1/recommendations", response_model=RecommendationResponse)
def recommendations(
    payload: RecommendationRequest,
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationResponse:
    return service.recommend(payload)


@app.post("/v1/events", response_model=EventAck)
def events(
    payload: EventRequest,
    service: EventService = Depends(get_event_service),
) -> EventAck:
    return service.ingest(payload)


def _setup_response_from_status(status: dict, *, message: str, loaded: bool) -> BigQuerySetupResponse:
    backend = str(status.get("backend", "local"))
    config = status.get("config")
    inner_status = status.get("status") or {}
    return BigQuerySetupResponse(
        connected=backend == "bigquery",
        loaded=loaded,
        backend=backend,
        message=message,
        config=config if isinstance(config, dict) else None,
        status=inner_status if isinstance(inner_status, dict) else {},
    )


@app.get("/v1/setup/bigquery/status", response_model=BigQuerySetupResponse)
def bigquery_setup_status() -> BigQuerySetupResponse:
    feature_store = get_feature_store()
    status = feature_store.purchase_history_status()
    loaded = bool((status.get("status") or {}).get("row_count"))
    message = "BigQuery history model is active" if status.get("backend") == "bigquery" else "Using local fallback model"
    return _setup_response_from_status(status, message=message, loaded=loaded)


@app.post("/v1/setup/bigquery", response_model=BigQuerySetupResponse)
def bigquery_setup(payload: BigQuerySetupRequest) -> BigQuerySetupResponse:
    feature_store = get_feature_store()

    if not payload.enabled:
        status = feature_store.configure_purchase_history_loader(None)
        return _setup_response_from_status(status, message="BigQuery history disabled. Switched to local fallback", loaded=False)

    try:
        loader = BigQueryPurchaseHistoryLoader(
            project=payload.project,
            table=payload.table,
            user_id_column=payload.user_id_column,
            order_id_column=payload.order_id_column,
            sku_id_column=payload.sku_id_column,
            order_time_column=payload.order_time_column,
            qty_column=payload.qty_column,
            lookback_days=payload.lookback_days,
            max_rows=payload.max_rows,
            location=payload.location,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    feature_store.configure_purchase_history_loader(loader, reset_model_if_disabled=False)

    if not payload.auto_reload:
        status = feature_store.purchase_history_status()
        return _setup_response_from_status(status, message="BigQuery config saved. Click reload to fetch order history", loaded=False)

    reload_result = feature_store.reload_purchase_history_model()
    status_payload = feature_store.purchase_history_status()
    loaded = bool(reload_result.get("loaded"))
    message = "BigQuery history model loaded successfully" if loaded else str(reload_result.get("reason", "Failed to load BigQuery model"))
    return _setup_response_from_status(status_payload, message=message, loaded=loaded)


@app.post("/v1/setup/bigquery/reload", response_model=BigQuerySetupResponse)
def bigquery_setup_reload() -> BigQuerySetupResponse:
    feature_store = get_feature_store()
    result = feature_store.reload_purchase_history_model()
    status_payload = feature_store.purchase_history_status()
    loaded = bool(result.get("loaded"))
    message = "BigQuery history model loaded successfully" if loaded else str(result.get("reason", "Failed to load BigQuery model"))
    return _setup_response_from_status(status_payload, message=message, loaded=loaded)


@app.post("/internal/cache/toggle")
def toggle_cache_state(_: None = Depends(verify_internal_api_key)) -> dict[str, bool]:
    cache = get_cache()
    cache.available = not cache.available
    return {"redis_available": cache.available}


@app.get("/internal/availability")
def availability_snapshot(_: None = Depends(verify_internal_api_key)) -> dict[str, object]:
    feature_store = get_feature_store()
    return feature_store.availability_snapshot()


@app.get("/internal/history-model")
def history_model_status(_: None = Depends(verify_internal_api_key)) -> dict[str, object]:
    feature_store = get_feature_store()
    return feature_store.purchase_history_status()


@app.post("/internal/history-model/reload")
def history_model_reload(_: None = Depends(verify_internal_api_key)) -> dict[str, object]:
    feature_store = get_feature_store()
    return feature_store.reload_purchase_history_model()


@app.get("/internal/metrics")
def metrics_snapshot(
    _: None = Depends(verify_internal_api_key),
    metrics_store: MetricsStore = Depends(get_metrics_store),
) -> dict[str, object]:
    return metrics_store.snapshot()

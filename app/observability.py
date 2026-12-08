"""Observabilidade: métricas Prometheus + logs JSON estruturados.

- /metrics expõe métricas no formato Prometheus (tráfego, latência, erros,
  requisições em andamento e consumo de CPU/memória do processo).
- Cada requisição gera uma linha de log em JSON no stdout (coletada pelo Alloy -> Loki).
- Endpoints /chaos/* (desligados por padrão) servem para demonstrar erros e
  lentidão no dashboard durante a apresentação. Ative com ENABLE_CHAOS=true.
"""
import json
import logging
import os
import sys
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

REQUESTS = Counter(
    "http_requests_total",
    "Total de requisições HTTP",
    ["method", "path", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Latência das requisições HTTP em segundos",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Requisições HTTP em andamento",
)

_SKIP_PATHS = {"/metrics"}


class JsonFormatter(logging.Formatter):
    """Formata cada log como uma linha JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        extra = getattr(record, "extra_fields", None)
        if extra:
            payload.update(extra)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def _build_logger() -> logging.Logger:
    log = logging.getLogger("hotel")
    if not log.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        log.addHandler(handler)
        log.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
        log.propagate = False
    return log


logger = _build_logger()


def _route_template(request: Request) -> str:
    """Usa o template da rota (/rooms/{room_id}) para não explodir a cardinalidade."""
    route = request.scope.get("route")
    return getattr(route, "path", None) or "unmatched"


def setup_observability(app: FastAPI) -> None:
    @app.middleware("http")
    async def observe(request: Request, call_next):
        if request.url.path in _SKIP_PATHS:
            return await call_next(request)

        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        status = 500
        IN_PROGRESS.inc()
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["x-request-id"] = request_id
            return response
        except Exception:
            logger.exception(
                "erro não tratado",
                extra={"extra_fields": {"request_id": request_id, "path": request.url.path}},
            )
            raise
        finally:
            duration = time.perf_counter() - start
            path = _route_template(request)
            IN_PROGRESS.dec()
            REQUESTS.labels(request.method, path, str(status)).inc()
            LATENCY.labels(request.method, path).observe(duration)
            level = logging.ERROR if status >= 500 else logging.INFO
            logger.log(
                level,
                "request",
                extra={
                    "extra_fields": {
                        "request_id": request_id,
                        "method": request.method,
                        "path": request.url.path,
                        "route": path,
                        "status": status,
                        "duration_ms": round(duration * 1000, 2),
                    }
                },
            )

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    if os.getenv("ENABLE_CHAOS", "false").lower() == "true":
        logger.warning("ENABLE_CHAOS=true: endpoints /chaos/* habilitados (use só em demonstração)")

        @app.get("/chaos/error", tags=["chaos"])
        def chaos_error():
            raise HTTPException(status_code=500, detail="Erro simulado para demonstração")

        @app.get("/chaos/slow", tags=["chaos"])
        def chaos_slow(seconds: float = 1.0):
            time.sleep(min(max(seconds, 0), 5))
            return {"slept": seconds}

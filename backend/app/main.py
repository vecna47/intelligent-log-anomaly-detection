from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .detector import LogAnomalyDetector, summarize_patterns
from .log_parser import ParsedLog
from .schemas import AlertRecord, LogBatch, LogRecord, Metrics


app = FastAPI(title="Intelligent Log Anomaly Detection API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

detector = LogAnomalyDetector()
logs: list[ParsedLog] = []
alerts: list[dict] = []


def _ingest(lines: list[str]) -> list[ParsedLog]:
    parsed = []
    for line in lines:
        try:
            parsed.append(detector.parser.parse(line))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    started = perf_counter()
    detector.score(parsed)
    elapsed_ms = (perf_counter() - started) * 1000
    per_log_ms = elapsed_ms / max(len(parsed), 1)
    for item in parsed:
        item.processing_ms = per_log_ms
        logs.append(item)
        if item.is_anomaly:
            alerts.append({
                "id": str(uuid4()),
                "log_id": item.id,
                "timestamp": item.timestamp,
                "severity": item.level,
                "message": item.message,
                "template": item.template,
                "anomaly_score": item.anomaly_score,
            })
    del logs[:-5000]
    del alerts[:-1000]
    return parsed


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "detector": "IsolationForest", "logs_loaded": len(logs)}


@app.get("/api/metrics", response_model=Metrics)
def get_metrics() -> Metrics:
    anomaly_count = sum(item.is_anomaly for item in logs)
    return Metrics(
        total_logs=len(logs),
        anomaly_count=anomaly_count,
        anomaly_rate=round(anomaly_count / len(logs), 4) if logs else 0,
        alert_count=len(alerts),
        average_latency_ms=round(sum(item.processing_ms for item in logs) / len(logs), 3) if logs else 0,
        detector="Isolation Forest",
    )


@app.get("/api/logs", response_model=list[LogRecord])
def get_logs(limit: int = Query(default=100, ge=1, le=500)) -> list[dict]:
    return [item.as_dict() for item in reversed(logs[-limit:])]


@app.get("/api/alerts", response_model=list[AlertRecord])
def get_alerts(limit: int = Query(default=50, ge=1, le=500)) -> list[dict]:
    return list(reversed(alerts[-limit:]))


@app.get("/api/patterns")
def get_patterns() -> list[dict]:
    return summarize_patterns(logs)


@app.post("/api/logs", response_model=list[LogRecord], status_code=201)
def ingest_logs(batch: LogBatch) -> list[dict]:
    return [item.as_dict() for item in _ingest(batch.lines)]

from datetime import datetime
from pydantic import BaseModel, Field


class LogBatch(BaseModel):
    lines: list[str] = Field(min_length=1, max_length=1000)


class LogRecord(BaseModel):
    id: str
    timestamp: datetime
    level: str
    message: str
    template: str
    source: str
    anomaly_score: float
    is_anomaly: bool
    processing_ms: float


class AlertRecord(BaseModel):
    id: str
    log_id: str
    timestamp: datetime
    severity: str
    message: str
    template: str
    anomaly_score: float


class Metrics(BaseModel):
    total_logs: int
    anomaly_count: int
    anomaly_rate: float
    alert_count: int
    average_latency_ms: float
    detector: str

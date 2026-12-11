import re
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

try:
    from drain3.template_miner import TemplateMiner
    from drain3.template_miner_config import TemplateMinerConfig
except ImportError:
    TemplateMiner = None
    TemplateMinerConfig = None


TIMESTAMP_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"
)
LEVEL_PATTERN = re.compile(r"\b(TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL|CRITICAL)\b", re.I)
NORMALIZERS = (
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f-]{27,}\b", re.I), "<UUID>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<HEX>"),
    (re.compile(r"\b\d+(?:\.\d+)?\b"), "<NUM>"),
)


@dataclass
class ParsedLog:
    id: str
    timestamp: datetime
    level: str
    message: str
    template: str
    source: str = "application"
    cluster_id: int | None = None
    anomaly_score: float = 0.0
    is_anomaly: bool = False
    processing_ms: float = 0.0

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "level": self.level,
            "message": self.message,
            "template": self.template,
            "source": self.source,
            "anomaly_score": self.anomaly_score,
            "is_anomaly": self.is_anomaly,
            "processing_ms": self.processing_ms,
        }


class LogParser:
    def __init__(self) -> None:
        self._miner = None
        if TemplateMiner is not None and TemplateMinerConfig is not None:
            config = TemplateMinerConfig()
            config.drain_depth = 4
            config.drain_sim_th = 0.4
            self._miner = TemplateMiner(config=config)

    def parse(self, line: str) -> ParsedLog:
        raw = line.strip()
        if not raw:
            raise ValueError("Log lines must not be empty.")

        timestamp = self._parse_timestamp(raw)
        level_match = LEVEL_PATTERN.search(raw)
        level = level_match.group(1).upper() if level_match else "INFO"
        if level == "WARNING":
            level = "WARN"

        message = raw[TIMESTAMP_PATTERN.match(raw).end():].strip() if TIMESTAMP_PATTERN.match(raw) else raw
        template, cluster_id = self._template(message)
        return ParsedLog(
            id=str(uuid4()),
            timestamp=timestamp,
            level=level,
            message=message,
            template=template,
            cluster_id=cluster_id,
        )

    @staticmethod
    def _parse_timestamp(line: str) -> datetime:
        match = TIMESTAMP_PATTERN.match(line)
        if not match:
            return datetime.now(timezone.utc)
        value = match.group("timestamp").replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(value)
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
        except ValueError:
            return datetime.now(timezone.utc)

    def _template(self, message: str) -> tuple[str, int | None]:
        if self._miner is not None:
            result = self._miner.add_log_message(message)
            return result["template_mined"], result.get("cluster_id")

        template = message
        for pattern, replacement in NORMALIZERS:
            template = pattern.sub(replacement, template)
        return re.sub(r"\s+", " ", template).strip(), None

import math
import re

import numpy as np
from sklearn.ensemble import IsolationForest

from .log_parser import LogParser, ParsedLog


NORMAL_EXAMPLES = [
    "INFO request completed successfully in 24 ms",
    "INFO health check passed for service api",
    "INFO cache refreshed with 125 entries",
    "DEBUG connection pool has 8 active connections",
    "INFO scheduled job completed in 42 ms",
    "WARN retrying request after temporary network delay",
    "INFO user session created",
    "INFO database query completed in 18 ms",
    "DEBUG worker heartbeat received",
    "INFO message processed successfully",
]
FAILURE_WORDS = re.compile(
    r"\b(timeout|timed out|exception|traceback|failed|failure|crash|unavailable|refused|oom|deadlock)\b",
    re.I,
)


class LogAnomalyDetector:
    def __init__(self) -> None:
        self.parser = LogParser()
        self.model = IsolationForest(
            n_estimators=160,
            contamination=0.08,
            random_state=42,
        )
        training = [self.parser.parse(line) for line in NORMAL_EXAMPLES * 12]
        self.model.fit(np.asarray([self._features(item) for item in training]))
        baseline = self._raw_scores(training)
        self.threshold = float(np.quantile(baseline, 0.96))

    @staticmethod
    def _features(log: ParsedLog) -> list[float]:
        message = log.message
        digits = sum(char.isdigit() for char in message)
        status_match = re.search(r"\b([45]\d\d)\b", message)
        level = {"TRACE": 0, "DEBUG": 0, "INFO": 0.15, "WARN": 0.4, "ERROR": 0.75, "FATAL": 1, "CRITICAL": 1}.get(log.level, 0.15)
        return [
            level,
            float(bool(FAILURE_WORDS.search(message))),
            float("timeout" in message.lower() or "timed out" in message.lower()),
            float("exception" in message.lower() or "traceback" in message.lower()),
            float(bool(status_match and int(status_match.group(1)) >= 500)),
            min(len(message) / 500, 1),
            digits / max(len(message), 1),
            min(message.lower().count("error") + message.lower().count("failed"), 4) / 4,
        ]

    def _raw_scores(self, logs: list[ParsedLog]) -> np.ndarray:
        values = self.model.decision_function(np.asarray([self._features(item) for item in logs]))
        return -values

    def score(self, logs: list[ParsedLog]) -> list[ParsedLog]:
        if not logs:
            return logs
        scores = self._raw_scores(logs)
        for log, raw_score in zip(logs, scores):
            # Keep the score interpretable on a 0..1 scale while using the fitted
            # model's decision boundary as the alert threshold.
            log.anomaly_score = float(1 / (1 + math.exp(-float(raw_score) * 8)))
            log.is_anomaly = bool(
                raw_score > self.threshold
                or log.level in {"FATAL", "CRITICAL"}
                or (log.level == "ERROR" and bool(FAILURE_WORDS.search(log.message)))
            )
            if log.is_anomaly:
                log.anomaly_score = max(log.anomaly_score, 0.85)
        return logs


def summarize_patterns(logs: list[ParsedLog]) -> list[dict]:
    groups: dict[str, list[ParsedLog]] = {}
    for log in logs:
        if log.is_anomaly:
            groups.setdefault(log.template, []).append(log)

    patterns = []
    for template, entries in groups.items():
        latest = max(entries, key=lambda item: item.timestamp)
        patterns.append({
            "template": template,
            "count": len(entries),
            "severity": max(entries, key=lambda item: {"INFO": 0, "WARN": 1, "ERROR": 2, "FATAL": 3, "CRITICAL": 3}.get(item.level, 0)).level,
            "last_seen": latest.timestamp,
            "sample": latest.message,
        })
    return sorted(patterns, key=lambda item: item["count"], reverse=True)

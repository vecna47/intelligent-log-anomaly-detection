import argparse
import csv
import sys
import time
from pathlib import Path

from sklearn.metrics import f1_score, precision_score, recall_score

from app.detector import LogAnomalyDetector


def evaluate_rows(rows: list[dict[str, str]], log_column: str, label_column: str) -> dict[str, float]:
    if not rows:
        raise ValueError("The input CSV contains no data rows.")
    if log_column not in rows[0] or label_column not in rows[0]:
        raise ValueError("CSV must contain the selected log and label columns.")

    parsed = []
    labels = []
    for row in rows:
        try:
            label = int(row[label_column])
        except (ValueError, TypeError) as exc:
            raise ValueError(f"Labels must be binary integers; got {row[label_column]!r}.") from exc
        if label not in (0, 1):
            raise ValueError(f"Labels must be 0 or 1; got {label}.")
        parsed.append(row[log_column])
        labels.append(label)

    detector = LogAnomalyDetector()
    warmup_end = max(2, int(len(parsed) * 0.2))
    normal_training = [line for line, label in zip(parsed[:warmup_end], labels[:warmup_end]) if label == 0]
    if len(normal_training) >= 2:
        training_logs = [detector.parser.parse(line) for line in normal_training]
        detector.model.fit([detector._features(item) for item in training_logs])
    evaluation_logs = [detector.parser.parse(line) for line in parsed[warmup_end:]]
    evaluation_labels = labels[warmup_end:]
    if not evaluation_logs:
        raise ValueError("At least one row must remain after the chronological warm-up split.")

    start = time.perf_counter()
    detector.score(evaluation_logs)
    latency_ms = (time.perf_counter() - start) * 1000 / len(evaluation_logs)
    predictions = [int(item.is_anomaly) for item in evaluation_logs]
    return {
        "rows_evaluated": float(len(predictions)),
        "precision": precision_score(evaluation_labels, predictions, zero_division=0),
        "recall": recall_score(evaluation_labels, predictions, zero_division=0),
        "f1": f1_score(evaluation_labels, predictions, zero_division=0),
        "average_latency_ms": latency_ms,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate log anomaly detection on a labeled CSV.")
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--log-column", default="log")
    parser.add_argument("--label-column", default="label")
    args = parser.parse_args()
    try:
        with args.csv_path.open(newline="", encoding="utf-8-sig") as file:
            result = evaluate_rows(list(csv.DictReader(file)), args.log_column, args.label_column)
    except (OSError, ValueError) as exc:
        print(f"Evaluation failed: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    for name, value in result.items():
        print(f"{name}: {value:.4f}")


if __name__ == "__main__":
    main()

import argparse
from pathlib import Path

import torch

from app.detector import LogAnomalyDetector
from app.sequence_model import train_autoencoder


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an LSTM autoencoder on normal log sequences.")
    parser.add_argument("log_file", type=Path)
    parser.add_argument("--output", type=Path, default=Path("models/lstm_autoencoder.pt"))
    parser.add_argument("--sequence-length", type=int, default=10)
    parser.add_argument("--epochs", type=int, default=20)
    args = parser.parse_args()
    if args.sequence_length < 2:
        parser.error("--sequence-length must be at least 2")

    lines = [line.strip() for line in args.log_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    detector = LogAnomalyDetector()
    parsed = [detector.parser.parse(line) for line in lines]
    if len(parsed) <= args.sequence_length:
        parser.error("Provide more log lines than the configured sequence length.")
    feature_rows = [detector._features(item) for item in parsed]
    sequences = torch.tensor([
        feature_rows[index:index + args.sequence_length]
        for index in range(len(feature_rows) - args.sequence_length + 1)
    ], dtype=torch.float32)
    model, threshold = train_autoencoder(sequences, epochs=args.epochs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save({
        "state_dict": model.state_dict(),
        "input_size": sequences.size(2),
        "hidden_size": 32,
        "threshold": threshold,
        "sequence_length": args.sequence_length,
    }, args.output)
    print(f"Saved model: {args.output}")
    print(f"Reconstruction threshold: {threshold:.6f}")


if __name__ == "__main__":
    main()

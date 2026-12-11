# Intelligent Log Anomaly Detection

A local-first starter system for parsing application/server logs, detecting unusual events, and surfacing alerts in a live dashboard. The real-time API scores incoming logs with an Isolation Forest. A separate PyTorch LSTM autoencoder can be trained on normal log sequences for sequential anomaly scoring.

## Features

- Parses ISO-timestamped and unstructured log lines; uses Drain3 templates when installed and a regex normalizer otherwise.
- Scores each incoming line with a fitted scikit-learn Isolation Forest and raises alert records for suspicious events.
- Provides recent logs, alerts, failure-pattern aggregates, and dashboard metrics through FastAPI.
- Includes a React dashboard that polls the API and accepts pasted logs.
- Includes a PyTorch LSTM autoencoder training/scoring module and a labeled CSV evaluation CLI.
- Starts empty; users submit application logs through the dashboard or API.

## Project layout

```text
backend/
  app/
    main.py                 FastAPI endpoints and in-memory log store
    log_parser.py           Drain3-backed parser with a safe fallback
    detector.py             Isolation Forest feature extraction and scoring
    sequence_model.py       PyTorch LSTM autoencoder
    schemas.py              API models
  evaluate.py               Precision/recall/F1/latency for labeled CSV files
  train_sequence_model.py   Train the LSTM on normal log lines
  tests/
frontend/
  src/                      React dashboard
```

## Run locally

Requirements: Python 3.10+ and Node.js 18+.

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`; interactive API docs are at `http://localhost:8000/docs`.

### Dashboard

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal. The dashboard expects the API at `http://localhost:8000` by default; set `VITE_API_URL` to override it.

## API

- `GET /api/health` — API and detector status.
- `GET /api/metrics` — counts, anomaly rate, and average processing latency.
- `GET /api/logs?limit=100` — recent parsed log entries.
- `GET /api/alerts?limit=50` — recent anomaly alerts.
- `GET /api/patterns` — grouped failure templates and sample messages.
- `POST /api/logs` — ingest `{"lines": ["2026-01-01T12:00:00Z ERROR payment timeout"]}` and receive scored entries.
The API stores data in memory; restarting the server clears it. For production, replace the in-memory store with a durable database and add authentication, retention controls, and an authenticated log-ingestion path.

## LogHub data and evaluation

Download a LogHub dataset (for example HDFS, BGL, or Thunderbird) separately and prepare a CSV with a log-text column and a binary label column (`0` normal, `1` anomaly). Dataset-specific parsing/label mapping varies; inspect and adapt the columns before running:

```powershell
cd backend
python evaluate.py path\to\labeled_logs.csv --log-column log --label-column label
```

The report includes precision, recall, F1, and average detection latency. The evaluator fits on an initial normal-only portion of the input and evaluates the remaining rows; sort/split the dataset chronologically before evaluation to avoid leakage.

## Train the sequence model

Provide a plain-text file containing normal log lines, one per line:

```powershell
cd backend
python train_sequence_model.py path\to\normal_logs.txt --output models\lstm_autoencoder.pt
```

The script saves the trained model and reconstruction-error threshold. `app.sequence_model` exposes `LSTMSequenceAutoencoder`, `train_autoencoder`, and `score_sequences` for integrating sequential scores into a deployment-specific detector. The live API uses Isolation Forest by default so it starts quickly and does not require loading a large sequence model at startup.

## Tests

```powershell
cd backend
python -m unittest discover -s tests -v
```

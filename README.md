# Customer Churn & Retention Analytics Web App (Python FastAPI)

Full-stack **Python Web Development + Data Analytics** application built with **FastAPI**, **Pydantic v2**, **SQLite**, and an interactive responsive frontend featuring live churn-risk scoring, contract/ticket driver breakdowns, and tenure cohort retention.

## Features
- **RESTful Analytics API (`app/main.py`):**
  - `GET /api/overview` — Total accounts, churn rate %, MRR at risk, contract & support-ticket churn drivers.
  - `GET /api/cohorts` — Tenure cohort retention rates & average MRR.
  - `GET /api/customers` — Filterable account watchlist (`contract_type`, `risk_tier`, `limit`).
  - `POST /api/predict-risk` — Real-time churn risk scoring & retention action playbook.
- **Interactive Dashboard (`frontend/index.html`):** Live filters, visual bar charts, and an interactive churn-risk simulator form.
- **Automated Test Suite (`tests/test_api.py`):** Full `TestClient` API verification with `pytest`.

## Quick Start

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Run tests:
```bash
pytest -v
```

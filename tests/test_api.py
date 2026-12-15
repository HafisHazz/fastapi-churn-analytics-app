"""Automated API and scoring tests for FastAPI Customer Churn Analytics App."""

from pathlib import Path
from fastapi.testclient import TestClient

from app.main import create_app


def test_full_api_flow(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_churn.db")
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}

        overview = client.get("/api/overview")
        assert overview.status_code == 200
        data = overview.json()
        assert data["summary"]["total_customers"] == 320
        assert len(data["by_contract"]) == 3

        cohorts = client.get("/api/cohorts")
        assert cohorts.status_code == 200
        assert len(cohorts.json()) == 4

        high_risk = client.get("/api/customers?risk_tier=High&limit=10")
        assert high_risk.status_code == 200
        assert all(c["risk_tier"] == "High" for c in high_risk.json())

        pred = client.post(
            "/api/predict-risk",
            json={
                "tenure_months": 3,
                "monthly_charges": 150.0,
                "support_tickets": 5,
                "contract_type": "Month-to-Month",
                "autopay_enabled": False,
            },
        )
        assert pred.status_code == 200
        pred_data = pred.json()
        assert pred_data["risk_tier"] == "High"
        assert pred_data["risk_score"] >= 65

        home = client.get("/")
        assert home.status_code == 200
        assert "Customer Churn" in home.text

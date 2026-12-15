"""FastAPI Customer Churn & Retention Analytics Web Application."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import DEFAULT_DB_PATH, get_connection, init_and_seed_db
from app.models import RiskPredictionRequest, RiskPredictionResponse
from app.risk_model import score_customer_risk

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


def create_app(db_path: Path = DEFAULT_DB_PATH) -> FastAPI:
    """Create and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        init_and_seed_db(db_path=db_path)
        yield

    app = FastAPI(
        title="Customer Churn & Retention Analytics API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.db_path = db_path

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/overview")
    def overview() -> dict[str, object]:
        conn = get_connection(app.state.db_path)
        try:
            summary = dict(
                conn.execute(
                    """
                    SELECT
                        COUNT(*) AS total_customers,
                        SUM(churned) AS churned_customers,
                        ROUND(AVG(churned) * 100.0, 1) AS churn_rate_pct,
                        ROUND(SUM(CASE WHEN churned = 1 OR risk_tier = 'High' THEN monthly_charges ELSE 0 END), 2) AS mrr_at_risk,
                        ROUND(AVG(tenure_months), 1) AS avg_tenure_months,
                        SUM(CASE WHEN risk_tier = 'High' AND churned = 0 THEN 1 ELSE 0 END) AS active_high_risk
                    FROM customers
                    """
                ).fetchone()
            )
            by_contract = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        contract_type,
                        COUNT(*) AS customers,
                        SUM(churned) AS churned,
                        ROUND(AVG(churned) * 100.0, 1) AS churn_rate_pct
                    FROM customers
                    GROUP BY contract_type
                    ORDER BY churn_rate_pct DESC
                    """
                ).fetchall()
            ]
            by_tickets = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT
                        CASE
                            WHEN support_tickets = 0 THEN '0 Tickets'
                            WHEN support_tickets <= 2 THEN '1-2 Tickets'
                            ELSE '3+ Tickets'
                        END AS ticket_bucket,
                        COUNT(*) AS customers,
                        ROUND(AVG(churned) * 100.0, 1) AS churn_rate_pct
                    FROM customers
                    GROUP BY ticket_bucket
                    ORDER BY churn_rate_pct ASC
                    """
                ).fetchall()
            ]
            return {
                "summary": summary,
                "by_contract": by_contract,
                "by_tickets": by_tickets,
            }
        finally:
            conn.close()

    @app.get("/api/cohorts")
    def cohorts() -> list[dict[str, object]]:
        conn = get_connection(app.state.db_path)
        try:
            rows = conn.execute(
                """
                SELECT
                    CASE
                        WHEN tenure_months < 6 THEN '0-5 Months'
                        WHEN tenure_months < 12 THEN '6-11 Months'
                        WHEN tenure_months < 24 THEN '12-23 Months'
                        ELSE '24+ Months'
                    END AS tenure_cohort,
                    COUNT(*) AS customers,
                    ROUND((1 - AVG(churned)) * 100.0, 1) AS retention_rate_pct,
                    ROUND(AVG(monthly_charges), 2) AS avg_mrr
                FROM customers
                GROUP BY tenure_cohort
                ORDER BY MIN(tenure_months)
                """
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @app.get("/api/customers")
    def list_customers(
        contract_type: str | None = Query(default=None),
        risk_tier: str | None = Query(default=None),
        limit: int = Query(default=25, ge=1, le=200),
    ) -> list[dict[str, object]]:
        clauses = []
        params: list[object] = []
        if contract_type and contract_type != "ALL":
            clauses.append("contract_type = ?")
            params.append(contract_type)
        if risk_tier and risk_tier != "ALL":
            clauses.append("risk_tier = ?")
            params.append(risk_tier)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)

        conn = get_connection(app.state.db_path)
        try:
            rows = conn.execute(
                f"""
                SELECT customer_id, account_name, region, plan_tier, contract_type,
                       tenure_months, monthly_charges, support_tickets, risk_score, risk_tier, churned
                FROM customers
                {where_sql}
                ORDER BY risk_score DESC, monthly_charges DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @app.post("/api/predict-risk", response_model=RiskPredictionResponse)
    def predict_risk(payload: RiskPredictionRequest) -> dict[str, object]:
        return score_customer_risk(
            tenure_months=payload.tenure_months,
            monthly_charges=payload.monthly_charges,
            support_tickets=payload.support_tickets,
            contract_type=payload.contract_type,
            autopay_enabled=payload.autopay_enabled,
        )

    if FRONTEND_DIR.exists():
        app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(FRONTEND_DIR / "index.html")

    return app


app = create_app()

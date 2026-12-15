"""Pydantic schemas for the Customer Churn & Retention Analytics API."""

from pydantic import BaseModel, Field


class RiskPredictionRequest(BaseModel):
    tenure_months: int = Field(..., ge=0, le=120)
    monthly_charges: float = Field(..., gt=0, le=2000)
    support_tickets: int = Field(..., ge=0, le=50)
    contract_type: str = Field(..., pattern="^(Month-to-Month|One Year|Two Year)$")
    autopay_enabled: bool = True


class RiskPredictionResponse(BaseModel):
    risk_score: int
    risk_tier: str
    estimated_annual_value: float
    drivers: list[str]
    recommended_action: str

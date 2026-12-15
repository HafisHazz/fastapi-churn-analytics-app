"""Deterministic churn risk scoring engine and retention playbook mapper."""

from __future__ import annotations


def score_customer_risk(
    tenure_months: int,
    monthly_charges: float,
    support_tickets: int,
    contract_type: str,
    autopay_enabled: bool,
) -> dict[str, object]:
    """Compute an interpretable 0-100 churn risk score, tier, drivers, and next best action."""
    score = 18
    drivers: list[str] = []

    if contract_type == "Month-to-Month":
        score += 32
        drivers.append("Month-to-month contract carries highest flexibility & exit risk")
    elif contract_type == "One Year":
        score += 10
    else:
        score -= 8

    if support_tickets >= 4:
        score += 24
        drivers.append(f"Elevated support friction ({support_tickets} tickets logged)")
    elif support_tickets >= 2:
        score += 12
        drivers.append(f"Moderate support ticket volume ({support_tickets} tickets)")

    if tenure_months < 6:
        score += 18
        drivers.append("Early lifecycle account (< 6 months tenure)")
    elif tenure_months >= 24:
        score -= 14

    if monthly_charges >= 120:
        score += 10
        drivers.append("High monthly spend sensitivity (>= $120/mo)")

    if not autopay_enabled:
        score += 9
        drivers.append("Manual billing increases involuntary & voluntary churn risk")

    bounded = max(5, min(97, score))
    if bounded >= 65:
        tier = "High"
        action = "Assign proactive CSM outreach + offer 12-month loyalty discount (15% off for 6 months)."
    elif bounded >= 40:
        tier = "Medium"
        action = "Trigger automated health-check email, autopay incentive, and onboarding/ticket follow-up."
    else:
        tier = "Low"
        action = "Maintain standard NPS cadence and introduce annual upgrade perks."

    if not drivers:
        drivers.append("Stable tenure and contract commitment")

    return {
        "risk_score": bounded,
        "risk_tier": tier,
        "estimated_annual_value": round(monthly_charges * 12, 2),
        "drivers": drivers,
        "recommended_action": action,
    }

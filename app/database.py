"""SQLite database initialization and deterministic customer churn dataset seeding."""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path

from app.risk_model import score_customer_risk

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "churn_analytics.db"

PLANS = ["Starter", "Growth", "Business", "Enterprise"]
CONTRACTS = ["Month-to-Month", "One Year", "Two Year"]
REGIONS = ["Abu Dhabi", "Dubai", "Riyadh", "London", "Singapore"]


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_and_seed_db(db_path: Path = DEFAULT_DB_PATH, seed: int = 42, count: int = 320) -> int:
    """Create customers table and deterministically seed realistic churn records if empty."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                customer_id TEXT PRIMARY KEY,
                account_name TEXT NOT NULL,
                region TEXT NOT NULL,
                plan_tier TEXT NOT NULL,
                contract_type TEXT NOT NULL,
                tenure_months INTEGER NOT NULL,
                monthly_charges REAL NOT NULL,
                support_tickets INTEGER NOT NULL,
                autopay_enabled INTEGER NOT NULL,
                risk_score INTEGER NOT NULL,
                risk_tier TEXT NOT NULL,
                churned INTEGER NOT NULL
            )
            """
        )
        existing = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if existing > 0:
            return existing

        rng = random.Random(seed)
        rows = []
        for idx in range(1, count + 1):
            cid = f"ACC-{1000 + idx}"
            account_name = f"Client Account {idx:03d}"
            region = rng.choice(REGIONS)
            plan = rng.choices(PLANS, weights=[30, 35, 25, 10])[0]
            contract = rng.choices(CONTRACTS, weights=[50, 30, 20])[0]
            tenure = rng.randint(1, 48)
            base_charge = {"Starter": 49.0, "Growth": 95.0, "Business": 165.0, "Enterprise": 290.0}[plan]
            monthly_charges = round(base_charge * rng.uniform(0.85, 1.2), 2)
            tickets = rng.choices([0, 1, 2, 3, 4, 5, 6], weights=[25, 25, 18, 13, 9, 6, 4])[0]
            autopay = 1 if rng.random() < 0.68 else 0

            scored = score_customer_risk(
                tenure_months=tenure,
                monthly_charges=monthly_charges,
                support_tickets=tickets,
                contract_type=contract,
                autopay_enabled=bool(autopay),
            )
            # Churn probability follows scored risk with realistic ~22% overall churn
            churn_prob = max(0.03, min(0.85, (int(scored["risk_score"]) - 20) / 100.0))
            churned = 1 if rng.random() < churn_prob else 0

            rows.append((
                cid, account_name, region, plan, contract, tenure,
                monthly_charges, tickets, autopay, scored["risk_score"],
                scored["risk_tier"], churned,
            ))

        conn.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
        return len(rows)
    finally:
        conn.close()

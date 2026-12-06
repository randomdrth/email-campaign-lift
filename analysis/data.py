"""Read the dbt fact table. Column definitions and buckets live in dbt (models/), not here."""
from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = Path(os.environ.get("WAREHOUSE_PATH", ROOT / "data" / "campaign.duckdb"))
OUT = ROOT / "analysis" / "output"
CHARTS = ROOT / "charts"

ARMS = ["No E-Mail", "Mens E-Mail", "Womens E-Mail"]
CONTROL = "No E-Mail"
TREATMENTS = ["Mens E-Mail", "Womens E-Mail"]
METRICS = ["visit", "conversion", "spend"]
EXPECTED_COLS = ["customer_id", "arm", "recency", "history_segment", "history", "mens", "womens",
                 "zip_code", "newbie", "channel", "visit", "conversion", "spend"]

SEGMENT_DIMS = {
    "recency_bucket": "Recency (months since last purchase)",
    "history_tier": "Prior-year spend tier",
    "purchase_category": "Prior purchase category",
    "channel": "Prior purchase channel",
    "newbie_label": "New customer (past 12 months)",
}


def load(warehouse: Path | None = None) -> pd.DataFrame:
    path = Path(warehouse) if warehouse else WAREHOUSE
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run `uv run dbt build --profiles-dir .` first (see README).")
    with duckdb.connect(str(path), read_only=True) as con:
        return con.execute("select * from main.fct_campaign_outcomes order by customer_id").df()

"""Cohort analysis utilities."""

from __future__ import annotations

import duckdb
import pandas as pd

from player_pulse.config import DUCKDB_PATH


def get_cohort_heatmap_data(db_path=None) -> pd.DataFrame:
    """Return a pivot-friendly dataframe for the retention heatmap."""
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        SELECT
            cohort_month,
            day_number,
            AVG(retention_rate) AS retention_rate
        FROM main.mart_retention
        WHERE day_number IN (0, 1, 7, 14, 30)
        GROUP BY cohort_month, day_number
        ORDER BY cohort_month, day_number
    """).df()
    conn.close()

    if df.empty:
        return df

    pivot = df.pivot(index="cohort_month", columns="day_number", values="retention_rate")
    pivot.columns = [f"D{int(c)}" for c in pivot.columns]
    pivot = pivot.reset_index()
    return pivot


def get_ltv_by_cohort(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        SELECT
            DATE_TRUNC('month', p.registered_at)::DATE AS cohort_month,
            COUNT(DISTINCT p.player_id)                 AS cohort_size,
            SUM(pur.price_usd)                          AS total_revenue,
            SUM(pur.price_usd) / COUNT(DISTINCT p.player_id) AS ltv_per_user
        FROM main.dim_players p
        LEFT JOIN main.fct_purchases pur USING (player_id)
        GROUP BY cohort_month
        ORDER BY cohort_month
    """).df()
    conn.close()
    return df

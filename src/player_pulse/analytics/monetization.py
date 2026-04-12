"""ARPU, ARPPU, LTV, and revenue analytics."""

from __future__ import annotations

import duckdb
import pandas as pd

from player_pulse.config import DUCKDB_PATH


def get_revenue_summary(db_path=None) -> dict:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    row = conn.execute("""
        SELECT
            COUNT(DISTINCT player_id)                                    AS total_players,
            COUNT(DISTINCT CASE WHEN total_spent > 0 THEN player_id END) AS paying_players,
            SUM(total_spent)                                             AS total_revenue,
            AVG(total_spent)                                             AS arpu,
            SUM(total_spent) / NULLIF(
                COUNT(DISTINCT CASE WHEN total_spent > 0 THEN player_id END), 0
            )                                                            AS arppu
        FROM main.dim_players
    """).fetchone()

    conn.close()
    return {
        "total_players": row[0],
        "paying_players": row[1],
        "total_revenue": round(row[2] or 0, 2),
        "arpu": round(row[3] or 0, 4),
        "arppu": round(row[4] or 0, 2),
    }


def get_revenue_by_persona(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        SELECT
            persona,
            COUNT(DISTINCT player_id)   AS player_count,
            SUM(total_spent)            AS total_revenue,
            AVG(total_spent)            AS arpu,
            SUM(total_spent) / NULLIF(
                COUNT(DISTINCT CASE WHEN total_spent > 0 THEN player_id END), 0
            ) AS arppu,
            MAX(total_spent)            AS max_spend
        FROM main.dim_players
        GROUP BY persona
        ORDER BY total_revenue DESC
    """).df()
    conn.close()
    return df


def get_top_offers(db_path=None, limit: int = 10) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute(f"""
        SELECT
            offer_id,
            COUNT(*)            AS purchase_count,
            COUNT(DISTINCT player_id) AS unique_buyers,
            SUM(price_usd)      AS total_revenue,
            AVG(price_usd)      AS avg_price
        FROM main.fct_purchases
        GROUP BY offer_id
        ORDER BY total_revenue DESC
        LIMIT {limit}
    """).df()
    conn.close()
    return df


def get_daily_revenue(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        SELECT
            purchased_at::DATE    AS date,
            SUM(price_usd)        AS daily_revenue,
            COUNT(*)              AS transactions,
            COUNT(DISTINCT player_id) AS paying_users
        FROM main.fct_purchases
        GROUP BY date
        ORDER BY date
    """).df()
    conn.close()
    return df

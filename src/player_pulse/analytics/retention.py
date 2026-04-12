"""D1/D7/D30 retention calculations."""

from __future__ import annotations

import duckdb
import pandas as pd

from player_pulse.config import DUCKDB_PATH


def get_retention_by_cohort(db_path=None) -> pd.DataFrame:
    """Return daily cohort retention (registration date × days since registration)."""
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        WITH cohort_base AS (
            SELECT
                p.player_id,
                DATE_TRUNC('day', p.registered_at) AS cohort_date,
                DATE_TRUNC('day', s.session_date)  AS active_date,
                -- day_number=0 means same day as registration (D0 = baseline)
        DATEDIFF('day',
                    DATE_TRUNC('day', p.registered_at),
                    DATE_TRUNC('day', s.session_date)
                ) AS day_number
            FROM main.dim_players p
            JOIN (
                SELECT player_id, MIN(session_start)::DATE AS session_date
                FROM main.fct_sessions
                GROUP BY player_id, session_start::DATE
            ) s ON p.player_id = s.player_id
        ),
        cohort_sizes AS (
            SELECT cohort_date, COUNT(DISTINCT player_id) AS cohort_size
            FROM cohort_base
            WHERE day_number = 0
            GROUP BY cohort_date
        ),
        retained AS (
            SELECT cohort_date, day_number, COUNT(DISTINCT player_id) AS retained_users
            FROM cohort_base
            WHERE day_number IN (0, 1, 7, 14, 30)
            GROUP BY cohort_date, day_number
        )
        SELECT
            r.cohort_date,
            cs.cohort_size,
            r.day_number,
            r.retained_users,
            ROUND(r.retained_users * 100.0 / cs.cohort_size, 2) AS retention_rate
        FROM retained r
        JOIN cohort_sizes cs USING (cohort_date)
        ORDER BY cohort_date, day_number
    """).df()
    conn.close()
    return df


def get_retention_by_channel(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        WITH base AS (
            SELECT
                p.player_id,
                p.acquisition_channel,
                p.registered_at::DATE AS reg_date,
                MIN(s.session_start)::DATE AS first_session_date
            FROM main.dim_players p
            JOIN main.fct_sessions s USING (player_id)
            GROUP BY p.player_id, p.acquisition_channel, reg_date
        ),
        d7 AS (
            SELECT
                p.player_id,
                p.acquisition_channel,
                p.registered_at::DATE AS reg_date
            FROM main.dim_players p
            JOIN main.fct_sessions s USING (player_id)
            WHERE s.session_start::DATE BETWEEN
                p.registered_at::DATE AND (p.registered_at + INTERVAL '7 days')::DATE
            GROUP BY p.player_id, p.acquisition_channel, reg_date
        )
        SELECT
            b.acquisition_channel,
            COUNT(DISTINCT b.player_id)   AS cohort_size,
            COUNT(DISTINCT d7.player_id)  AS d7_retained,
            ROUND(COUNT(DISTINCT d7.player_id) * 100.0 / COUNT(DISTINCT b.player_id), 2) AS d7_rate
        FROM base b
        LEFT JOIN d7 USING (player_id)
        GROUP BY b.acquisition_channel
        ORDER BY d7_rate DESC
    """).df()
    conn.close()
    return df

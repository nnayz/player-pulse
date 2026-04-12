"""Tutorial and purchase funnel analysis."""

from __future__ import annotations

import duckdb
import pandas as pd

from player_pulse.config import DUCKDB_PATH


def get_tutorial_funnel(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        WITH step_counts AS (
            SELECT
                CAST(json_extract_string(extra, '$.step_number') AS INT) AS step_number,
                COUNT(DISTINCT player_id) AS players_reached
            FROM raw.events
            WHERE event_name = 'tutorial_step'
              AND json_extract_string(extra, '$.completed') = 'true'
              AND TRY_CAST(event_timestamp AS TIMESTAMPTZ) IS NOT NULL
            GROUP BY step_number
        ),
        base AS (
            SELECT COUNT(DISTINCT player_id) AS total_registered
            FROM raw.events
            WHERE event_name = 'player_registered'
        )
        SELECT
            s.step_number,
            s.players_reached,
            b.total_registered,
            ROUND(s.players_reached * 100.0 / b.total_registered, 2) AS pct_of_registered,
            LAG(s.players_reached) OVER (ORDER BY s.step_number)   AS prev_step_count,
            ROUND(
                s.players_reached * 100.0 /
                NULLIF(LAG(s.players_reached) OVER (ORDER BY s.step_number), 0),
                2
            ) AS step_retention_pct
        FROM step_counts s, base b
        ORDER BY s.step_number
    """).df()
    conn.close()
    return df


def get_purchase_funnel(db_path=None) -> pd.DataFrame:
    """Steps: registered → tutorial_complete → iap_initiated → iap_completed."""
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        WITH
        registered AS (
            SELECT COUNT(DISTINCT player_id) AS cnt FROM raw.events
            WHERE event_name = 'player_registered'
        ),
        tutorial_done AS (
            SELECT COUNT(DISTINCT player_id) AS cnt FROM raw.events
            WHERE event_name = 'tutorial_step'
              AND json_extract_string(extra, '$.step_number') = '10'
              AND json_extract_string(extra, '$.completed') = 'true'
        ),
        iap_init AS (
            SELECT COUNT(DISTINCT player_id) AS cnt FROM raw.events
            WHERE event_name = 'iap_initiated'
        ),
        iap_done AS (
            SELECT COUNT(DISTINCT player_id) AS cnt FROM raw.events
            WHERE event_name = 'iap_completed'
        )
        SELECT 'registered'       AS stage, cnt FROM registered    UNION ALL
        SELECT 'tutorial_complete' AS stage, cnt FROM tutorial_done UNION ALL
        SELECT 'iap_initiated'    AS stage, cnt FROM iap_init       UNION ALL
        SELECT 'iap_completed'    AS stage, cnt FROM iap_done
    """).df()
    conn.close()
    return df

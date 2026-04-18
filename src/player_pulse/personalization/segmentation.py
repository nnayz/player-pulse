"""K-means player segmentation on behavioural features."""

from __future__ import annotations

import duckdb
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from player_pulse.config import DUCKDB_PATH

SEGMENT_LABELS = {
    0: "High-Value Active",
    1: "Casual Freeloader",
    2: "Lapsed Spender",
    3: "New Uncertain",
}

N_SEGMENTS = 4


def build_player_features(db_path=None) -> pd.DataFrame:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path), read_only=True)

    df = conn.execute("""
        SELECT
            p.player_id,
            p.total_sessions,
            p.total_spent,
            p.is_paying::INT AS is_paying,
            p.is_churned::INT AS is_churned,
            COALESCE(s.avg_duration, 0)       AS avg_session_duration,
            COALESCE(s.total_levels, 0)        AS total_levels_played,
            COALESCE(s.days_active, 0)         AS days_active,
            COALESCE(s.recency_days, 999)      AS recency_days,
            COALESCE(pur.purchase_count, 0)    AS purchase_count,
            COALESCE(pur.avg_order_value, 0)   AS avg_order_value
        FROM main.dim_players p
        LEFT JOIN (
            SELECT
                player_id,
                AVG(duration_seconds)           AS avg_duration,
                SUM(levels_played)              AS total_levels,
                COUNT(DISTINCT session_start::DATE) AS days_active,
                DATEDIFF('day', MAX(session_start), CURRENT_DATE) AS recency_days
            FROM main.fct_sessions
            GROUP BY player_id
        ) s USING (player_id)
        LEFT JOIN (
            SELECT
                player_id,
                COUNT(*)            AS purchase_count,
                AVG(price_usd)      AS avg_order_value
            FROM main.fct_purchases
            GROUP BY player_id
        ) pur USING (player_id)
        WHERE p.total_sessions > 0
    """).df()
    conn.close()
    return df


def run_segmentation(db_path=None, n_segments: int = N_SEGMENTS) -> pd.DataFrame:
    df = build_player_features(db_path)
    if df.empty:
        return df

    feature_cols = [
        "total_sessions", "total_spent", "avg_session_duration",
        "total_levels_played", "days_active", "recency_days",
        "purchase_count", "avg_order_value",
    ]

    X = df[feature_cols].fillna(0).values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    kmeans = KMeans(n_clusters=n_segments, random_state=42, n_init=10)
    df["segment_id"] = kmeans.fit_predict(X_scaled)

    # sort segments by mean total_spent descending so segment 0 = highest value
    segment_order = (
        df.groupby("segment_id")["total_spent"].mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    rank_map = {old: new for new, old in enumerate(segment_order)}
    df["segment_id"] = df["segment_id"].map(rank_map)
    df["segment_name"] = df["segment_id"].map(SEGMENT_LABELS)

    return df

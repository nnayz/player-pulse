"""Ingest raw JSONL events into DuckDB raw layer."""

from __future__ import annotations

from pathlib import Path

import duckdb
from loguru import logger

from player_pulse.config import DUCKDB_PATH, RAW_EVENTS_PATH


def create_raw_schema(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute("CREATE SCHEMA IF NOT EXISTS raw")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS raw.events (
            event_id        VARCHAR,
            player_id       VARCHAR,
            event_name      VARCHAR,
            event_timestamp VARCHAR,
            session_id      VARCHAR,
            app_version     VARCHAR,
            platform        VARCHAR,
            country         VARCHAR,
            extra           JSON,
            _ingested_at    TIMESTAMPTZ DEFAULT now()
        )
    """)


def ingest_jsonl(
    jsonl_path: Path | None = None,
    db_path: Path | None = None,
    truncate: bool = True,
) -> int:
    jsonl_path = jsonl_path or RAW_EVENTS_PATH
    db_path = db_path or DUCKDB_PATH

    if not jsonl_path.exists():
        raise FileNotFoundError(f"Raw events file not found: {jsonl_path}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path))

    create_raw_schema(conn)

    if truncate:
        conn.execute("DELETE FROM raw.events")

    logger.info(f"Ingesting {jsonl_path} → {db_path} (raw.events)")

    # use DuckDB's native JSONL reader with schema mapping
    conn.execute(f"""
        INSERT INTO raw.events (
            event_id, player_id, event_name, event_timestamp,
            session_id, app_version, platform, country, extra
        )
        SELECT
            json_extract_string(raw, '$.event_id')         AS event_id,
            json_extract_string(raw, '$.player_id')        AS player_id,
            json_extract_string(raw, '$.event_name')       AS event_name,
            json_extract_string(raw, '$.event_timestamp')  AS event_timestamp,
            json_extract_string(raw, '$.session_id')       AS session_id,
            json_extract_string(raw, '$.app_version')      AS app_version,
            json_extract_string(raw, '$.platform')         AS platform,
            json_extract_string(raw, '$.country')          AS country,
            raw::JSON                                       AS extra
        FROM read_ndjson_auto('{jsonl_path}', ignore_errors=true) AS t(raw)
    """)

    count = conn.execute("SELECT COUNT(*) FROM raw.events").fetchone()[0]
    logger.info(f"Ingested {count:,} rows into raw.events")
    conn.close()
    return count

"""Tracking validation — detects missing/broken events in the raw layer."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import duckdb
from loguru import logger

from player_pulse.config import DUCKDB_PATH


@dataclass
class ValidationReport:
    run_at: datetime = field(default_factory=datetime.utcnow)
    total_events: int = 0
    missing_required_fields: int = 0
    malformed_timestamps: int = 0
    duplicate_event_ids: int = 0
    iap_blackout_windows: list[dict] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def has_issues(self) -> bool:
        return bool(self.issues)


REQUIRED_FIELDS = ["event_id", "player_id", "event_name", "event_timestamp", "session_id"]


def run_validation(db_path=None) -> ValidationReport:
    db_path = db_path or DUCKDB_PATH
    conn = duckdb.connect(str(db_path))
    report = ValidationReport()

    report.total_events = conn.execute("SELECT COUNT(*) FROM raw.events").fetchone()[0]
    logger.info(f"Validating {report.total_events:,} events in raw.events")

    # missing required fields
    for f_name in REQUIRED_FIELDS:
        count = conn.execute(
            f"SELECT COUNT(*) FROM raw.events WHERE {f_name} IS NULL OR {f_name} = ''"
        ).fetchone()[0]
        if count > 0:
            report.missing_required_fields += count
            msg = f"Missing '{f_name}': {count:,} events"
            report.issues.append(msg)
            logger.warning(msg)

    # malformed timestamps
    malformed = conn.execute("""
        SELECT COUNT(*) FROM raw.events
        WHERE TRY_CAST(event_timestamp AS TIMESTAMPTZ) IS NULL
          AND event_timestamp IS NOT NULL
    """).fetchone()[0]
    report.malformed_timestamps = malformed
    if malformed > 0:
        msg = f"Malformed timestamps: {malformed:,} events"
        report.issues.append(msg)
        logger.warning(msg)

    # duplicate event_ids
    dups = conn.execute("""
        SELECT COUNT(*) FROM (
            SELECT event_id, COUNT(*) AS cnt
            FROM raw.events
            WHERE event_id IS NOT NULL
            GROUP BY event_id
            HAVING cnt > 1
        )
    """).fetchone()[0]
    report.duplicate_event_ids = dups
    if dups > 0:
        msg = f"Duplicate event_ids: {dups:,} distinct IDs with duplicates"
        report.issues.append(msg)
        logger.warning(msg)

    # IAP blackout detection: find 6+ hour windows with zero iap_completed
    blackout_check = conn.execute("""
        WITH hourly AS (
            SELECT
                date_trunc('hour', TRY_CAST(event_timestamp AS TIMESTAMPTZ)) AS hour_bucket,
                COUNT(*) AS iap_count
            FROM raw.events
            WHERE event_name = 'iap_completed'
              AND TRY_CAST(event_timestamp AS TIMESTAMPTZ) IS NOT NULL
            GROUP BY hour_bucket
        ),
        all_hours AS (
            SELECT generate_series(
                date_trunc('hour', MIN(TRY_CAST(event_timestamp AS TIMESTAMPTZ))),
                date_trunc('hour', MAX(TRY_CAST(event_timestamp AS TIMESTAMPTZ))),
                INTERVAL '1 hour'
            ) AS hour_bucket
            FROM raw.events
            WHERE TRY_CAST(event_timestamp AS TIMESTAMPTZ) IS NOT NULL
        ),
        gaps AS (
            SELECT
                a.hour_bucket,
                COALESCE(h.iap_count, 0) AS iap_count
            FROM all_hours a
            LEFT JOIN hourly h USING (hour_bucket)
        ),
        consecutive_zeros AS (
            SELECT
                hour_bucket,
                iap_count,
                SUM(CASE WHEN iap_count > 0 THEN 1 ELSE 0 END)
                    OVER (ORDER BY hour_bucket) AS grp
            FROM gaps
        ),
        zero_runs AS (
            SELECT
                MIN(hour_bucket) AS window_start,
                MAX(hour_bucket) AS window_end,
                COUNT(*) AS hours_with_zero_iap
            FROM consecutive_zeros
            WHERE iap_count = 0
            GROUP BY grp
            HAVING COUNT(*) >= 6
        )
        SELECT * FROM zero_runs ORDER BY window_start
    """).fetchall()

    for row in blackout_check:
        window = {
            "window_start": str(row[0]),
            "window_end": str(row[1]),
            "hours": row[2],
        }
        report.iap_blackout_windows.append(window)
        msg = f"IAP blackout window detected: {row[0]} → {row[1]} ({row[2]} hours)"
        report.issues.append(msg)
        logger.warning(msg)

    if not report.has_issues:
        logger.success("No tracking issues found.")
    else:
        logger.warning(f"Found {len(report.issues)} issue(s).")

    conn.close()
    return report

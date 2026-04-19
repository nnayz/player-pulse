"""Tests for the tracking validation layer."""

import json
import tempfile
from pathlib import Path

import duckdb

from player_pulse.etl.ingest import create_raw_schema
from player_pulse.etl.validate import run_validation


def setup_test_db(events: list[dict]) -> Path:
    """Create a temp DuckDB with test events."""
    tmp = tempfile.mktemp(suffix=".duckdb")
    conn = duckdb.connect(tmp)
    create_raw_schema(conn)

    for ev in events:
        conn.execute("""
            INSERT INTO raw.events
            (event_id, player_id, event_name, event_timestamp, session_id,
             app_version, platform, country, extra)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ev.get("event_id"), ev.get("player_id"), ev.get("event_name"),
            ev.get("event_timestamp"), ev.get("session_id"),
            ev.get("app_version", "1.0.0"), ev.get("platform", "ios"),
            ev.get("country", "US"), json.dumps(ev),
        ])

    conn.close()
    return Path(tmp)


def make_good_event(i: int) -> dict:
    return {
        "event_id": f"evt-{i:04d}",
        "player_id": f"player-{i % 10:04d}",
        "event_name": "session_start",
        "event_timestamp": "2026-01-15T10:00:00+00:00",
        "session_id": f"sess-{i:04d}",
        "app_version": "1.0.0",
        "platform": "ios",
        "country": "US",
    }


def test_clean_data_no_issues():
    events = [make_good_event(i) for i in range(100)]
    db_path = setup_test_db(events)
    try:
        report = run_validation(db_path)
        assert report.total_events == 100
        assert report.missing_required_fields == 0
        assert report.malformed_timestamps == 0
        assert report.duplicate_event_ids == 0
        assert not report.has_issues
    finally:
        db_path.unlink(missing_ok=True)


def test_detects_missing_player_id():
    events = [make_good_event(i) for i in range(20)]
    events[5]["player_id"] = None
    events[10]["player_id"] = ""
    db_path = setup_test_db(events)
    try:
        report = run_validation(db_path)
        assert report.missing_required_fields > 0
        assert report.has_issues
    finally:
        db_path.unlink(missing_ok=True)


def test_detects_malformed_timestamp():
    events = [make_good_event(i) for i in range(20)]
    events[3]["event_timestamp"] = "not-a-real-timestamp"
    db_path = setup_test_db(events)
    try:
        report = run_validation(db_path)
        assert report.malformed_timestamps > 0
        assert report.has_issues
    finally:
        db_path.unlink(missing_ok=True)


def test_detects_duplicate_event_ids():
    events = [make_good_event(i) for i in range(20)]
    # insert a duplicate
    events.append(dict(events[0]))
    db_path = setup_test_db(events)
    try:
        report = run_validation(db_path)
        assert report.duplicate_event_ids > 0
        assert report.has_issues
    finally:
        db_path.unlink(missing_ok=True)

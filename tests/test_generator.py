"""Tests for the synthetic event generator."""

import json
import random
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from player_pulse.generator.events import (
    generate_registration_event,
    generate_session_events,
    inject_data_quality_issues,
    new_id,
)
from player_pulse.generator.personas import PERSONA_DISTRIBUTION, PERSONAS
from player_pulse.generator.simulate import simulate


def test_persona_distribution_sums_to_one():
    total = sum(PERSONA_DISTRIBUTION.values())
    assert abs(total - 1.0) < 1e-6


def test_new_id_is_unique():
    ids = [new_id() for _ in range(1000)]
    assert len(set(ids)) == 1000


def test_registration_event_has_required_fields():
    player_id = new_id()
    ts = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    session_id = new_id()
    ev = generate_registration_event(player_id, ts, session_id)

    required = ["event_id", "player_id", "event_name", "event_timestamp",
                "session_id", "app_version", "platform", "country",
                "acquisition_channel", "device"]
    for field in required:
        assert field in ev, f"Missing field: {field}"

    assert ev["event_name"] == "player_registered"
    assert ev["player_id"] == player_id


def test_session_events_contain_start_and_end():
    player_id = new_id()
    session_id = new_id()
    ts = datetime(2026, 1, 15, 12, 0, 0, tzinfo=UTC)
    persona = PERSONAS["f2p_engaged"]

    events = generate_session_events(
        player_id, session_id, ts, persona,
        current_level=5, is_first_session=False, tutorial_step=10
    )

    names = [e["event_name"] for e in events]
    assert "session_start" in names
    assert "session_end" in names


def test_session_events_same_player_id():
    player_id = new_id()
    session_id = new_id()
    ts = datetime(2026, 1, 15, 12, 0, 0, tzinfo=UTC)
    persona = PERSONAS["whale"]

    events = generate_session_events(
        player_id, session_id, ts, persona,
        current_level=10, is_first_session=False, tutorial_step=10
    )

    for ev in events:
        assert ev["player_id"] == player_id


def test_data_quality_injection_produces_issues():
    rng = random.Random(42)
    events = []
    for i in range(2000):
        events.append({
            "event_id": f"evt-{i}",
            "player_id": f"player-{i % 100}",
            "event_name": "session_start",
            "event_timestamp": "2026-01-01T12:00:00+00:00",
            "session_id": f"sess-{i}",
            "app_version": "1.0.0",
            "platform": "ios",
            "country": "US",
        })

    corrupted = inject_data_quality_issues(events, rng)

    # should have more events than input (duplicates injected)
    assert len(corrupted) > len(events)

    # at least some events should have missing fields
    missing_field_events = [
        e for e in corrupted
        if "player_id" not in e or "session_id" not in e
    ]
    assert len(missing_field_events) > 0


def test_simulate_small_run():
    with tempfile.TemporaryDirectory() as tmpdir:
        output = Path(tmpdir) / "events.jsonl"
        count = simulate(
            num_players=50,
            start_date="2026-01-01",
            end_date="2026-01-14",
            output_path=output,
            seed=123,
        )
        assert count > 0
        assert output.exists()

        # verify all lines are valid JSON
        lines = output.read_text().strip().splitlines()
        assert len(lines) == count
        for line in lines[:100]:
            ev = json.loads(line)
            assert "event_name" in ev

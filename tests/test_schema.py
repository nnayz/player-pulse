"""Tests for Pydantic event schema validation."""

from datetime import UTC, datetime

import pytest

from player_pulse.schema.events import (
    IAPCompleted,
    LevelCompleted,
    PlayerRegistered,
    SessionEnd,
    SessionStart,
    TutorialStep,
)


def make_base(event_name: str) -> dict:
    return {
        "event_id": "evt-001",
        "player_id": "player-001",
        "event_name": event_name,
        "event_timestamp": datetime(2026, 1, 15, 12, 0, 0, tzinfo=UTC),
        "session_id": "sess-001",
        "app_version": "1.2.0",
        "platform": "ios",
        "country": "US",
    }


def test_player_registered_valid():
    ev = PlayerRegistered(**make_base("player_registered"),
                          acquisition_channel="organic_search",
                          device="iPhone 15")
    assert ev.event_name == "player_registered"
    assert ev.acquisition_channel == "organic_search"


def test_player_registered_invalid_channel():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        PlayerRegistered(**make_base("player_registered"),
                         acquisition_channel="tiktok_ad",
                         device="iPhone 15")


def test_session_end_negative_duration():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        SessionEnd(**make_base("session_end"), duration_seconds=-1)


def test_session_end_zero_duration():
    ev = SessionEnd(**make_base("session_end"), duration_seconds=0)
    assert ev.duration_seconds == 0


def test_level_completed_valid():
    ev = LevelCompleted(**make_base("level_completed"),
                        level_id=5, score=12345, time_seconds=300)
    assert ev.level_id == 5
    assert ev.score == 12345


def test_tutorial_step_bounds():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        TutorialStep(**make_base("tutorial_step"), step_number=11, completed=True)


def test_iap_completed_valid():
    ev = IAPCompleted(**make_base("iap_completed"),
                      offer_id="starter_pack",
                      price_usd=1.99,
                      transaction_id="txn-abc-123")
    assert ev.price_usd == 1.99


def test_platform_validation():
    from pydantic import ValidationError
    base = make_base("session_start")
    base["platform"] = "windows"
    with pytest.raises(ValidationError):
        SessionStart(**base)

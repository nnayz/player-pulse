"""Core event generation logic for Empire Clash simulation."""

from __future__ import annotations

import random
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import numpy as np

from player_pulse.generator.personas import Persona

# Offer catalog
OFFERS = [
    {"offer_id": "starter_pack", "price_usd": 1.99},
    {"offer_id": "coin_bundle_small", "price_usd": 2.99},
    {"offer_id": "coin_bundle_medium", "price_usd": 9.99},
    {"offer_id": "coin_bundle_large", "price_usd": 19.99},
    {"offer_id": "vip_week", "price_usd": 4.99},
    {"offer_id": "vip_month", "price_usd": 14.99},
    {"offer_id": "battle_pass", "price_usd": 9.99},
    {"offer_id": "gem_chest", "price_usd": 29.99},
    {"offer_id": "gem_mega_chest", "price_usd": 49.99},
    {"offer_id": "founders_bundle", "price_usd": 99.99},
]

PLATFORMS = ["ios", "android", "pc"]
PLATFORM_WEIGHTS = [0.45, 0.45, 0.10]

COUNTRIES = [
    "US", "GB", "DE", "FR", "CA", "AU", "JP", "KR", "BR", "MX",
    "IN", "ID", "PH", "TH", "TR", "PL", "IT", "ES", "NL", "SE",
]
COUNTRY_WEIGHTS = [
    0.20, 0.08, 0.07, 0.06, 0.05, 0.04, 0.05, 0.04, 0.04, 0.04,
    0.05, 0.03, 0.03, 0.03, 0.03, 0.02, 0.03, 0.03, 0.02, 0.02,
]

ACQUISITION_CHANNELS = [
    "organic_search", "paid_social", "referral", "influencer", "app_store_browse"
]
CHANNEL_WEIGHTS = [0.35, 0.25, 0.15, 0.10, 0.15]

APP_VERSIONS = ["1.0.0", "1.0.1", "1.1.0", "1.2.0", "1.2.1"]
VERSION_WEIGHTS = [0.05, 0.10, 0.25, 0.40, 0.20]

DEVICES = [
    "iPhone 15", "iPhone 14", "Samsung Galaxy S24", "Pixel 8", "iPad Pro",
    "OnePlus 12", "Xiaomi 14", "PC/Windows", "PC/Mac",
]

LEVEL_DIFFICULTIES = ["easy", "normal", "hard", "expert"]
DIFF_WEIGHTS = [0.30, 0.40, 0.20, 0.10]

# 6-hour IAP blackout window (broken tracking simulation)
# deliberately injected to test the validation layer — see docs/event_schema.md
IAP_BLACKOUT_START = datetime(2026, 3, 14, 2, 0, 0, tzinfo=UTC)
IAP_BLACKOUT_END = datetime(2026, 3, 14, 8, 0, 0, tzinfo=UTC)


def new_id() -> str:
    return str(uuid.uuid4())


def _base(player_id: str, event_name: str, ts: datetime, session_id: str) -> dict[str, Any]:
    return {
        "event_id": new_id(),
        "player_id": player_id,
        "event_name": event_name,
        "event_timestamp": ts.isoformat(),
        "session_id": session_id,
        "app_version": random.choices(APP_VERSIONS, VERSION_WEIGHTS)[0],
        "platform": random.choices(PLATFORMS, PLATFORM_WEIGHTS)[0],
        "country": random.choices(COUNTRIES, COUNTRY_WEIGHTS)[0],
    }


def generate_registration_event(
    player_id: str, ts: datetime, session_id: str
) -> dict[str, Any]:
    ev = _base(player_id, "player_registered", ts, session_id)
    ev["acquisition_channel"] = random.choices(ACQUISITION_CHANNELS, CHANNEL_WEIGHTS)[0]
    ev["device"] = random.choice(DEVICES)
    return ev


def generate_session_events(
    player_id: str,
    session_id: str,
    start_ts: datetime,
    persona: Persona,
    current_level: int,
    is_first_session: bool,
    tutorial_step: int,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    ts = start_ts

    events.append(_base(player_id, "session_start", ts, session_id))

    # tutorial steps (first session)
    if is_first_session and tutorial_step < 10:
        for step in range(tutorial_step + 1, 11):
            ts += timedelta(seconds=random.randint(30, 120))
            ev = _base(player_id, "tutorial_step", ts, session_id)
            ev["step_number"] = step
            completed = random.random() < persona.tutorial_completion_prob
            ev["completed"] = completed
            events.append(ev)
            if not completed:
                break

    # gameplay levels
    levels_this_session = max(1, int(np.random.poisson(3)))
    for _ in range(levels_this_session):
        ts += timedelta(seconds=random.randint(60, 300))
        ev_start = _base(player_id, "level_started", ts, session_id)
        ev_start["level_id"] = min(current_level, persona.max_level)
        ev_start["difficulty"] = random.choices(LEVEL_DIFFICULTIES, DIFF_WEIGHTS)[0]
        events.append(ev_start)

        play_time = random.randint(120, 600)
        ts += timedelta(seconds=play_time)
        if random.random() < 0.65:
            ev_end = _base(player_id, "level_completed", ts, session_id)
            ev_end["level_id"] = ev_start["level_id"]
            ev_end["score"] = random.randint(1000, 50000)
            ev_end["time_seconds"] = play_time
            events.append(ev_end)
            current_level = min(current_level + 1, persona.max_level)
        else:
            ev_fail = _base(player_id, "level_failed", ts, session_id)
            ev_fail["level_id"] = ev_start["level_id"]
            ev_fail["reason"] = random.choice(["time_out", "lives_depleted", "quit", "disconnect"])
            events.append(ev_fail)

    # ads
    if random.random() < persona.ad_probability:
        ts += timedelta(seconds=random.randint(30, 120))
        ev_ad = _base(player_id, "ad_watched", ts, session_id)
        ev_ad["placement"] = random.choice(["interstitial", "rewarded", "banner", "offerwall"])
        ev_ad["reward_type"] = random.choice(["coins", "lives", "boost", "none"])
        events.append(ev_ad)

    # IAP
    if persona.spend_probability > 0 and random.random() < persona.spend_probability:
        ts += timedelta(seconds=random.randint(10, 60))
        offer = random.choice(OFFERS)
        # apply price noise based on persona
        price = max(0.99, round(
            np.random.normal(persona.iap_price[0], persona.iap_price[1]), 2
        ))
        # snap to nearest offer price with some probability
        if random.random() < 0.7:
            price = offer["price_usd"]

        # skip iap_completed during blackout window
        in_blackout = IAP_BLACKOUT_START <= ts <= IAP_BLACKOUT_END

        ev_init = _base(player_id, "iap_initiated", ts, session_id)
        ev_init["offer_id"] = offer["offer_id"]
        ev_init["price_usd"] = price
        ev_init["currency"] = "USD"
        events.append(ev_init)

        ts += timedelta(seconds=random.randint(5, 30))
        if random.random() < 0.92 and not in_blackout:
            ev_comp = _base(player_id, "iap_completed", ts, session_id)
            ev_comp["offer_id"] = offer["offer_id"]
            ev_comp["price_usd"] = price
            ev_comp["transaction_id"] = new_id()
            events.append(ev_comp)
        elif random.random() < 0.5 or in_blackout:
            ev_fail = _base(player_id, "iap_failed", ts, session_id)
            ev_fail["offer_id"] = offer["offer_id"]
            ev_fail["reason"] = random.choice(
                ["payment_declined", "network_error", "cancelled", "fraud_check"]
            )
            events.append(ev_fail)

    # friend invite (low frequency)
    if random.random() < persona.invite_probability:
        ts += timedelta(seconds=random.randint(30, 120))
        ev_inv = _base(player_id, "friend_invited", ts, session_id)
        ev_inv["channel"] = random.choice(["whatsapp", "sms", "email", "in_game", "social"])
        events.append(ev_inv)

    # session end
    duration = int((ts - start_ts).total_seconds())
    ts += timedelta(seconds=random.randint(10, 60))
    ev_end = _base(player_id, "session_end", ts, session_id)
    ev_end["duration_seconds"] = max(0, duration)
    events.append(ev_end)

    return events


def inject_data_quality_issues(
    events: list[dict[str, Any]], rng: random.Random
) -> list[dict[str, Any]]:
    """Deliberately corrupt a small fraction of events to test the validation layer."""
    result = []
    seen_ids: set[str] = set()
    duplicate_candidates: list[dict[str, Any]] = []

    for ev in events:
        r = rng.random()

        # ~0.5% missing required fields
        if r < 0.005:
            corrupted = dict(ev)
            field_to_remove = rng.choice(["player_id", "session_id", "event_name", "country"])
            corrupted.pop(field_to_remove, None)
            result.append(corrupted)
            continue

        # ~0.2% malformed timestamps
        if r < 0.007:
            corrupted = dict(ev)
            corrupted["event_timestamp"] = "not-a-timestamp"
            result.append(corrupted)
            continue

        # ~0.1% duplicate event_ids (collect candidates, inject later)
        if r < 0.008 and len(duplicate_candidates) < 500:
            duplicate_candidates.append(ev)

        result.append(ev)
        seen_ids.add(ev.get("event_id", ""))

    # inject duplicates
    for dup in duplicate_candidates:
        insert_pos = rng.randint(0, len(result))
        result.insert(insert_pos, dict(dup))

    return result

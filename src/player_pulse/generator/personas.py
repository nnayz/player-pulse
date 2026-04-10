"""Player persona definitions for Empire Clash simulation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

PersonaName = Literal["whale", "dolphin", "minnow", "f2p_engaged", "f2p_casual", "churner"]

PERSONA_DISTRIBUTION: dict[PersonaName, float] = {
    "whale": 0.02,
    "dolphin": 0.08,
    "minnow": 0.20,
    "f2p_engaged": 0.40,
    "f2p_casual": 0.20,
    "churner": 0.10,  # tuned after looking at industry benchmarks
}


@dataclass
class Persona:
    name: PersonaName
    # sessions per active day (mean, std)
    sessions_per_day: tuple[float, float]
    # session duration in seconds (mean, std)
    session_duration: tuple[float, float]
    # probability of spending on any given session
    spend_probability: float
    # IAP price distribution (mean, std) in USD
    iap_price: tuple[float, float]
    # churn probability per day after registration
    daily_churn_prob: float
    # probability of watching an ad per session
    ad_probability: float
    # max level reachable within first 90 days
    max_level: int
    # probability of completing tutorial
    tutorial_completion_prob: float
    # probability of inviting a friend (per session)
    invite_probability: float


PERSONAS: dict[PersonaName, Persona] = {
    "whale": Persona(
        name="whale",
        sessions_per_day=(4.0, 1.0),
        session_duration=(2400, 600),
        spend_probability=0.08,
        iap_price=(24.99, 15.0),
        daily_churn_prob=0.002,
        ad_probability=0.1,
        max_level=80,
        tutorial_completion_prob=0.99,
        invite_probability=0.03,
    ),
    "dolphin": Persona(
        name="dolphin",
        sessions_per_day=(3.0, 1.0),
        session_duration=(1800, 400),
        spend_probability=0.03,
        iap_price=(9.99, 5.0),
        daily_churn_prob=0.005,
        ad_probability=0.2,
        max_level=60,
        tutorial_completion_prob=0.97,
        invite_probability=0.02,
    ),
    "minnow": Persona(
        name="minnow",
        sessions_per_day=(2.0, 0.8),
        session_duration=(1200, 300),
        spend_probability=0.01,
        iap_price=(2.99, 1.5),
        daily_churn_prob=0.01,
        ad_probability=0.4,
        max_level=40,
        tutorial_completion_prob=0.92,
        invite_probability=0.015,
    ),
    "f2p_engaged": Persona(
        name="f2p_engaged",
        sessions_per_day=(2.5, 0.8),
        session_duration=(1500, 400),
        spend_probability=0.0,
        iap_price=(0.0, 0.0),
        daily_churn_prob=0.008,
        ad_probability=0.6,
        max_level=50,
        tutorial_completion_prob=0.90,
        invite_probability=0.02,
    ),
    "f2p_casual": Persona(
        name="f2p_casual",
        sessions_per_day=(0.8, 0.4),
        session_duration=(900, 300),
        spend_probability=0.0,
        iap_price=(0.0, 0.0),
        daily_churn_prob=0.02,
        ad_probability=0.3,
        max_level=25,
        tutorial_completion_prob=0.75,
        invite_probability=0.005,
    ),
    "churner": Persona(
        name="churner",
        sessions_per_day=(1.5, 0.5),
        session_duration=(600, 200),
        spend_probability=0.0,
        iap_price=(0.0, 0.0),
        daily_churn_prob=0.15,  # high — drops off fast
        ad_probability=0.2,
        max_level=10,
        tutorial_completion_prob=0.50,
        invite_probability=0.001,
    ),
}

"""Pydantic v2 models for all Empire Clash event types."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BaseEvent(BaseModel):
    event_id: str
    player_id: str
    event_name: str
    event_timestamp: datetime
    session_id: str
    app_version: str
    platform: Literal["ios", "android", "pc"]
    country: str


class PlayerRegistered(BaseEvent):
    event_name: Literal["player_registered"] = "player_registered"
    acquisition_channel: Literal[
        "organic_search", "paid_social", "referral", "influencer", "app_store_browse"
    ]
    device: str


class SessionStart(BaseEvent):
    event_name: Literal["session_start"] = "session_start"


class SessionEnd(BaseEvent):
    event_name: Literal["session_end"] = "session_end"
    duration_seconds: int = Field(ge=0)


class LevelStarted(BaseEvent):
    event_name: Literal["level_started"] = "level_started"
    level_id: int = Field(ge=1)
    difficulty: Literal["easy", "normal", "hard", "expert"]


class LevelCompleted(BaseEvent):
    event_name: Literal["level_completed"] = "level_completed"
    level_id: int = Field(ge=1)
    score: int = Field(ge=0)
    time_seconds: int = Field(ge=0)


class LevelFailed(BaseEvent):
    event_name: Literal["level_failed"] = "level_failed"
    level_id: int = Field(ge=1)
    reason: Literal["time_out", "lives_depleted", "quit", "disconnect"]


class TutorialStep(BaseEvent):
    event_name: Literal["tutorial_step"] = "tutorial_step"
    step_number: int = Field(ge=1, le=10)
    completed: bool


class IAPInitiated(BaseEvent):
    event_name: Literal["iap_initiated"] = "iap_initiated"
    offer_id: str
    price_usd: float = Field(ge=0.0)
    currency: str = Field(max_length=3)


class IAPCompleted(BaseEvent):
    event_name: Literal["iap_completed"] = "iap_completed"
    offer_id: str
    price_usd: float = Field(ge=0.0)
    transaction_id: str


class IAPFailed(BaseEvent):
    event_name: Literal["iap_failed"] = "iap_failed"
    offer_id: str
    reason: Literal["payment_declined", "network_error", "cancelled", "fraud_check"]


class AdWatched(BaseEvent):
    event_name: Literal["ad_watched"] = "ad_watched"
    placement: Literal["interstitial", "rewarded", "banner", "offerwall"]
    reward_type: Literal["coins", "lives", "boost", "none"] | None = None


class FriendInvited(BaseEvent):
    event_name: Literal["friend_invited"] = "friend_invited"
    channel: Literal["whatsapp", "sms", "email", "in_game", "social"]


class PlayerChurned(BaseEvent):
    event_name: Literal["player_churned"] = "player_churned"


# union type for type-narrowing in ETL
AnyEvent = (
    PlayerRegistered
    | SessionStart
    | SessionEnd
    | LevelStarted
    | LevelCompleted
    | LevelFailed
    | TutorialStep
    | IAPInitiated
    | IAPCompleted
    | IAPFailed
    | AdWatched
    | FriendInvited
    | PlayerChurned
)

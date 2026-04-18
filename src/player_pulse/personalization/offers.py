"""Rule-based offer recommender per player segment."""

from __future__ import annotations

from typing import NamedTuple


class Offer(NamedTuple):
    offer_id: str
    title: str
    description: str
    price_usd: float
    priority: int


SEGMENT_OFFERS: dict[int, list[Offer]] = {
    # High-Value Active — push premium bundles
    0: [
        Offer("gem_mega_chest", "Mega Gem Chest", "1500 gems + exclusive hero skin", 49.99, 1),
        Offer("vip_month", "VIP Monthly Pass", "Daily bonuses + exclusive content", 14.99, 2),
        Offer("battle_pass", "Season Battle Pass", "100 tiers of exclusive rewards", 9.99, 3),
    ],
    # Casual Freeloader — low-friction conversion offers
    1: [
        Offer("starter_pack", "Starter Pack", "Best value for new players — 500 gems + 10 lives", 1.99, 1),
        Offer("coin_bundle_small", "Small Coin Bundle", "100 extra moves this week", 2.99, 2),
        Offer("vip_week", "VIP Week Trial", "Try VIP free for 3 days, then $4.99/week", 4.99, 3),
    ],
    # Lapsed Spender — win-back offers
    2: [
        Offer("coin_bundle_medium", "Welcome Back Bundle", "We missed you! 300 gems + 50% off next purchase", 9.99, 1),
        Offer("vip_week", "VIP Re-activation", "All your VIP perks back for just a week", 4.99, 2),
        Offer("coin_bundle_large", "Comeback Package", "Double coins to get back up to speed", 19.99, 3),
    ],
    # New Uncertain — tutorial boosters
    3: [
        Offer("starter_pack", "New Player Bundle", "Everything you need to beat level 10", 1.99, 1),
        Offer("coin_bundle_small", "Level Booster", "Skip the grind, jump ahead 5 levels", 2.99, 2),
    ],
}


def get_offers_for_segment(segment_id: int) -> list[Offer]:
    return SEGMENT_OFFERS.get(segment_id, SEGMENT_OFFERS[1])


def get_offers_for_player(
    player_id: str,
    segment_id: int,
    already_purchased: list[str] | None = None,
) -> list[Offer]:
    offers = get_offers_for_segment(segment_id)
    if already_purchased:
        offers = [o for o in offers if o.offer_id not in already_purchased]
    return sorted(offers, key=lambda o: o.priority)

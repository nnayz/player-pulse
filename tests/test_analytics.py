"""Tests for analytics functions (require a populated DuckDB)."""

import pytest

# most analytics tests require a fully populated DB which we don't set up in unit tests
# these are integration tests — mark them accordingly

pytestmark = pytest.mark.integration


def test_retention_module_importable():
    from player_pulse.analytics.retention import get_retention_by_channel, get_retention_by_cohort
    assert callable(get_retention_by_cohort)
    assert callable(get_retention_by_channel)


def test_funnel_module_importable():
    from player_pulse.analytics.funnels import get_purchase_funnel, get_tutorial_funnel
    assert callable(get_tutorial_funnel)
    assert callable(get_purchase_funnel)


def test_monetization_module_importable():
    from player_pulse.analytics.monetization import get_revenue_summary, get_top_offers
    assert callable(get_revenue_summary)
    assert callable(get_top_offers)


def test_segmentation_module_importable():
    from player_pulse.personalization.segmentation import run_segmentation
    assert callable(run_segmentation)


def test_offers_module():
    from player_pulse.personalization.offers import SEGMENT_LABELS, get_offers_for_segment
    assert len(SEGMENT_LABELS) == 4
    offers = get_offers_for_segment(0)
    assert len(offers) > 0
    assert all(hasattr(o, "offer_id") for o in offers)

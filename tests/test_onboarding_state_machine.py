"""Sanity tests for the onboarding state constants used by the router's
dispatch logic — guards against typos causing silent state-machine breaks."""
from app.services.onboarding_service import (
    STATE_ASK_INDUSTRIES,
    STATE_ASK_INTERESTS,
    STATE_ASK_NAME,
    STATE_ASK_NOTIFICATIONS,
    STATE_ASK_SCHEDULE,
    STATE_DONE,
    STATE_NOT_STARTED,
)


def test_states_are_unique():
    states = [
        STATE_NOT_STARTED, STATE_ASK_NAME, STATE_ASK_INTERESTS,
        STATE_ASK_INDUSTRIES, STATE_ASK_SCHEDULE, STATE_ASK_NOTIFICATIONS, STATE_DONE,
    ]
    assert len(states) == len(set(states))

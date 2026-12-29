"""Adaptation: how feedback changes the minimum outdoor temperature.

This package is plain Python. It imports nothing from Home Assistant and uses
no clock of its own: every function takes the present time and returns a new
state, so each rule can be tested with fixed inputs.
"""

from .models import (
    FEEDBACK_WINDOW,
    MAX_EVENTS,
    RATINGS_NEEDED,
    STEP,
    AdaptationEvent,
    AdaptationState,
    ChangeReason,
    FeedbackError,
    FeedbackStatus,
    FeedbackView,
    Recommendation,
    SupersededError,
)
from .rules import (
    airing,
    feedback_view,
    rebase,
    recover,
    reset,
    submit_too_cold,
    track,
)

__all__ = [
    "FEEDBACK_WINDOW",
    "MAX_EVENTS",
    "RATINGS_NEEDED",
    "STEP",
    "AdaptationEvent",
    "AdaptationState",
    "ChangeReason",
    "FeedbackError",
    "FeedbackStatus",
    "FeedbackView",
    "Recommendation",
    "SupersededError",
    "airing",
    "feedback_view",
    "rebase",
    "recover",
    "reset",
    "submit_too_cold",
    "track",
]

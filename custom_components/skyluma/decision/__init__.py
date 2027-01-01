"""Decision engine: turns a context snapshot into an explained recommendation.

This package is plain Python. It imports nothing from Home Assistant and uses
no clock of its own, so the same snapshot and thresholds always give the same
decision.
"""

from .explanation import (
    DIRECT_PHRASES,
    FAHRENHEIT,
    PHRASES,
    explain,
    summarize_decision,
)
from .models import Airing, Decision, ReasonCode, VentilationThresholds, Verdict
from .ventilation import (
    DEFAULT_THRESHOLDS,
    absolute_humidity,
    evaluate_ventilation,
)

__all__ = [
    "DEFAULT_THRESHOLDS",
    "DIRECT_PHRASES",
    "FAHRENHEIT",
    "PHRASES",
    "Airing",
    "Decision",
    "ReasonCode",
    "VentilationThresholds",
    "Verdict",
    "absolute_humidity",
    "evaluate_ventilation",
    "explain",
    "summarize_decision",
]

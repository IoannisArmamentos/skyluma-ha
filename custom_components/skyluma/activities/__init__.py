"""Activities judged from the weather forecast: suitable times and the reasons.

This package is plain Python. It imports nothing from Home Assistant, and it
asks for nothing: everything is worked out from the forecasts already here.
"""

from .activity import ActivityPlan, read_forecast, summarize
from .explanation import (
    PHRASES,
    Units,
    bring_laundry_in,
    explain_laundry,
    laundry_on,
    summarize_laundry,
)
from .laundry import LaundryPlan, first_to_spoil, plan_laundry
from .motorcycle import (
    MotorcyclePlan,
    Precipitation,
    plan_motorcycle,
    remember_precipitation,
)
from .motorcycle_explanation import (
    PHRASES as MOTORCYCLE_PHRASES,
    explain_motorcycle,
    motorcycle_on,
    summarize_motorcycle,
)
from .plan import Finding, HourVerdict, Level, Plan, Window
from .ventilation import VentilationPlan, plan_ventilation
from .ventilation_explanation import (
    PHRASES as VENTILATION_PHRASES,
    explain_ventilation,
    summarize_ventilation,
    ventilation_on,
)

__all__ = [
    "MOTORCYCLE_PHRASES",
    "PHRASES",
    "VENTILATION_PHRASES",
    "ActivityPlan",
    "Finding",
    "HourVerdict",
    "LaundryPlan",
    "Level",
    "MotorcyclePlan",
    "Plan",
    "Precipitation",
    "Units",
    "VentilationPlan",
    "Window",
    "bring_laundry_in",
    "explain_laundry",
    "explain_motorcycle",
    "explain_ventilation",
    "first_to_spoil",
    "laundry_on",
    "motorcycle_on",
    "plan_laundry",
    "plan_motorcycle",
    "plan_ventilation",
    "read_forecast",
    "remember_precipitation",
    "summarize",
    "summarize_laundry",
    "summarize_motorcycle",
    "summarize_ventilation",
    "ventilation_on",
]

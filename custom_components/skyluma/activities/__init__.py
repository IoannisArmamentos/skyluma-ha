"""Activities judged from the weather forecast: suitable times and the reasons.

This package is plain Python. It imports nothing from Home Assistant, and it
asks for nothing: everything is worked out from the forecast already here.
"""

from .explanation import PHRASES, Units, explain_laundry, summarize_laundry
from .laundry import LaundryPlan, plan_laundry, summarize
from .plan import Finding, HourVerdict, Level, Plan, StartNow, Window

__all__ = [
    "PHRASES",
    "Finding",
    "HourVerdict",
    "LaundryPlan",
    "Level",
    "Plan",
    "StartNow",
    "Units",
    "Window",
    "explain_laundry",
    "plan_laundry",
    "summarize",
    "summarize_laundry",
]

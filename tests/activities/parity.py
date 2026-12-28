"""Comparing an activity's plan with what the SkyLuma web application's engine says.

The application names some things otherwise; nothing else is translated.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from custom_components.skyluma.activities import (
    ActivityPlan,
    Finding,
    HourVerdict,
    Plan,
    Window,
    plan_laundry,
    plan_motorcycle,
)
from custom_components.skyluma.activities.conditions import weather_type
from custom_components.skyluma.context import OutdoorData
from custom_components.skyluma.models import EnvironmentData, WeatherData

# The application's names for what is called otherwise here.
_NAMES = {
    "radiation": "solar_radiation",
    # Named for what the forecast says, not for what a road may be like.
    "wet_road": "recent_rain",
    "ice": "near_freezing",
    "air": "air_quality",
}
PLANS: dict[str, Callable[..., ActivityPlan]] = {
    "laundry": plan_laundry,
    "motorcycle": plan_motorcycle,
}


def _name(text: str) -> str:
    text = text.replace("-", "_")
    return _NAMES.get(text, text)


def _instant(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


def _finding(finding: Finding) -> dict[str, Any]:
    return {
        "kind": finding.kind,
        "level": finding.level.value,
        "value": finding.value,
        "chance": finding.chance,
        "amount": finding.amount,
        "condition": finding.condition,
        "scale": finding.scale,
        "category": finding.category,
    }


def _theirs(finding: dict[str, Any]) -> dict[str, Any]:
    condition = finding["condition"]
    return {
        "scale": None,
        "category": None,
        **finding,
        "kind": _name(finding["kind"]),
        "level": _name(finding["level"]),
        "condition": None if condition is None else _name(condition),
    }


def _hour(hour: HourVerdict) -> dict[str, Any]:
    return {
        "time": hour.time,
        "level": hour.level.value,
        "findings": [_finding(finding) for finding in hour.findings],
        "unchecked": list(hour.unchecked),
        "missing": list(hour.missing),
        "night": hour.night,
    }


def _window(window: Window | None, now: datetime) -> dict[str, Any] | None:
    if window is None:
        return None
    return {
        # The application lets a window under way start at the present.
        "start": max(window.start, now),
        "end": window.end,
        "level": window.level.value,
        "findings": [_finding(finding) for finding in window.findings],
        "unchecked": list(window.unchecked),
        "dry": window.dry,
    }


def _their_window(window: dict[str, Any] | None) -> dict[str, Any] | None:
    if window is None:
        return None
    return {
        "start": _instant(window["start"]),
        "end": _instant(window["end"]),
        "level": _name(window["level"]),
        "findings": [_theirs(finding) for finding in window["findings"]],
        "unchecked": [_name(name) for name in window["unchecked"]],
        "dry": window["dry"],
    }


def ours(plan: Plan, now: datetime) -> dict[str, Any]:
    """Return a plan in the form the application's answer is compared in."""
    return {
        "hours": [_hour(hour) for hour in plan.hours],
        "windows": [_window(window, now) for window in plan.windows],
        "best": _window(plan.best, now),
        "limiting": [_finding(finding) for finding in plan.limiting],
        "unknownHours": plan.unknown_hours,
        "hoursConsidered": plan.hours_considered,
        "unchecked": list(plan.unchecked),
        "missing": list(plan.missing),
    }


def theirs(expected: dict[str, Any]) -> dict[str, Any]:
    """Return the application's answer with this integration's names."""
    return {
        "hours": [
            {
                "time": _instant(hour["time"]),
                "level": _name(hour["level"]),
                "findings": [_theirs(finding) for finding in hour["findings"]],
                "unchecked": [_name(name) for name in hour["unchecked"]],
                "missing": hour["missing"],
                "night": hour["night"],
            }
            for hour in expected["hours"]
        ],
        "windows": [_their_window(window) for window in expected["windows"]],
        "best": _their_window(expected["best"]),
        "limiting": [_theirs(finding) for finding in expected["limiting"]],
        "unknownHours": expected["unknownHours"],
        "hoursConsidered": expected["hoursConsidered"],
        "unchecked": [_name(name) for name in expected["unchecked"]],
        "missing": expected["missing"],
    }


def planned(case: dict[str, Any], activity: str = "laundry") -> tuple[Plan, datetime]:
    """Return the plan for a case, and its moment."""
    now = _instant(case["now"])
    weather = WeatherData.from_api(case["weather"])
    air = case.get("environment")
    found = PLANS[activity](
        now=now,
        outdoor=OutdoorData(
            weather=weather,
            weather_received_at=now,
            environment=None if air is None else EnvironmentData.from_api(air),
            environment_received_at=None if air is None else now,
        ),
        zone=None if weather.timezone is None else ZoneInfo(weather.timezone),
        # The application falls back on the zone of the machine it runs on,
        # which was UTC when the expected answers were made.
        local_zone=UTC,
    )
    assert found.plan is not None
    return found.plan, now


def weather_types(case: dict[str, Any], expected: dict[str, Any]) -> list[Any]:
    """Return (ours, theirs) for the weather type of every hour that differs."""
    codes = {
        _instant(hour["time"]): (hour["icon"], hour["conditionId"])
        for hour in case["weather"]["hourly"]
    }
    differing = []
    for hour in expected["hours"]:
        their = None if hour["condition"] == "unknown" else _name(hour["condition"])
        our = weather_type(*codes[_instant(hour["time"])])
        if our != their:
            differing.append((codes[_instant(hour["time"])], our, their))
    return differing

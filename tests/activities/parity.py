"""Comparing an activity's plan with what the SkyLuma web application's engine says.

The application names some things otherwise; nothing else is translated.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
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
    read_forecast,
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
HOUR = timedelta(hours=1)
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
    forecast = read_forecast(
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
    found = PLANS[activity](forecast)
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


def _rainy(entry: dict[str, Any]) -> bool | None:
    """Return whether an hour of the answer was wet, None when it is not settled."""
    kind = weather_type(entry["icon"], entry["conditionId"])
    amount = entry["precipitationAmount"]
    if kind in ("snow", "snow_showers", "sleet", "freezing_rain", "freezing_drizzle"):
        return True
    if amount is not None and amount >= 0.1:
        return True
    return None if amount is None or kind in ("rain", "rain_showers") else False


def divergence(
    case: dict[str, Any], mine: dict[str, Any], their: dict[str, Any]
) -> set[str]:
    """Return which documented differences make two verdicts on an hour differ.

    Each is looked for in the forecast itself. "unexplained" is among them
    when a finding or a check differs that none of them accounts for.
    """
    entries = {_instant(hour["time"]): hour for hour in case["weather"]["hourly"]}
    entry = entries[mine["time"]]
    before = [
        _rainy(found) if (found := entries.get(mine["time"] - back * HOUR)) else None
        for back in (1, 2, 3)
    ]
    wind, gusts = entry["windSpeed"], entry["windGusts"]
    kind = weather_type(entry["icon"], entry["conditionId"])
    air = entry["temperature"]
    cold = air is not None and air <= 3
    zoned = any(
        case["weather"][name] is not None for name in ("timezone", "utcOffsetSeconds")
    )
    allowed = {
        "wind": {"wind", "gusts"}
        if wind is not None and wind >= 14 and (gusts is None or gusts < wind)
        else set(),
        "wind_gusts_unknown": {"wind_gusts_unknown"}
        if wind is not None and 9 <= wind < 14 and gusts is None
        else set(),
        "ice_possible": {"near_freezing", "ice_possible"}
        if cold and (True in before or _rainy(entry))
        else set(),
        "rain_uncertain": {"rain_uncertain"}
        if kind in ("rain", "rain_showers")
        else set(),
        "fog_visibility": {"visibility"}
        if kind in ("fog", "mist") and entry["visibility"] is None
        else set(),
        "recent_rain": {"recent_rain"} if cold or before != [False] * 3 else set(),
        "daylight_without_zone": set() if zoned else {"daylight", "dark"},
    }

    def parts(hour: dict[str, Any]) -> list[Any]:
        return [*hour["findings"], *hour["unchecked"], *hour["missing"]]

    a, b = parts(mine), parts(their)
    differing = {
        part if isinstance(part, str) else part["kind"]
        for part in [
            *(one for one in a if one not in b),
            *(one for one in b if one not in a),
        ]
    }
    named = {name for name, kinds in allowed.items() if kinds & differing}
    left = differing.difference(*allowed.values())
    same = mine["night"] == their["night"] and (
        differing or mine["level"] == their["level"]
    )
    return named if not left and same else {*named, "unexplained"}

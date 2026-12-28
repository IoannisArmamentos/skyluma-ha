"""The riding rules, at their limits."""

from typing import Any

import pytest

from custom_components.skyluma.activities import Level
from custom_components.skyluma.activities.motorcycle import Amounts

from .data import HOUR, START, kinds
from .riding import DRY_BEFORE, air, rate

UNFAVOURABLE, LESS = "unfavourable", "less_favourable"


def test_everything_passes() -> None:
    verdict = rate()
    assert verdict.level is Level.FAVOURABLE
    assert verdict.findings == verdict.unchecked == verdict.missing == ()
    assert verdict.dry


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"precipitationAmount": 0.09}, []),
        ({"precipitationAmount": 0.1}, [f"rain:{LESS}"]),
        ({"precipitationAmount": 1.9}, [f"rain:{LESS}"]),
        ({"precipitationAmount": 2}, [f"rain:{UNFAVOURABLE}"]),
        ({"precipitationProbability": 29.9}, []),
        ({"precipitationProbability": 30}, [f"rain:{LESS}"]),
        # A chance alone never makes it unfavourable.
        ({"precipitationProbability": 100}, [f"rain:{LESS}"]),
        ({"temperature": 8}, []),
        ({"temperature": 7.9}, [f"cold_air:{LESS}"]),
        ({"temperature": 3.1}, [f"cold_air:{LESS}"]),
        ({"temperature": 3}, [f"cold_air:{LESS}", f"near_freezing:{LESS}"]),
        ({"feelsLike": 30}, []),
        ({"feelsLike": 30.1}, [f"heat:{LESS}"]),
        ({"feelsLike": 50}, [f"heat:{LESS}"]),
        # Cold by wind chill alone is no rule, only the risk of frostbite.
        ({"feelsLike": -27.9}, []),
        ({"feelsLike": -28}, [f"frostbite:{UNFAVOURABLE}"]),
        ({"windGusts": 13.9}, []),
        ({"windGusts": 14}, [f"gusts:{LESS}"]),
        ({"windGusts": 16.9}, [f"gusts:{LESS}"]),
        ({"windGusts": 17}, [f"gusts:{UNFAVOURABLE}"]),
        ({"visibility": 1000}, []),
        ({"visibility": 999}, [f"visibility:{LESS}"]),
        ({"visibility": 100}, [f"visibility:{LESS}"]),
        ({"visibility": 99}, [f"visibility:{UNFAVOURABLE}"]),
        ({"visibility": 0}, [f"visibility:{UNFAVOURABLE}"]),
        # Humidity, dew point, sunshine and little wind are laundry's.
        ({"humidity": 100, "dewPoint": 15, "solarRadiation": 0, "windSpeed": 0}, []),
    ],
)
def test_limits(values: dict[str, Any], expected: list[str]) -> None:
    assert kinds(rate(**values)) == expected


@pytest.mark.parametrize(
    ("wind", "gusts", "expected"),
    [
        # The two cases in which a wind was called light: it is rated and
        # named by its value.
        (16, None, [f"wind:{LESS}"]),
        (12, 13.9, []),
        (13.9, None, []),
        (14, None, [f"wind:{LESS}"]),
        (17, None, [f"wind:{UNFAVOURABLE}"]),
        # A forecast that contradicts itself is taken at its stronger value.
        (17, 6, [f"wind:{UNFAVOURABLE}"]),
        (14, 14, [f"gusts:{LESS}"]),
        (14, 17, [f"gusts:{UNFAVOURABLE}"]),
    ],
)
def test_wind_is_as_strong_as_the_higher_of_the_two(
    wind: float, gusts: float | None, expected: list[str]
) -> None:
    verdict = rate(windSpeed=wind, windGusts=gusts)
    assert kinds(verdict) == expected
    assert verdict.unchecked == (("gusts",) if gusts is None else ())
    assert (verdict.wind, verdict.gusts) == (wind, gusts)


@pytest.mark.parametrize(
    ("icon", "expected"),
    [
        ("0", None),
        ("3", None),
        ("61", None),  # Rain counts by its amount and chance.
        ("45", None),  # Fog counts by the visibility where it is known.
        ("56", f"freezing_precipitation:{UNFAVOURABLE}"),
        ("66", f"freezing_precipitation:{UNFAVOURABLE}"),
        ("71", f"snow:{UNFAVOURABLE}"),
        ("77", f"snow:{UNFAVOURABLE}"),
        ("85", f"snow:{UNFAVOURABLE}"),
        ("95", f"thunderstorm:{UNFAVOURABLE}"),
        ("99", f"thunderstorm:{UNFAVOURABLE}"),
    ],
)
def test_weather_types_of_open_meteo(icon: str, expected: str | None) -> None:
    assert kinds(rate(icon=icon)) == ([] if expected is None else [expected])


@pytest.mark.parametrize(
    ("number", "expected"),
    [
        (211, f"thunderstorm:{UNFAVOURABLE}"),
        (511, f"freezing_precipitation:{UNFAVOURABLE}"),
        (600, f"snow:{UNFAVOURABLE}"),
        (611, f"snow:{UNFAVOURABLE}"),
        (711, f"smoke:{LESS}"),
        (731, f"dust:{LESS}"),
        (762, f"ash:{UNFAVOURABLE}"),
        (771, f"squall:{LESS}"),
        (781, f"tornado:{UNFAVOURABLE}"),
        (800, None),
    ],
)
def test_weather_types_of_openweather(number: int, expected: str | None) -> None:
    verdict = rate(icon="01d", conditionId=number)
    assert kinds(verdict) == ([] if expected is None else [expected])


def test_fog_counts_when_the_visibility_is_not_known() -> None:
    fog = rate(icon="45", visibility=None)
    assert kinds(fog) == [f"fog:{LESS}"]
    assert fog.unchecked == ()
    mist = rate(icon="50d", conditionId=701, visibility=None)
    assert kinds(mist) == [f"fog:{LESS}"]
    clear = rate(visibility=None)
    assert clear.findings == ()
    assert clear.unchecked == ("visibility",)


@pytest.mark.parametrize(
    ("european", "us", "expected"),
    [
        ("moderate", "unhealthy-for-sensitive-groups", None),
        ("poor", "good", (LESS, "european", "poor")),
        ("very-poor", "good", (UNFAVOURABLE, "european", "very-poor")),
        ("extremely-poor", None, (UNFAVOURABLE, "european", "extremely-poor")),
        ("good", "unhealthy", (LESS, "us", "unhealthy")),
        (None, "very-unhealthy", (UNFAVOURABLE, "us", "very-unhealthy")),
        ("good", "hazardous", (UNFAVOURABLE, "us", "hazardous")),
        # The worse of the two; the European one when they agree.
        ("poor", "hazardous", (UNFAVOURABLE, "us", "hazardous")),
        ("poor", "unhealthy", (LESS, "european", "poor")),
    ],
)
def test_air_quality(
    european: str | None, us: str | None, expected: tuple[str, ...] | None
) -> None:
    verdict = rate(air_quality=air(european, us))
    assert verdict.unchecked == ()
    assert [(f.level.value, f.scale, f.category) for f in verdict.findings] == (
        [] if expected is None else [expected]
    )


def test_air_quality_that_is_not_known() -> None:
    assert rate(air_quality=None).unchecked == ("air_quality",)
    assert rate(air_quality=air(None, None)).unchecked == ("air_quality",)


@pytest.mark.parametrize(
    ("amounts", "found", "unchecked"),
    [
        ({1: 0.0, 2: 0.0, 3: 0.0}, False, False),
        ({1: 0.09, 2: 0.0, 3: 0.0}, False, False),
        ({1: 0.0, 2: 0.0, 3: 0.1}, True, False),
        # Four hours back is too long ago.
        ({1: 0.0, 2: 0.0, 3: 0.0, 4: 5.0}, False, False),
        # Rain in a known hour counts though another is not known.
        ({1: 0.4}, True, False),
        ({1: None, 2: 0.4, 3: 0.0}, True, False),
        # Not known is not dry.
        ({}, False, True),
        ({1: 0.0, 2: 0.0}, False, True),
        ({1: 0.0, 2: None, 3: 0.0}, False, True),
        # Nothing before a gap is looked at.
        ({2: 0.4, 3: 0.0}, False, True),
    ],
)
def test_precipitation_in_the_hours_before(
    amounts: dict[int, float | None], found: bool, unchecked: bool
) -> None:
    before: Amounts = {START - back * HOUR: value for back, value in amounts.items()}
    verdict = rate(amounts=before)
    assert kinds(verdict) == ([f"recent_rain:{LESS}"] if found else [])
    assert verdict.unchecked == (("recent_rain",) if unchecked else ())


def test_rain_now_makes_rain_before_no_separate_reason() -> None:
    verdict = rate(precipitationProbability=40, amounts={START - HOUR: 1.0})
    assert kinds(verdict) == [f"rain:{LESS}"]


def test_dark() -> None:
    assert kinds(rate(dark=True)) == [f"dark:{LESS}"]
    assert rate(dark=None).unchecked == ("daylight",)


@pytest.mark.parametrize(
    ("values", "missing"),
    [
        ({"temperature": None}, ("temperature",)),
        ({"windSpeed": None}, ("wind",)),
        (
            {"precipitationProbability": None, "precipitationAmount": None},
            ("precipitation",),
        ),
        # Not possible as a temperature, so not known.
        ({"temperature": 200}, ("temperature",)),
        ({"windSpeed": -1}, ("wind",)),
    ],
)
def test_needed_data_that_is_missing_is_never_favourable(
    values: dict[str, Any], missing: tuple[str, ...]
) -> None:
    verdict = rate(**values)
    assert verdict.level is Level.UNKNOWN
    assert verdict.missing == missing
    # A known obstacle stays visible.
    assert rate(**{**values, "icon": "95"}).level is Level.UNFAVOURABLE
    # What is only less favourable does not make it known.
    assert rate(**values, dark=True).level is Level.UNKNOWN


def test_missing_precipitation_is_not_dry() -> None:
    nothing = {"precipitationProbability": None, "precipitationAmount": None}
    assert not rate(**nothing).dry
    assert rate(precipitationProbability=None).dry
    assert rate(precipitationAmount=None).dry
    assert not rate(precipitationAmount=0.04).dry
    assert not rate(precipitationProbability=20).dry
    assert not rate(icon="61").dry


def test_apparent_temperature_falls_back_on_the_air() -> None:
    assert kinds(rate(temperature=31, feelsLike=None)) == [f"heat:{LESS}"]
    assert kinds(rate(temperature=31, feelsLike=29)) == []


def test_several_at_once_with_the_unfavourable_first() -> None:
    verdict = rate(
        temperature=2,
        feelsLike=-2,
        precipitationAmount=3,
        windGusts=15,
        visibility=60,
        dark=True,
        amounts=DRY_BEFORE,
        air_quality=air("poor"),
    )
    assert verdict.level is Level.UNFAVOURABLE
    assert kinds(verdict) == [
        f"rain:{UNFAVOURABLE}",
        f"visibility:{UNFAVOURABLE}",
        f"cold_air:{LESS}",
        f"near_freezing:{LESS}",
        f"gusts:{LESS}",
        f"air_quality:{LESS}",
        f"dark:{LESS}",
    ]
    assert verdict.reasons == tuple(name.split(":")[0] for name in kinds(verdict))


def test_optional_data_that_is_missing_is_listed() -> None:
    verdict = rate(
        icon=None,
        windGusts=None,
        visibility=None,
        amounts={},
        air_quality=None,
        dark=None,
    )
    assert verdict.level is Level.FAVOURABLE
    assert verdict.unchecked == (
        "condition",
        "recent_rain",
        "gusts",
        "visibility",
        "air_quality",
        "daylight",
    )

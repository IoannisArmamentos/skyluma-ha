"""Tests for turning a provider's condition code into a weather condition."""

from homeassistant.components.weather import const as weather
import pytest

from custom_components.skyluma.conditions import (
    OPEN_WEATHER_CONDITIONS,
    OPEN_WEATHER_ICONS,
    WMO_CONDITIONS,
    condition,
)

# What Home Assistant accepts as the state of a weather entity.
VALID = {
    value for name, value in vars(weather).items() if name.startswith("ATTR_CONDITION_")
} - {weather.ATTR_CONDITION_CLASS}

# The agreed reading of Open-Meteo's WMO codes.
WMO = {
    "partlycloudy": [2],
    "cloudy": [3],
    "fog": [45, 48],
    # Freezing drizzle and freezing rain (56, 57, 66, 67) included: the
    # nearest condition there is, and no snow is forecast with them.
    "rainy": [51, 53, 55, 56, 57, 61, 63, 66, 67, 80, 81],
    "pouring": [65, 82],
    "snowy": [71, 73, 75, 77, 85, 86],
    "lightning": [95, 97],
    "hail": [96, 99],
}
WMO_CLEAR = [0, 1]

# Every ID on openweathermap.org/weather-conditions, each with its reading.
OPEN_WEATHER = {
    "lightning-rainy": [200, 201, 202, 230, 231, 232],
    "lightning": [210, 211, 212, 221],
    "rainy": [300, 301, 302, 310, 311, 312, 313, 321, 500, 501, 511, 520, 521, 531],
    "pouring": [314, 502, 503, 504, 522],
    "snowy": [600, 601, 602, 620, 621, 622],
    "snowy-rainy": [611, 612, 613, 615, 616],
    "fog": [701, 721, 741],
    "exceptional": [711, 731, 751, 761, 762, 781],
    "windy": [771],
    "partlycloudy": [801, 802],
    "cloudy": [803, 804],
}


def test_the_conditions_are_spelled_as_home_assistant_spells_them() -> None:
    assert len(VALID) == 15
    used = {*WMO_CONDITIONS.values(), *OPEN_WEATHER_CONDITIONS.values()}
    used |= set(OPEN_WEATHER_ICONS.values())
    assert used - {"clear"} <= VALID
    assert {
        condition("openmeteo", "0", None, daytime=daytime) for daytime in (True, False)
    } == {"sunny", "clear-night"}


@pytest.mark.parametrize(
    ("code", "expected"),
    [(code, expected) for expected, codes in WMO.items() for code in codes],
)
@pytest.mark.parametrize("daytime", [True, False, None])
def test_open_meteo_code(code: int, expected: str, daytime: bool | None) -> None:
    assert condition("openmeteo", str(code), None, daytime=daytime) == expected


def test_every_open_meteo_code_is_accounted_for() -> None:
    listed = [code for codes in WMO.values() for code in codes] + WMO_CLEAR
    assert sorted(listed) == sorted(WMO_CONDITIONS)


@pytest.mark.parametrize("code", WMO_CLEAR)
def test_clear_sky_needs_to_know_whether_it_is_day(code: int) -> None:
    assert condition("openmeteo", str(code), None, daytime=True) == "sunny"
    assert condition("openmeteo", str(code), None, daytime=False) == "clear-night"
    # Not knowing is not daylight.
    assert condition("openmeteo", str(code), None, daytime=None) is None


@pytest.mark.parametrize(
    "icon",
    [
        None,
        "",
        "4",
        "100",
        "-1",
        "+3",
        " 3",
        "3 ",
        "3.0",
        "٣",
        "³",
        "abc",
        "10d",
        "68",
        "98",
        "Light rain",
    ],
)
def test_open_meteo_code_that_is_not_known_gives_no_condition(icon: str | None) -> None:
    assert condition("openmeteo", icon, None, daytime=True) is None
    # An OpenWeather condition ID means nothing in an Open-Meteo answer.
    assert condition("openmeteo", icon, 800, daytime=True) is None


@pytest.mark.parametrize(
    ("condition_id", "expected"),
    [(code, expected) for expected, codes in OPEN_WEATHER.items() for code in codes],
)
@pytest.mark.parametrize("icon", ["10d", "10n", None, "50d"])
def test_open_weather_condition_id(
    condition_id: int, expected: str, icon: str | None
) -> None:
    """The ID decides; the picture only stands for a group of them."""
    assert condition("openweather", icon, condition_id, daytime=None) == expected


def test_every_open_weather_id_is_accounted_for() -> None:
    listed = [code for codes in OPEN_WEATHER.values() for code in codes] + [800]
    assert sorted(listed) == sorted(OPEN_WEATHER_CONDITIONS)
    assert len(listed) == 55


@pytest.mark.parametrize(
    ("icon", "daytime", "expected"),
    [
        # The picture's own mark decides, whatever the sun times say.
        ("01d", None, "sunny"),
        ("01d", False, "sunny"),
        ("01n", None, "clear-night"),
        ("01n", True, "clear-night"),
        # Without a mark the sun times are asked.
        (None, True, "sunny"),
        (None, False, "clear-night"),
        (None, None, None),
        ("01", True, "sunny"),
        ("01x", False, "clear-night"),
        ("01x", None, None),
    ],
)
def test_open_weather_clear_sky(
    icon: str | None, daytime: bool | None, expected: str | None
) -> None:
    assert condition("openweather", icon, 800, daytime=daytime) == expected


@pytest.mark.parametrize(
    ("icon", "expected"),
    [
        ("01d", "sunny"),
        ("01n", "clear-night"),
        ("02d", "partlycloudy"),
        ("03n", "partlycloudy"),
        ("04d", "cloudy"),
        ("09d", "rainy"),
        ("10n", "rainy"),
        ("11d", "lightning"),
        ("13d", "snowy"),
        ("50n", "fog"),
    ],
)
def test_open_weather_picture_stands_in_for_a_missing_id(
    icon: str, expected: str
) -> None:
    assert condition("openweather", icon, None, daytime=None) == expected


@pytest.mark.parametrize(
    ("icon", "condition_id"),
    [
        (None, None),
        ("", None),
        ("99d", None),
        ("1d", None),
        ("010d", None),
        ("61", None),
        ("10d", 0),
        ("10d", 199),
        ("10d", 505),
        ("10d", 900),
        ("10d", 906),
        ("10d", -800),
    ],
)
def test_open_weather_code_that_is_not_known_gives_no_condition(
    icon: str | None, condition_id: int | None
) -> None:
    """An ID that is not in the list is not replaced by the picture's group."""
    assert condition("openweather", icon, condition_id, daytime=True) is None


@pytest.mark.parametrize("provider", ["", "metno", "OpenMeteo", "open-meteo"])
def test_unknown_provider_gives_no_condition(provider: str) -> None:
    assert condition(provider, "61", 500, daytime=True) is None
    assert condition(provider, "10d", 500, daytime=True) is None


def test_a_day_is_shown_as_a_day_unless_the_sun_never_rises() -> None:
    """A daily forecast's picture is always the day one."""
    day = {"daytime": True, "whole_day": True}
    polar_night = {"daytime": False, "whole_day": True}
    assert condition("openmeteo", "0", None, **day) == "sunny"
    assert condition("openmeteo", "0", None, **polar_night) == "clear-night"
    assert condition("openweather", "01d", 800, **day) == "sunny"
    assert condition("openweather", "01n", 800, **day) == "sunny"
    assert condition("openweather", "01d", 800, **polar_night) == "clear-night"
    assert condition("openweather", "01d", None, **polar_night) == "clear-night"
    assert condition("openweather", "10d", 500, **polar_night) == "rainy"

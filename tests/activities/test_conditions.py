"""The weather type a provider's code stands for."""

import pytest

from custom_components.skyluma.activities.conditions import weather_type


@pytest.mark.parametrize(
    ("icon", "condition_id", "expected"),
    [
        # Open-Meteo: WMO codes as text.
        ("0", None, "clear"),
        ("00", None, "clear"),
        ("2", None, "partly_cloudy"),
        ("3", None, "overcast"),
        ("48", None, "fog"),
        ("55", None, "drizzle"),
        ("57", None, "freezing_drizzle"),
        ("65", None, "rain"),
        ("67", None, "freezing_rain"),
        ("77", None, "snow"),
        ("82", None, "rain_showers"),
        ("86", None, "snow_showers"),
        ("97", None, "thunderstorm"),
        ("99", None, "thunderstorm_hail"),
        (" 3 ", None, "overcast"),
        # A condition ID means nothing beside a WMO code.
        ("3", 781, "overcast"),
        # OpenWeather: the condition ID is exact, the picture is not.
        ("13d", 511, "freezing_rain"),
        ("13n", 616, "sleet"),
        ("50d", 781, "tornado"),
        ("50n", 721, "haze"),
        ("04d", 803, "cloudy"),
        ("10d", None, "rain_showers"),
        ("09n", None, "rain"),
        ("13d", None, "snow"),
        ("50d", None, "fog"),
        # An ID that is not known leaves the picture.
        ("11d", 999, "thunderstorm"),
        ("511d", None, "freezing_rain"),
    ],
)
def test_known_codes(icon: str, condition_id: int | None, expected: str) -> None:
    assert weather_type(icon, condition_id) == expected


@pytest.mark.parametrize(
    ("icon", "condition_id"),
    [
        (None, None),
        (None, 800),
        ("", None),
        ("7", None),
        ("100", None),
        ("abc", None),
        ("99d", None),
        ("999d", None),
        ("1234d", None),
        ("d", None),
        ("+3", None),
        ("٣", None),
        ("3" * 5000, None),
    ],
)
def test_codes_that_name_no_type(icon: str | None, condition_id: int | None) -> None:
    assert weather_type(icon, condition_id) is None

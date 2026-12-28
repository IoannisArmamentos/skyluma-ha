"""The rules for one hour, with the cases of the SkyLuma web application's own tests."""

from typing import Any

import pytest

from custom_components.skyluma.activities import Level

from .data import kinds, rate


def test_hour_in_which_every_rule_passes_is_favourable() -> None:
    verdict = rate()
    assert verdict.level is Level.FAVOURABLE
    assert verdict.findings == ()
    assert verdict.unchecked == ()
    assert verdict.missing == ()
    assert verdict.dry


def test_any_measurable_precipitation_or_a_chance_of_40_is_unfavourable() -> None:
    assert kinds(rate(precipitationAmount=0.1)) == ["rain:unfavourable"]
    assert kinds(rate(precipitationProbability=40)) == ["rain:unfavourable"]
    assert kinds(rate(precipitationProbability=20)) == ["rain:less_favourable"]
    assert rate(precipitationProbability=19).level is Level.FAVOURABLE
    assert rate(precipitationAmount=0.09).level is Level.FAVOURABLE


def test_feels_like_is_no_rule_for_laundry() -> None:
    assert rate(feelsLike=-30, temperature=15).level is Level.FAVOURABLE


def test_humidity_dew_point_sunshine_and_daylight() -> None:
    assert rate(humidity=65).level is Level.FAVOURABLE
    assert kinds(rate(humidity=66)) == ["humidity:less_favourable"]
    assert kinds(rate(humidity=85)) == ["humidity:less_favourable"]
    assert kinds(rate(humidity=86)) == ["humidity:unfavourable"]
    assert kinds(rate(temperature=9, dewPoint=7.5)) == [
        "cold_air:less_favourable",
        "near_dew:less_favourable",
    ]
    assert "freezing_air:unfavourable" in kinds(rate(temperature=0))
    assert kinds(rate(solarRadiation=40)) == ["low_sun:less_favourable"]
    assert kinds(rate(dark=True)) == ["dark:unfavourable"]


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"temperature": 12, "dewPoint": 2}, []),
        ({"temperature": 11.9, "dewPoint": 2}, ["cold_air:less_favourable"]),
        ({"temperature": 0.1, "dewPoint": -8}, ["cold_air:less_favourable"]),
        ({"temperature": 15, "dewPoint": 13}, ["near_dew:less_favourable"]),
        ({"temperature": 15, "dewPoint": 12.9}, []),
        ({"windSpeed": 2}, []),
        ({"windSpeed": 1.9}, ["calm:less_favourable"]),
        ({"windSpeed": 10.9}, []),
        ({"windSpeed": 11}, ["wind:less_favourable"]),
        # No wind is too strong to be more than less favourable.
        ({"windSpeed": 40, "windGusts": 6}, ["wind:less_favourable"]),
        ({"windGusts": 13.9}, []),
        ({"windGusts": 14}, ["gusts:less_favourable"]),
        ({"solarRadiation": 100}, []),
        ({"solarRadiation": 99.9}, ["low_sun:less_favourable"]),
    ],
)
def test_limits_at_their_exact_values(
    values: dict[str, Any], expected: list[str]
) -> None:
    assert kinds(rate(**values)) == expected


@pytest.mark.parametrize(
    ("icon", "condition_id", "expected"),
    [
        ("95", None, "thunderstorm:unfavourable"),
        ("97", None, "thunderstorm:unfavourable"),
        ("96", None, "thunderstorm:unfavourable"),
        ("66", None, "freezing_precipitation:unfavourable"),
        ("56", None, "freezing_precipitation:unfavourable"),
        ("71", None, "snow:unfavourable"),
        ("85", None, "snow:unfavourable"),
        ("13d", 611, "snow:unfavourable"),
        ("13d", 511, "freezing_precipitation:unfavourable"),
        ("50d", 781, "tornado:unfavourable"),
        ("50d", 762, "ash:unfavourable"),
        ("50d", 771, "squall:less_favourable"),
        ("50d", 711, "smoke:less_favourable"),
        ("50d", 731, "dust:less_favourable"),
    ],
)
def test_weather_types_that_count(
    icon: str, condition_id: int | None, expected: str
) -> None:
    assert kinds(rate(icon=icon, conditionId=condition_id)) == [expected]


def test_rain_named_by_the_weather_type_alone_is_not_dry_but_no_finding() -> None:
    verdict = rate(icon="61", precipitationAmount=0, precipitationProbability=5)
    assert verdict.level is Level.FAVOURABLE
    assert not verdict.dry
    assert not rate(precipitationAmount=0.05).dry
    assert not rate(precipitationProbability=20).dry
    assert rate(precipitationAmount=None).dry
    assert not rate(precipitationAmount=None, precipitationProbability=None).dry


def test_known_obstacle_stays_unfavourable_when_needed_data_is_missing() -> None:
    storm = rate(icon="95", temperature=None)
    assert storm.level is Level.UNFAVOURABLE
    assert storm.missing == ("temperature",)
    assert kinds(storm) == ["thunderstorm:unfavourable"]


@pytest.mark.parametrize(
    ("values", "missing"),
    [
        ({"temperature": None}, "temperature"),
        ({"windSpeed": None}, "wind"),
        ({"humidity": None}, "humidity"),
        (
            {"precipitationProbability": None, "precipitationAmount": None},
            "precipitation",
        ),
        # A value no forecast can mean is as good as none.
        ({"temperature": 500}, "temperature"),
        ({"humidity": 140}, "humidity"),
        ({"windSpeed": -3}, "wind"),
    ],
)
def test_unknown_never_favourable_without_needed_data(
    values: dict[str, Any], missing: str
) -> None:
    verdict = rate(**values)
    assert verdict.level is Level.UNKNOWN
    assert verdict.missing == (missing,)
    assert verdict.reasons == (f"missing_{missing}",)


def test_less_favourable_findings_show_beside_missing_data() -> None:
    verdict = rate(windSpeed=None, humidity=70)
    assert verdict.level is Level.UNKNOWN
    assert kinds(verdict) == ["humidity:less_favourable"]
    assert verdict.reasons == ("humidity", "missing_wind")


def test_one_of_chance_and_amount_is_enough_to_judge_precipitation() -> None:
    assert rate(precipitationProbability=None).level is Level.FAVOURABLE
    assert rate(precipitationAmount=None).level is Level.FAVOURABLE


def test_optional_data_that_is_missing_is_named_and_not_taken_as_fine() -> None:
    verdict = rate(
        icon=None, windGusts=None, dewPoint=None, solarRadiation=None, dark=None
    )
    assert verdict.level is Level.FAVOURABLE
    assert verdict.unchecked == (
        "condition",
        "gusts",
        "dew_point",
        "solar_radiation",
        "daylight",
    )


def test_provider_without_solar_radiation_leaves_sunshine_unknown_not_low() -> None:
    verdict = rate(solarRadiation=None, solar_radiation=False)
    assert verdict.level is Level.FAVOURABLE
    assert verdict.unchecked == ("solar_radiation",)
    # Not even a number such a provider sent by mistake is read.
    assert rate(solarRadiation=0, solar_radiation=False).unchecked == (
        "solar_radiation",
    )


def test_no_sunshine_is_missed_in_the_dark() -> None:
    verdict = rate(solarRadiation=0, dark=True)
    assert kinds(verdict) == ["dark:unfavourable"]
    assert verdict.unchecked == ()


def test_unfavourable_findings_come_first() -> None:
    verdict = rate(temperature=5, dewPoint=4, humidity=95, windSpeed=1)
    assert kinds(verdict) == [
        "humidity:unfavourable",
        "cold_air:less_favourable",
        "calm:less_favourable",
        "near_dew:less_favourable",
    ]
    assert verdict.level is Level.UNFAVOURABLE

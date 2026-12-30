"""Tests for the ventilation recommendation inside Home Assistant."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, State
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
)
from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import (
    advance,
    make_entry,
    reported_earlier,
    setup_integration,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
REASON = "sensor.skyluma_home_ventilation_reason"
INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
# One polling interval, plus the fraction of a second the coordinator adds.
POLL = timedelta(minutes=30, seconds=2)
AIR_QUALITY_POLL = timedelta(minutes=60, seconds=2)


async def start(
    hass: HomeAssistant, indoor: str | None = "40", **options: Any
) -> MockConfigEntry:
    """Set up an entry that follows an indoor PM2.5 sensor with the given state."""
    if indoor is not None:
        hass.states.async_set(INDOOR, indoor, PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR, **options})
    await setup_integration(hass, entry)
    return entry


def state(hass: HomeAssistant, entity_id: str = RECOMMENDATION) -> State:
    found = hass.states.get(entity_id)
    assert found is not None
    return found


async def test_t1_ventilation_is_recommended(hass: HomeAssistant, serve) -> None:
    """T1: indoor 40 μg/m³, outdoor 8 μg/m³, 18 °C."""
    serve(outdoor_pm25=8, temperature=18)

    await start(hass, "40")

    recommendation = state(hass)
    assert recommendation.state == "ventilate"
    assert recommendation.attributes["explanation"] == (
        "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), "
        "outdoor PM2.5 is forecast at 8 μg/m³ (at or below 15) and "
        "the outdoor temperature is estimated at 18 °C (at least 12)."
    )
    assert recommendation.attributes["reasons"] == [
        "indoor_pm25_elevated",
        "outdoor_pm25_low",
        "outdoor_temperature_acceptable",
    ]
    assert state(hass, REASON).state == "indoor_pm25_elevated"


async def test_t2_ventilation_is_advised_against_for_pollution(
    hass: HomeAssistant, serve
) -> None:
    """T2: indoor 40 μg/m³, outdoor 55 μg/m³."""
    serve(outdoor_pm25=55, temperature=18)

    await start(hass, "40")

    assert state(hass).state == "do_not_ventilate"
    assert state(hass).attributes["reasons"] == ["outdoor_pm25_high"]
    assert state(hass).attributes["explanation"] == (
        "Avoid ventilating because of outdoor air pollution: "
        "outdoor PM2.5 is forecast at 55 μg/m³ (at or above 25)."
    )
    assert state(hass, REASON).state == "outdoor_pm25_high"


async def test_t3_ventilation_is_advised_against_for_cold(
    hass: HomeAssistant, serve
) -> None:
    """T3: indoor 40 μg/m³, outdoor 8 μg/m³, 5 °C."""
    serve(outdoor_pm25=8, temperature=5)

    await start(hass, "40")

    assert state(hass).state == "do_not_ventilate"
    assert state(hass).attributes["reasons"] == ["outdoor_temperature_too_low"]
    assert state(hass).attributes["explanation"] == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 5 °C (below 12)."
    )
    assert state(hass, REASON).state == "outdoor_temperature_too_low"


async def test_t5_unavailable_outdoor_pm25_gives_a_notice(
    hass: HomeAssistant, serve
) -> None:
    """T5, first case: SkyLuma delivers no air quality."""
    serve(outdoor_pm25=None, temperature=18)

    await start(hass, "40")

    assert state(hass).state == "insufficient_data"
    assert state(hass).attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "outdoor PM2.5 is missing (SkyLuma has not delivered it)."
    )
    assert state(hass).attributes["outdoor_pm25"] is None
    assert state(hass).attributes["outdoor_pm25_status"] == "missing"
    assert state(hass, REASON).state == "outdoor_pm25_missing"


async def test_t5_stale_outdoor_pm25_gives_a_notice(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    """T5, second case: air quality was not refreshed for two hours."""
    serve(outdoor_pm25=8, temperature=18)
    await start(hass, "40")
    assert state(hass).state == "ventilate"
    serve(outdoor_pm25=None, temperature=18)

    async def later(delta: timedelta) -> None:
        # The indoor sensor keeps reporting, so only the air quality ages.
        recorded_time.tick(delta - timedelta(seconds=1))
        hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
        await advance(hass, recorded_time, timedelta(seconds=1))

    for _ in range(11):
        await later(timedelta(minutes=10))
    await later(timedelta(minutes=9, seconds=59))  # 14:18:40
    assert state(hass).state == "ventilate"

    await later(timedelta(seconds=3))  # 14:18:43

    assert state(hass).state == "insufficient_data"
    assert state(hass).attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "outdoor PM2.5 is stale (the last value is too old)."
    )
    assert state(hass).attributes["outdoor_pm25_status"] == "stale"
    assert state(hass, REASON).state == "outdoor_pm25_stale"


async def test_t6_recommendation_is_updated_when_outdoor_pm25_rises(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    serve,
) -> None:
    """T6: outdoor PM2.5 goes from 8 to 55 μg/m³."""
    serve(outdoor_pm25=8, temperature=18)
    await start(hass, "40")
    assert state(hass).state == "ventilate"
    assert state(hass).attributes["outdoor_pm25"] == 8.0

    serve(outdoor_pm25=55, temperature=18)
    recorded_time.tick(AIR_QUALITY_POLL - timedelta(seconds=1))
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
    await advance(hass, recorded_time, timedelta(seconds=1))

    assert state(hass).state == "do_not_ventilate"
    assert state(hass).attributes["outdoor_pm25"] == 55.0
    assert state(hass).attributes["reasons"] == ["outdoor_pm25_high"]
    assert state(hass, REASON).state == "outdoor_pm25_high"
    # The update came with the regular poll: one request per endpoint.
    assert aioclient_mock.call_count == 2


async def test_recommendation_follows_the_indoor_sensor(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, serve
) -> None:
    serve()
    await start(hass, "10")
    assert state(hass).state == "no_action_needed"
    assert state(hass, REASON).state == "indoor_pm25_acceptable"
    requests = aioclient_mock.call_count

    hass.states.async_set(INDOOR, "25", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"

    hass.states.async_set(INDOOR, "unavailable")
    await hass.async_block_till_done()
    assert state(hass).state == "insufficient_data"
    assert state(hass, REASON).state == "indoor_pm25_missing"

    hass.states.async_set(INDOOR, "0.03", {"unit_of_measurement": "mg/m³"})
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"
    assert state(hass).attributes["indoor_pm25"] == 30.0

    assert aioclient_mock.call_count == requests


async def test_moderate_outdoor_air_gives_no_recommendation(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=20)

    await start(hass, "40")

    assert state(hass).state == "no_recommendation"
    assert state(hass, REASON).state == "indoor_pm25_elevated"
    assert state(hass).attributes["reasons"] == [
        "indoor_pm25_elevated",
        "outdoor_pm25_moderate",
    ]


async def test_recommendation_expires_with_the_indoor_reading(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    serve,
) -> None:
    serve()
    await start(hass, "40")
    reported_earlier(hass, INDOOR, 105)

    await advance(hass, recorded_time, timedelta(minutes=14, seconds=59))
    assert state(hass).state == "ventilate"
    requests = aioclient_mock.call_count

    await advance(hass, recorded_time, timedelta(seconds=2))

    assert state(hass).state == "insufficient_data"
    assert state(hass).attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "indoor PM2.5 is stale (the last value is too old)."
    )
    # A stale value is not shown as if it were current.
    assert state(hass).attributes["indoor_pm25"] is None
    assert state(hass).attributes["indoor_pm25_status"] == "stale"
    assert aioclient_mock.call_count == requests

    hass.states.async_set(INDOOR, "41", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"


async def test_recommendation_without_an_indoor_sensor(
    hass: HomeAssistant, serve, mock_config_entry: MockConfigEntry
) -> None:
    serve()

    await setup_integration(hass, mock_config_entry)

    assert state(hass).state == "insufficient_data"
    assert state(hass).attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "indoor PM2.5 is missing (no sensor is selected; "
        "choose one under Configure on the integration's page)."
    )


@pytest.mark.parametrize(
    ("outdoor_pm25", "temperature"), [(55.0, 18.0), (8.0, 5.0), (55.0, 5.0)]
)
async def test_unfavourable_outdoor_air_without_an_indoor_reading(
    hass: HomeAssistant, serve, outdoor_pm25: float, temperature: float
) -> None:
    """Pollution or cold gives no verdict while the indoor sensor is unavailable."""
    serve(outdoor_pm25=outdoor_pm25, temperature=temperature)
    await start(hass, "40")
    assert state(hass).state == "do_not_ventilate"

    hass.states.async_set(INDOOR, "unavailable")
    await hass.async_block_till_done()

    assert state(hass).state == "insufficient_data"
    assert state(hass, REASON).state == "indoor_pm25_missing"
    assert state(hass).attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "indoor PM2.5 is missing (the sensor is unavailable)."
    )

    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert state(hass).state == "do_not_ventilate"


async def test_cold_gives_no_verdict_once_the_indoor_reading_is_stale(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve(outdoor_pm25=8, temperature=5)
    await start(hass, "40")
    assert state(hass).state == "do_not_ventilate"
    reported_earlier(hass, INDOOR, 105)

    await advance(hass, recorded_time, timedelta(minutes=15, seconds=2))

    assert state(hass).state == "insufficient_data"
    assert state(hass, REASON).state == "indoor_pm25_stale"


async def test_cold_gives_no_verdict_without_air_quality(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=None, temperature=5)

    await start(hass, "40")

    assert state(hass).state == "insufficient_data"
    assert state(hass, REASON).state == "outdoor_pm25_missing"


async def test_recommendation_when_skyluma_is_down_after_setup(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    """A failed poll keeps the last answers, so the recommendation holds."""
    serve()
    await start(hass, "40")
    serve(outdoor_pm25=None, temperature=None)

    recorded_time.tick(POLL - timedelta(seconds=1))
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
    await advance(hass, recorded_time, timedelta(seconds=1))

    assert state(hass).state == "ventilate"


async def test_attributes_describe_inputs_and_limits(
    hass: HomeAssistant, serve
) -> None:
    serve()
    hass.states.async_set(
        "sensor.living_room_temperature", "22", {"unit_of_measurement": "°C"}
    )
    hass.states.async_set(
        "sensor.living_room_humidity", "52", {"unit_of_measurement": "%"}
    )

    await start(
        hass,
        "40",
        **{
            CONF_INDOOR_TEMPERATURE: "sensor.living_room_temperature",
            CONF_INDOOR_HUMIDITY: "sensor.living_room_humidity",
            CONF_MIN_OUTDOOR_TEMPERATURE: 14.0,
        },
    )

    attributes = dict(state(hass).attributes)
    explanation = attributes.pop("explanation")
    assert explanation.startswith("Ventilate briefly: ")
    assert explanation.endswith(
        " Outdoor air holds no less moisture than indoor air (12.3 against 10.1 g/m³)."
    )
    assert attributes == {
        "summary": "High indoor PM2.5 · 40 μg/m³",
        "reasons": [
            "indoor_pm25_elevated",
            "outdoor_pm25_low",
            "outdoor_temperature_acceptable",
        ],
        "indoor_pm25": 40.0,
        "indoor_pm25_status": "fresh",
        "indoor_sensor_problem": None,
        "outdoor_pm25": 8.0,
        "outdoor_pm25_status": "fresh",
        "outdoor_pm25_kind": "forecast",
        "outdoor_temperature": 18.0,
        "outdoor_temperature_status": "fresh",
        "outdoor_temperature_kind": "estimate",
        "indoor_absolute_humidity": 10.07,
        "outdoor_absolute_humidity": 12.26,
        "indoor_humidity": 52.0,
        "indoor_humidity_status": "fresh",
        "indoor_pm25_threshold": 25.0,
        "outdoor_pm25_clean_threshold": 15.0,
        "outdoor_pm25_polluted_threshold": 25.0,
        "min_outdoor_temperature": 14.0,
        "indoor_humidity_threshold": None,
        "temperature_unit": "°C",
        "weather_provider": "openmeteo",
        "text_language": "en",
        "device_class": "enum",
        "options": [
            "ventilate",
            "do_not_ventilate",
            "no_action_needed",
            "no_recommendation",
            "insufficient_data",
        ],
        "friendly_name": "SkyLuma Home Ventilation recommendation",
    }
    # Nothing identifies the home or its sensors.
    for private in ("living_room", "37.98", "23.73"):
        assert private not in str(state(hass).attributes)


async def test_configured_minimum_temperature_is_used(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=12.5)

    await start(hass, "40", **{CONF_MIN_OUTDOOR_TEMPERATURE: 13.0})

    assert state(hass).state == "do_not_ventilate"
    assert state(hass, REASON).state == "outdoor_temperature_too_low"
    assert "(below 13)" in state(hass).attributes["explanation"]


async def test_recommendation_survives_a_reload_and_stops_on_unload(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve()
    entry = await start(hass, "40")
    first = entry.runtime_data.context

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"
    second = entry.runtime_data.context
    assert second is not first

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass).state == "unavailable"
    unloaded = second.decision

    hass.states.async_set(INDOOR, "5", PM25_ATTRIBUTES)
    await advance(hass, recorded_time, timedelta(hours=3))

    assert second.decision is unloaded
    assert state(hass).state == "unavailable"


async def test_diagnostics_contain_the_decision(hass: HomeAssistant, serve) -> None:
    serve()
    entry = await start(hass, "40")

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    decision = diagnostics["decision"]
    assert decision["verdict"] == "ventilate"
    assert decision["reasons"] == (
        "indoor_pm25_elevated",
        "outdoor_pm25_low",
        "outdoor_temperature_acceptable",
    )
    assert decision["thresholds"]["outdoor_temperature_min"] == 12.0
    assert decision["indoor_pm25"]["value"] == 40.0
    assert decision["outdoor_pm25"]["source"] == "skyluma_air_quality_forecast"
    assert decision["decided_at"] == diagnostics["snapshot"]["created_at"]
    assert "living_room" not in str(diagnostics)

"""Tests that no value in an answer can raise anything but a refused answer.

An answer is JSON from another machine. Whatever it holds, parsing it ends
in one of two ways: the answer is used, with unreadable optional members
unknown, or it is refused as a whole with `InvalidResponseError`. Nothing
else may come out of the parser or out of what is built from its result,
and a member the ventilation rules do not read never decides which of the
two it is.
"""

from collections.abc import Iterator
from copy import deepcopy
from datetime import UTC, date, datetime, timedelta
import json
import logging
import math
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.api import SkyLumaClient, SkyLumaConnectionError
from custom_components.skyluma.conditions import (
    OPEN_METEO,
    OPEN_WEATHER,
    WMO_CONDITIONS,
    condition,
)
from custom_components.skyluma.const import CONF_INDOOR_PM25
from custom_components.skyluma.context import (
    OutdoorData,
    Quantity,
    SensorReading,
    build_snapshot,
)
from custom_components.skyluma.decision import (
    PHRASES,
    VentilationThresholds,
    evaluate_ventilation,
    explain,
)
from custom_components.skyluma.forecast import build_weather_view, location_zone
from custom_components.skyluma.models import (
    LARGEST_UTC_OFFSET,
    EnvironmentData,
    InvalidResponseError,
    WeatherData,
)
from custom_components.skyluma.readings import (
    KEYS as READING_KEYS,
    ValueStatus,
    build_readings,
)

from .conftest import (
    LATITUDE,
    LONGITUDE,
    RECORDED_AT,
    URL,
    advance,
    load_fixture,
    make_entry,
    setup_integration,
)
from .test_weather import NOW, START, forecasts, refresh, state
from .weather_data import environment_answer, stamp, weather_answer

INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
TEMPERATURE = "sensor.skyluma_home_outdoor_temperature"
PM25 = "sensor.skyluma_home_outdoor_pm2_5"
SERVICE_STATUS = "sensor.skyluma_home_service_status"
WEATHER_CONNECTION = "binary_sensor.skyluma_home_weather_connection"
RATINGS = "sensor.skyluma_home_too_cold_ratings"
TOO_COLD = "button.skyluma_home_too_cold"

# The first and last moments a datetime can hold, and times next to them.
FIRST_MOMENT = "0001-01-01T00:00:00+00:00"
LAST_MOMENT = "9999-12-31T23:59:59.999999+00:00"
BEFORE_THE_FIRST = "0001-01-01T00:00:00+02:00"
AFTER_THE_LAST = "9999-12-31T23:59:59-02:00"
LAST_HALF_HOUR = "9999-12-31T23:30:00+00:00"
OUT_OF_RANGE_TIMES = (
    FIRST_MOMENT,
    LAST_MOMENT,
    BEFORE_THE_FIRST,
    AFTER_THE_LAST,
    LAST_HALF_HOUR,
    "0001-01-01T00:30:00+00:00",
    "0001-12-31T23:59:59+00:00",
    "9998-12-31T00:00:01+00:00",
)
LONG_NUMBER = "9" * 5000

# --- Weather codes --------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [
        LONG_NUMBER,
        "0" * 5000,
        "9" * 4301,
        "100",
        "003",
        "999",
        "-3",
        "+3",
        " 3",
        "3 ",
        "3.0",
        "1e1",
        "٣",
        "³",
        "",
        "\x00",
        "3\n",
        "0x3",
        "three",
    ],
)
def test_a_code_that_is_no_wmo_code_is_no_condition(code: str) -> None:
    for daytime in (True, False, None):
        assert condition(OPEN_METEO, code, None, daytime=daytime) is None
        assert (
            condition(OPEN_METEO, code, None, daytime=daytime, whole_day=True) is None
        )


def test_every_wmo_code_keeps_its_condition() -> None:
    assert len(WMO_CONDITIONS) > 20
    for code in WMO_CONDITIONS:
        assert 0 <= code <= 99
        plain = condition(OPEN_METEO, str(code), None, daytime=True)
        assert plain is not None
        # A leading zero is still the same code.
        assert condition(OPEN_METEO, f"{code:02d}", None, daytime=True) == plain


@pytest.mark.parametrize(
    ("icon", "condition_id"),
    [
        (LONG_NUMBER, None),
        (LONG_NUMBER, 10**400),
        ("10d", 10**400),
        ("10d", -(10**400)),
        (None, 2**63),
        ("\x00\x00\x00", None),
    ],
)
def test_openweather_codes_of_any_size_raise_nothing(
    icon: str | None, condition_id: int | None
) -> None:
    assert condition(OPEN_WEATHER, icon, condition_id, daytime=True) is None


# --- Offsets from UTC ----------------------------------------------------------


@pytest.mark.parametrize(
    "offset",
    [0, 3600, -3600, 20700, 45900, -34200, 50400, -43200, 64800, -64800],
)
def test_offsets_a_time_zone_can_have_are_kept(offset: int) -> None:
    weather = weather_answer(START)
    weather.update(timezone=None, utcOffsetSeconds=offset)
    environment = environment_answer(START)
    environment["utcOffsetSeconds"] = offset

    assert WeatherData.from_api(weather).utc_offset_seconds == offset
    assert EnvironmentData.from_api(environment).utc_offset_seconds == offset
    zone = location_zone(None, offset)
    assert zone is not None
    assert zone.utcoffset(None) == timedelta(seconds=offset)


@pytest.mark.parametrize(
    "offset",
    [
        64801,
        -64801,
        86400,
        10**9,
        10**15,
        -(10**15),
        10**20,
        10**400,
        -(10**400),
        2**63,
        3600.0,
        1e308,
        float("inf"),
        float("nan"),
        "3600",
        True,
        [3600],
    ],
)
def test_an_offset_no_time_zone_has_is_unknown(offset: Any) -> None:
    weather = weather_answer(START)
    weather.update(timezone=None, utcOffsetSeconds=offset)
    environment = environment_answer(START)
    environment["utcOffsetSeconds"] = offset

    assert WeatherData.from_api(weather).utc_offset_seconds is None
    assert EnvironmentData.from_api(environment).utc_offset_seconds is None


@pytest.mark.parametrize(
    "offset",
    [LARGEST_UTC_OFFSET + 1, -LARGEST_UTC_OFFSET - 1, 10**15, 10**20, 10**400],
)
def test_the_zone_of_an_offset_out_of_range_is_unknown(offset: int) -> None:
    """Also when a caller passes one that the parser would have dropped."""
    assert location_zone(None, offset) is None
    assert location_zone(None, -offset) is None


def test_a_named_zone_wins_over_any_offset() -> None:
    athens = ZoneInfo("Europe/Athens")
    assert location_zone(athens, 10**400) is athens


# --- Times and dates -----------------------------------------------------------


@pytest.mark.parametrize("moment", OUT_OF_RANGE_TIMES)
def test_an_optional_time_out_of_range_is_unknown(moment: str) -> None:
    weather = weather_answer(START)
    weather["current"].update(sunrise=moment, sunset=moment)
    weather["daylight"][0].update(sunrise=moment, sunset=moment)

    parsed = WeatherData.from_api(weather)

    assert parsed.sunrise is None
    assert parsed.sunset is None
    assert parsed.daylight[0].sunrise is None
    assert parsed.daylight[0].sunset is None
    # The day itself and the days after it are still there.
    assert len(parsed.daylight) == 7
    assert parsed.daylight[1].sunrise is not None
    assert parsed.current is not None
    assert parsed.current.temperature == 10.5


@pytest.mark.parametrize("moment", OUT_OF_RANGE_TIMES)
def test_a_needed_time_out_of_range_refuses_the_answer(moment: str) -> None:
    weather = weather_answer(START)
    weather["hourly"][3]["time"] = moment
    with pytest.raises(InvalidResponseError, match=r"hourly\[3\].time is out of range"):
        WeatherData.from_api(weather)

    for member in ("fetchedAt", "current", "hourly"):
        environment = environment_answer(START)
        if member == "fetchedAt":
            environment["fetchedAt"] = moment
        elif member == "current":
            environment["current"]["time"] = moment
        else:
            environment["hourly"][0]["time"] = moment
        with pytest.raises(InvalidResponseError, match="is out of range"):
            EnvironmentData.from_api(environment)


@pytest.mark.parametrize(
    "moment",
    ["0002-01-01T00:00:00+00:00", "9998-12-31T00:00:00+00:00", "9998-12-30T23:59:59Z"],
)
def test_times_up_to_the_limits_are_read(moment: str) -> None:
    weather = weather_answer(START)
    weather["current"]["sunrise"] = moment
    weather["hourly"][0]["time"] = moment

    parsed = WeatherData.from_api(weather)

    expected = datetime.fromisoformat(moment).astimezone(UTC)
    assert parsed.sunrise == expected
    assert parsed.hourly[0].time == expected


@pytest.mark.parametrize(
    "day", ["0001-01-01", "0001-12-31", "9999-01-01", "9999-12-31"]
)
def test_a_date_out_of_range_leaves_its_entry_out(day: str) -> None:
    weather = weather_answer(START)
    weather["daily"][2]["date"] = day
    weather["daylight"][2]["date"] = day
    environment = environment_answer(START)
    days = len(environment["daily"])
    assert days > 1
    environment["daily"][0]["date"] = day

    parsed = WeatherData.from_api(weather)

    assert len(parsed.daily) == 6
    assert len(parsed.daylight) == 6
    assert len(EnvironmentData.from_api(environment).uv_days) == days - 1


def test_dates_up_to_the_limits_are_read() -> None:
    weather = weather_answer(START)
    weather["daily"][0]["date"] = "0002-01-01"
    weather["daily"][1]["date"] = "9998-12-31"

    parsed = WeatherData.from_api(weather)

    assert parsed.daily[0].date == date(2, 1, 1)
    assert parsed.daily[1].date == date(9998, 12, 31)


@pytest.mark.parametrize("value", [10**400, -(10**400), 10**309])
def test_a_needed_number_no_float_can_hold_refuses_the_answer(value: int) -> None:
    for member in ("temperature", "humidity", "pressure", "windSpeed", "windGusts"):
        weather = weather_answer(START)
        weather["current"][member] = value
        with pytest.raises(InvalidResponseError, match=f"current.{member} is out of"):
            WeatherData.from_api(weather)

    environment = environment_answer(START)
    environment["current"]["pm25"] = value
    with pytest.raises(InvalidResponseError, match=r"current.pm25 is out of range"):
        EnvironmentData.from_api(environment)
    environment = environment_answer(START)
    environment["location"]["latitude"] = value
    with pytest.raises(InvalidResponseError, match=r"location\.latitude is out of"):
        EnvironmentData.from_api(environment)


# --- Generated values in every member ---------------------------------------------

EXTREMES: tuple[Any, ...] = (
    LONG_NUMBER,
    "-" + LONG_NUMBER,
    10**400,
    -(10**400),
    10**15,
    -(10**15),
    2**63,
    -1,
    0,
    1e308,
    -1e308,
    5e-324,
    float("inf"),
    float("-inf"),
    float("nan"),
    *OUT_OF_RANGE_TIMES,
    "0002-01-01T00:00:00+00:00",
    "9998-12-31T00:00:00+00:00",
    "0001-01-01",
    "9999-12-31",
    "9998-12-31",
    "0002-01-01",
    "2026-02-30",
    "2026-12-26T25:00:00Z",
    "2026-12-26T12:00:00",
    "2026-12-26T12:00:00+24:00",
    "",
    "\x00",
    "x" * 5000,
    True,
    False,
    None,
    [],
    {},
    [[]],
    {"time": LAST_MOMENT},
)
ZONES = (None, ZoneInfo("Pacific/Kiritimati"), ZoneInfo("Pacific/Pago_Pago"))
LEVELS = ("none", "low", "moderate", "high", "very_high")


def _places(node: Any, prefix: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    """Yield the path of every member, of lists the first and the last entry."""
    if prefix:
        yield prefix
    if isinstance(node, dict):
        for key, value in node.items():
            yield from _places(value, (*prefix, key))
    elif isinstance(node, list) and node:
        for index in sorted({0, len(node) - 1}):
            yield from _places(node[index], (*prefix, index))


def _put(root: Any, path: tuple[Any, ...], value: Any) -> None:
    for key in path[:-1]:
        root = root[key]
    root[path[-1]] = value


def _use(weather: dict[str, Any], environment: dict[str, Any]) -> None:
    """Do with two answers everything the integration does with them."""
    outdoor = OutdoorData(
        environment=EnvironmentData.from_api(environment),
        environment_received_at=RECORDED_AT,
        weather=WeatherData.from_api(weather),
        weather_received_at=RECORDED_AT,
    )
    snapshot = build_snapshot(
        now=RECORDED_AT,
        indoor={
            Quantity.PM25: SensorReading(
                state="40",
                unit="μg/m³",
                reported_at=RECORDED_AT,
                changed_at=RECORDED_AT,
            )
        },
        outdoor=outdoor,
    )
    decision = evaluate_ventilation(snapshot, VentilationThresholds())
    explain(decision, phrases=PHRASES["en"], temperature_unit="°C")
    for zone in ZONES:
        build_weather_view(
            now=RECORDED_AT, outdoor=outdoor, conditions=snapshot.outdoor, zone=zone
        )
        readings = build_readings(now=RECORDED_AT, outdoor=outdoor, zone=zone)
        assert set(readings.values) == set(READING_KEYS)
        for reading in readings.values.values():
            # Whatever was in its place, a value is a number a state can
            # hold or one of the levels, and nothing else.
            if isinstance(reading.value, str):
                assert reading.value in LEVELS
            else:
                assert reading.value is None or math.isfinite(reading.value)
            assert (reading.value is not None) == (
                reading.status is ValueStatus.REPORTED
            )


@pytest.mark.parametrize("answer", ["weather", "environment"])
def test_no_value_anywhere_raises_anything_but_a_refusal(answer: str) -> None:
    """Every extreme value in every member, one at a time.

    Through the JSON text, as an answer arrives: what cannot be written as
    JSON, or not be read back, never reaches the parser.
    """
    recorded = {
        "weather": load_fixture("weather.json"),
        "environment": load_fixture("environment.json"),
    }
    places = sorted(set(_places(recorded[answer])), key=str)
    assert len(places) > 40
    used = refused = 0
    for place in places:
        for value in EXTREMES:
            answers = deepcopy(recorded)
            _put(answers[answer], place, value)
            try:
                answers[answer] = json.loads(json.dumps(answers[answer]))
            except ValueError:
                # A number of thousands of digits: refused where it is read.
                refused += 1
                continue
            try:
                _use(answers["weather"], answers["environment"])
            except InvalidResponseError:
                refused += 1
            else:
                used += 1
    # Both ends are met: optional members are dropped, needed ones refuse.
    assert used > 500
    assert refused > 500


# --- The time to wait a server asks for -------------------------------------------


@pytest.mark.parametrize("header", ["inf", "-inf", "Infinity", "1e400", "nan", "NaN"])
async def test_a_retry_after_that_is_no_time_is_ignored(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, header: str
) -> None:
    aioclient_mock.get(
        f"{URL}/api/weather", status=503, headers={"Retry-After": header}
    )
    client = SkyLumaClient(async_get_clientsession(hass), URL)

    with pytest.raises(SkyLumaConnectionError) as error:
        await client.async_get_weather(LATITUDE, LONGITUDE)

    assert error.value.retry_after is None


# --- In Home Assistant ------------------------------------------------------------


class RawServer:
    """A SkyLuma server that sends its answers as text, as a real one does.

    So that numbers no test helper would encode still go out.
    """

    def __init__(self, mock: AiohttpClientMocker) -> None:
        """Start with full answers; mild and clean, so ventilating is advised."""
        self._mock = mock
        self.weather = weather_answer(START)
        self.weather["current"]["temperature"] = 12.5
        self.environment = environment_answer(START)
        self.environment["fetchedAt"] = stamp(NOW)
        self.headers: dict[str, str] | None = None
        self.serve()

    def serve(self) -> None:
        """Answer with what the members hold; with `headers`, fail instead."""
        self._mock.clear_requests()
        if self.headers is not None:
            self._mock.get(f"{URL}/api/weather", status=503, headers=self.headers)
        else:
            self._mock.get(f"{URL}/api/weather", text=json.dumps(self.weather))
        self._mock.get(f"{URL}/api/environment", text=json.dumps(self.environment))


@pytest.fixture
def raw_server(aioclient_mock: AiohttpClientMocker) -> RawServer:
    """Return a server with full answers."""
    return RawServer(aioclient_mock)


@pytest.fixture
def entry() -> MockConfigEntry:
    """Return an entry with an indoor sensor, which a recommendation needs."""
    return make_entry({CONF_INDOOR_PM25: INDOOR})


def _value(hass: HomeAssistant, entity_id: str) -> str:
    found = hass.states.get(entity_id)
    assert found is not None
    return found.state


def _errors(caplog: pytest.LogCaptureFixture) -> list[str]:
    """Return every error, and every warning of the integration itself."""
    return [
        record.getMessage()
        for record in caplog.records
        if record.levelno >= logging.ERROR
        or (
            record.levelno >= logging.WARNING
            and record.name.startswith("custom_components.skyluma")
        )
    ]


def _spoil_current_icon(weather: dict[str, Any]) -> None:
    weather["current"]["icon"] = LONG_NUMBER


def _spoil_hour_icon(weather: dict[str, Any]) -> None:
    weather["hourly"][5]["icon"] = LONG_NUMBER


def _spoil_day_icon(weather: dict[str, Any]) -> None:
    weather["daily"][3]["icon"] = LONG_NUMBER


def _spoil_offset(weather: dict[str, Any]) -> None:
    weather.update(timezone=None, utcOffsetSeconds=10**15)


def _spoil_offset_beyond_64_bits(weather: dict[str, Any]) -> None:
    weather.update(timezone=None, utcOffsetSeconds=10**20)


def _spoil_sunrise(weather: dict[str, Any]) -> None:
    weather["current"]["sunrise"] = BEFORE_THE_FIRST


def _spoil_sunset(weather: dict[str, Any]) -> None:
    weather["daylight"][0]["sunset"] = AFTER_THE_LAST


def _spoil_all_sun_times(weather: dict[str, Any]) -> None:
    weather["current"].update(sunrise=FIRST_MOMENT, sunset=LAST_MOMENT)
    for day in weather["daylight"]:
        day.update(sunrise=LAST_HALF_HOUR, sunset=LAST_MOMENT)


def _spoil_dates(weather: dict[str, Any]) -> None:
    weather["daily"][0]["date"] = "0001-01-01"
    weather["daily"][1]["date"] = "9999-12-31"
    weather["daylight"][0]["date"] = "9999-12-31"


def _spoil_last_date_far_west(weather: dict[str, Any]) -> None:
    # Noon of the last date there is, twelve hours behind UTC, is no time.
    weather.update(timezone=None, utcOffsetSeconds=-12 * 3600)
    weather["daily"][1]["date"] = "9999-12-31"


def _spoil_everything(weather: dict[str, Any]) -> None:
    for spoil in (
        _spoil_current_icon,
        _spoil_hour_icon,
        _spoil_day_icon,
        _spoil_offset_beyond_64_bits,
        _spoil_all_sun_times,
        _spoil_dates,
    ):
        spoil(weather)
    weather["current"].update(feelsLike=10**400, windDirection=-(10**400))
    weather["hourly"][0].update(dewPoint=10**400, visibility=10**400)
    weather["daily"][4].update(maxTemperature=10**400, conditionId=10**400)


MALFORMED = {
    "long code now": _spoil_current_icon,
    "long code in an hour": _spoil_hour_icon,
    "long code in a day": _spoil_day_icon,
    "offset of 10**15 s and no zone name": _spoil_offset,
    "offset of 10**20 s and no zone name": _spoil_offset_beyond_64_bits,
    "sunrise before the first moment": _spoil_sunrise,
    "sunset after the last moment": _spoil_sunset,
    "every sun time at a limit": _spoil_all_sun_times,
    "dates at the limits": _spoil_dates,
    "last date twelve hours behind UTC": _spoil_last_date_far_west,
    "all of it at once": _spoil_everything,
}


def _decided(hass: HomeAssistant) -> dict[str, str]:
    return {
        "recommendation": _value(hass, RECOMMENDATION),
        "temperature": _value(hass, TEMPERATURE),
        "pm25": _value(hass, PM25),
        "service status": _value(hass, SERVICE_STATUS),
        "weather connection": _value(hass, WEATHER_CONNECTION),
    }


USABLE = {
    "recommendation": "ventilate",
    "temperature": "12.5",
    "pm25": "5.0",
    "service status": "operational",
    "weather connection": "on",
}


async def _rate_too_cold(hass: HomeAssistant) -> None:
    await hass.services.async_call(
        "button", "press", {ATTR_ENTITY_ID: TOO_COLD}, blocking=True
    )
    await hass.async_block_till_done()


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize("case", MALFORMED)
async def test_setup_succeeds_with_malformed_optional_members(
    hass: HomeAssistant,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    case: str,
) -> None:
    """The very first answer is malformed where the rules do not look."""
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    MALFORMED[case](raw_server.weather)
    raw_server.serve()

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert _decided(hass) == USABLE
    assert _errors(caplog) == []
    # The weather entity shows what could be read.
    weather = state(hass)
    assert weather.state != "unavailable"
    assert weather.attributes["temperature"] == 12.5
    assert len(await forecasts(hass, "hourly")) == 48

    # Feedback on the recommendation is taken as ever.
    await _rate_too_cold(hass)
    assert _value(hass, RATINGS) == "1"
    assert _value(hass, RECOMMENDATION) == "ventilate"
    assert _errors(caplog) == []


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize("case", MALFORMED)
async def test_a_malformed_later_answer_still_arrives_and_a_good_one_restores(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    case: str,
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    assert _decided(hass) == USABLE
    good = deepcopy(raw_server.weather)
    before = {
        "state": state(hass).state,
        "hourly": await forecasts(hass, "hourly"),
        "daily": await forecasts(hass, "daily"),
    }
    assert before["state"] == "cloudy"
    assert len(before["daily"]) == 7

    # The next regular answer is malformed, and colder: too cold to air.
    MALFORMED[case](raw_server.weather)
    raw_server.weather["current"]["temperature"] = 3.0
    raw_server.serve()
    await refresh(hass, recorded_time)
    # The indoor sensor reports again, as a real one does.
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert _decided(hass) == USABLE | {
        "recommendation": "do_not_ventilate",
        "temperature": "3.0",
    }
    assert state(hass).attributes["temperature"] == 3.0
    assert _errors(caplog) == []

    # A good answer brings back everything the malformed one could not say.
    raw_server.weather = good
    raw_server.weather["current"]["temperature"] = 13.0
    raw_server.serve()
    await refresh(hass, recorded_time)
    # The indoor sensor reports again, as a real one does.
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    assert _decided(hass) == USABLE | {"temperature": "13.0"}
    assert state(hass).state == before["state"]
    assert await forecasts(hass, "daily") == before["daily"]
    # An hour has passed: the forecast hour from 12:00 is over.
    restored = await forecasts(hass, "hourly")
    assert [hour["condition"] for hour in restored] == [
        hour["condition"] for hour in before["hourly"][1:]
    ]
    assert _errors(caplog) == []


@pytest.mark.usefixtures("recorded_time")
async def test_what_a_malformed_member_costs_is_that_member_alone(
    hass: HomeAssistant, raw_server: RawServer, entry: MockConfigEntry
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    _spoil_hour_icon(raw_server.weather)
    _spoil_day_icon(raw_server.weather)
    raw_server.serve()

    await setup_integration(hass, entry)

    hourly = await forecasts(hass, "hourly")
    daily = await forecasts(hass, "daily")
    assert [index for index, hour in enumerate(hourly) if "condition" not in hour] == [
        5
    ]
    assert [index for index, day in enumerate(daily) if "condition" not in day] == [3]
    assert hourly[5]["temperature"] == 10.0
    assert len(daily) == 7


@pytest.mark.usefixtures("recorded_time")
async def test_without_a_usable_offset_or_zone_only_the_days_are_missing(
    hass: HomeAssistant, raw_server: RawServer, entry: MockConfigEntry
) -> None:
    _spoil_offset_beyond_64_bits(raw_server.weather)
    raw_server.serve()

    await setup_integration(hass, entry)

    assert state(hass).state == "cloudy"
    assert len(await forecasts(hass, "hourly")) == 48
    # Without the location's zone nobody can say when its days begin.
    assert await forecasts(hass, "daily") == []


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize(
    "member", ["temperature", "humidity", "pressure", "windSpeed", "windGusts"]
)
async def test_a_needed_number_out_of_range_is_an_invalid_answer_not_a_crash(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    member: str,
) -> None:
    """What the rules read stays strict: the answer is refused, in order."""
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    raw_server.weather["current"][member] = 10**400
    raw_server.serve()
    await refresh(hass, recorded_time)

    assert entry.state is ConfigEntryState.LOADED
    assert _value(hass, WEATHER_CONNECTION) == "off"
    assert _value(hass, SERVICE_STATUS) == "degraded"
    # The earlier answer is still in use; nothing was logged as unexpected.
    assert _value(hass, TEMPERATURE) == "12.5"
    assert not [text for text in _errors(caplog) if "Unexpected" in text]


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize("moment", [LAST_HALF_HOUR, BEFORE_THE_FIRST, LAST_MOMENT])
async def test_a_needed_time_out_of_range_is_an_invalid_answer_not_a_crash(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    moment: str,
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    raw_server.weather["hourly"][-1]["time"] = moment
    raw_server.serve()
    await refresh(hass, recorded_time)

    assert entry.state is ConfigEntryState.LOADED
    assert _value(hass, WEATHER_CONNECTION) == "off"
    assert _value(hass, TEMPERATURE) == "12.5"
    assert state(hass).state == "cloudy"
    assert not [text for text in _errors(caplog) if "Unexpected" in text]


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize(
    ("header", "asked_again_after"),
    [
        # More seconds than a timedelta holds: the longest wait applies.
        ("1e300", timedelta(hours=24)),
        ("9" * 300, timedelta(hours=24)),
        # No time at all: as if the server had not asked.
        ("inf", timedelta(minutes=30)),
        ("9" * 400, timedelta(minutes=30)),
        ("nan", timedelta(minutes=30)),
    ],
)
async def test_a_retry_after_beyond_all_measure_does_not_stop_the_updates(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    header: str,
    asked_again_after: timedelta,
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    raw_server.headers = {"Retry-After": header}
    raw_server.serve()
    await refresh(hass, recorded_time)

    assert _value(hass, WEATHER_CONNECTION) == "off"
    assert not [text for text in _errors(caplog) if "Unexpected" in text]

    # The server is well again; it is asked once the wait is over, not before.
    raw_server.headers = None
    raw_server.weather["current"]["temperature"] = 13.0
    raw_server.serve()
    await advance(hass, recorded_time, asked_again_after - timedelta(minutes=31))
    assert _value(hass, WEATHER_CONNECTION) == "off"
    await advance(hass, recorded_time, timedelta(minutes=31, seconds=2))
    assert _value(hass, WEATHER_CONNECTION) == "on"
    assert _value(hass, TEMPERATURE) == "13.0"

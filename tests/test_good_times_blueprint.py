"""Tests for the daily message about good times: what reaches the phone, and when.

The real blueprint, the real sensors and the stand-in phone of
`test_blueprint.py`. The home is in Belgium, on Monday 28 December 2026.
"""

import asyncio
from collections.abc import AsyncGenerator
from copy import deepcopy
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from unittest.mock import PropertyMock, patch
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.blueprint.models import DomainBlueprints
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import DOMAIN
from custom_components.skyluma.languages import LANGUAGES, spoken

from .conftest import URL, blueprint_words, setup_integration
from .test_blueprint import BLUEPRINTS, Pushed, add_phone, stand_in_phones
from .weather_data import (
    HOUR,
    environment_answer,
    hour_entry,
    stamp,
    sun_entry,
    weather_answer,
)

BRUSSELS = ZoneInfo("Europe/Brussels")
MONDAY = date(2026, 12, 28)
RAIN = {"precipitationProbability": 80, "precipitationAmount": 2.4}
HOME = {
    "laundry": "sensor.skyluma_home_laundry_drying",
    "motorcycle": "sensor.skyluma_home_motorcycle_riding",
}
CABIN = {key: value.replace("home", "cabin") for key, value in HOME.items()}
CLEAR = "clear_notification"


@pytest.fixture(autouse=True)
def blueprints():
    """Let Home Assistant find the blueprints of this repository."""
    with patch.object(
        DomainBlueprints,
        "blueprint_folder",
        new_callable=PropertyMock,
        return_value=BLUEPRINTS,
    ):
        yield


@pytest.fixture
def pushed(hass: HomeAssistant) -> Pushed:
    """Return what the phones are sent."""
    return stand_in_phones(hass)


@pytest.fixture(autouse=True)
async def no_timer_left(hass: HomeAssistant) -> AsyncGenerator[None]:
    """Turn the automations off at the end: their daily timer outlives a test."""
    yield
    if hass.states.async_entity_ids("automation"):
        await hass.services.async_call(
            "automation", "turn_off", {"entity_id": "all"}, blocking=True
        )


class Sky:
    """A server with a forecast that suits both activities from sunrise to 21:00."""

    def __init__(
        self, mock: AiohttpClientMocker, clock: FrozenDateTimeFactory, zone: ZoneInfo
    ) -> None:
        """Start with a fine week in that zone."""
        self._mock = mock
        self._clock = clock
        self.zone = zone
        self.wet: list[tuple[date, int, int]] = []
        self.fails = False

    def weather(self) -> dict[str, Any]:
        """Return the forecast from the present hour on."""
        now = self._clock().replace(tzinfo=UTC)
        start = now.replace(minute=0, second=0, microsecond=0)
        # Forecast hours begin with those of the location, not of UTC.
        offset = now.astimezone(self.zone).utcoffset()
        assert offset is not None
        start -= timedelta(minutes=offset.total_seconds() // 60 % 60) % HOUR
        while start + HOUR <= now:
            start += HOUR
        today = now.astimezone(self.zone).date()
        answer = weather_answer(start)
        answer["timezone"] = self.zone.key
        answer["utcOffsetSeconds"] = int(offset.total_seconds())
        answer["daylight"] = [
            sun_entry(today + timedelta(days=ahead), self.zone, (7, 0), (21, 0))
            for ahead in range(-1, 6)
        ]
        answer["hourly"] = [
            hour_entry(
                time,
                **{
                    "temperature": 18.0,
                    "feelsLike": 18.0,
                    "humidity": 55,
                    "dewPoint": 8.9,
                    "solarRadiation": 320.0,
                    "icon": "1",
                },
                **(RAIN if self._is_wet(time) else {}),
            )
            for time in (start + index * HOUR for index in range(48))
        ]
        return answer

    def _is_wet(self, moment: datetime) -> bool:
        local = moment.astimezone(self.zone)
        return any(
            local.date() == day and start <= local.hour < end
            for day, start, end in self.wet
        )

    def serve(self, url: str = URL) -> None:
        """Answer from now on with the forecast of now."""
        if self.fails:
            self._mock.get(f"{url}/api/weather", status=503)
            self._mock.get(f"{url}/api/environment", status=503)
            return
        answer = self.weather()
        first = datetime.fromisoformat(answer["hourly"][0]["time"])
        air = environment_answer(first)
        air["fetchedAt"] = stamp(self._clock().replace(tzinfo=UTC))
        self._mock.get(f"{url}/api/weather", json=deepcopy(answer))
        self._mock.get(f"{url}/api/environment", json=air)


def make_entry(title: str = "Home", url: str = URL, latitude: float = 50.8) -> Any:
    """Return the entry of one location."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={CONF_URL: url, CONF_LATITUDE: latitude, CONF_LONGITUDE: 4.3},
    )


async def automate(hass: HomeAssistant, *inputs: dict[str, Any]) -> None:
    """Create one automation from the blueprint for each set of inputs."""
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": f"times_{number}",
                    "alias": f"Times {number}",
                    "use_blueprint": {
                        "path": "skyluma/good_times_outdoors.yaml",
                        "input": given,
                    },
                }
                for number, given in enumerate(inputs)
            ]
        },
    )
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("automation")) == len(inputs)


class Days:
    """The clock of a test, in the zone of this Home Assistant."""

    def __init__(
        self,
        hass: HomeAssistant,
        clock: FrozenDateTimeFactory,
        mock: AiohttpClientMocker,
    ) -> None:
        """Start on Monday."""
        self._hass = hass
        self._clock = clock
        self._mock = mock
        self.zone = BRUSSELS
        self.skies: dict[str, Sky] = {}

    async def begin(
        self,
        at: datetime,
        *,
        zone: ZoneInfo = BRUSSELS,
        wet: list[tuple[date, int, int]] | None = None,
    ) -> Sky:
        """Set the clock and this Home Assistant's zone, with a home there."""
        self.zone = zone
        await self._hass.config.async_set_time_zone(zone.key)
        self._clock.move_to(at.astimezone(UTC))
        sky = self.skies[URL] = Sky(self._mock, self._clock, zone)
        sky.wet = wet or []
        self.serve()
        await setup_integration(self._hass, make_entry())
        return sky

    def serve(self) -> None:
        """Let every server answer with its forecast of now."""
        self._mock.clear_requests()
        for url, sky in self.skies.items():
            sky.serve(url)

    async def until(self, moment: datetime, after: float = 7) -> None:
        """Go on to just after a moment, half an hour at a time."""
        moment = moment.astimezone(UTC)
        while (now := self._clock().replace(tzinfo=UTC)) < moment:
            self.serve()
            await self._tick(min(HOUR / 2, moment - now))
        # The trigger comes a fraction of a second later, its message after
        # the wait; the entities follow the clock in between.
        for step in (0.7, 0.7, after - 1.4):
            await self._tick(timedelta(seconds=step))

    async def _tick(self, delta: timedelta) -> None:
        """Move the clock and let what is due run, but not wait for a delay.

        Waiting for the automation would never end: its delay needs the clock.
        """
        self._clock.tick(delta)
        async_fire_time_changed(self._hass)
        for _ in range(200):
            await asyncio.sleep(0)

    def at(self, clock: str, day: date = MONDAY, fold: int = 0) -> datetime:
        """Return a local time."""
        moment = datetime.combine(day, time.fromisoformat(clock), self.zone)
        return moment.replace(fold=fold)


@pytest.fixture
def days(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> Days:
    """Return the clock of the test."""
    return Days(hass, freezer, aioclient_mock)


# --- What the message says --------------------------------------------------------


LAUNDRY_LINE = "🧺 Laundry: Start between 10:00 and 14:00 · Dry"
RIDING_LINE = "🏍️ Riding: 13:00–18:00 · Gusts up to 22 km/h"  # noqa: RUF001
# Rain until 10:00, which counts for riding until 13:00, and from 18:00.
SHOWERS = [(MONDAY, 0, 10), (MONDAY, 18, 24)]


@pytest.mark.parametrize(
    ("chosen", "message"),
    [
        (("laundry", "motorcycle"), f"{LAUNDRY_LINE}\n{RIDING_LINE}"),
        (("laundry",), LAUNDRY_LINE),
        (("motorcycle",), RIDING_LINE),
    ],
)
async def test_message_for_the_chosen_activities(
    hass: HomeAssistant,
    pushed: Pushed,
    days: Days,
    chosen: tuple[str, ...],
    message: str,
) -> None:
    await days.begin(days.at("07:10"), wet=SHOWERS)
    phone = await add_phone(hass)
    await automate(hass, {**{key: HOME[key] for key in chosen}, "phone": phone})

    await days.until(days.at("07:30"), after=3)
    assert pushed.all == []
    await days.until(days.at("07:31"))

    assert pushed.all == [
        {
            "title": "SkyLuma · Today, 28 Dec",
            "message": message,
            "data": {"tag": "skyluma_times_times_0"},
            "phone": phone,
        }
    ]


@pytest.mark.parametrize("empty", ["", None])
async def test_field_that_was_emptied_leaves_the_activity_out(
    hass: HomeAssistant, pushed: Pushed, days: Days, empty: str | None
) -> None:
    await days.begin(days.at("07:10"), wet=SHOWERS)
    phone = await add_phone(hass)
    given = {**HOME, "laundry": empty, "phone": phone}
    await automate(hass, given)

    await days.until(days.at("07:31"))

    (sent,) = pushed.all
    assert (sent["title"], sent["message"]) == ("SkyLuma · Today, 28 Dec", RIDING_LINE)


@pytest.mark.parametrize(
    ("clock", "day", "title", "laundry", "riding"),
    [
        ("06:00", "today", "Today, 28 Dec", "Start between 07:00 and 17:00", "07:00–"),  # noqa: RUF001
        ("13:00", "today", "Today, 28 Dec", "Start by 17:00", "Until 21:00"),
        ("16:59", "today", "Today, 28 Dec", "Start by 17:00", "Until 21:00"),
        # Four hours are left no more, an hour is.
        ("17:00", "today", "Today, 28 Dec", None, "Until 21:00"),
        ("19:30", "today", "Today, 28 Dec", None, "Until 21:00"),
        ("21:00", "today", None, None, None),
        ("06:00", "tomorrow", "Tomorrow, 29 Dec", "Start between 07:00", "07:00–"),  # noqa: RUF001
        ("13:00", "tomorrow", "Tomorrow, 29 Dec", "Start between 07:00", "07:00–"),  # noqa: RUF001
        ("20:00", "tomorrow", "Tomorrow, 29 Dec", "Start between 07:00", "07:00–"),  # noqa: RUF001
        # At midnight the entities still show the day before for a second.
        ("00:00", "today", "Today, 28 Dec", "Start between 07:00", "07:00–"),  # noqa: RUF001
        ("00:00", "tomorrow", "Tomorrow, 29 Dec", "Start between 07:00", "07:00–"),  # noqa: RUF001
    ],
)
async def test_either_day_at_any_time(
    hass: HomeAssistant,
    pushed: Pushed,
    days: Days,
    clock: str,
    day: str,
    title: str | None,
    laundry: str | None,
    riding: str | None,
) -> None:
    due = days.at(clock)
    await days.begin(due - timedelta(minutes=20))
    phone = await add_phone(hass)
    given = {**HOME, "phone": phone, "send_at": f"{clock}:00", "forecast_day": day}
    await automate(hass, given)

    await days.until(due)

    (sent,) = pushed.all
    if title is None:
        assert sent["message"] == CLEAR
        assert "title" not in sent
        return
    assert sent["title"] == f"SkyLuma · {title}"
    lines = dict(line.split(": ", 1) for line in sent["message"].split("\n"))
    expected = {"🧺 Laundry": laundry, "🏍️ Riding": riding}
    assert set(lines) == {label for label, text in expected.items() if text}
    for label, text in lines.items():
        assert text.startswith(expected[label] or "")


async def test_exactly_four_hours(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("07:10"), wet=[(MONDAY, 0, 10), (MONDAY, 14, 24)])
    phone = await add_phone(hass)
    given = {"laundry": HOME["laundry"], "phone": phone}
    await automate(hass, given, {**given, "send_at": "10:00:00"})

    await days.until(days.at("07:31"))
    assert [sent["message"] for sent in pushed.all] == [
        "🧺 Laundry: Start at 10:00 · Dry"
    ]
    pushed.clear()

    # At that very moment it is too late to begin.
    await days.until(days.at("10:00"))
    assert [sent["message"] for sent in pushed.all] == [CLEAR]


# --- Silence ----------------------------------------------------------------------


async def test_day_without_a_good_time_takes_the_old_message_away(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    tuesday = MONDAY + timedelta(days=1)
    await days.begin(days.at("07:10"), wet=[(tuesday, 0, 24)])
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone})
    await days.until(days.at("07:31"))
    await days.until(days.at("07:31", tuesday))

    first, second = pushed.all
    assert first["title"] == "SkyLuma · Today, 28 Dec"
    assert second == {"message": CLEAR, "data": first["data"], "phone": phone}


async def test_nothing_is_said_without_a_usable_forecast(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await days.begin(days.at("07:10"))
    phone = await add_phone(hass)
    given = {**HOME, "phone": phone}
    await automate(
        hass,
        given,
        {**given, "send_at": "12:30:00"},
        {**given, "send_at": "14:00:00"},
        {**given, "send_at": "16:00:00"},
    )
    sky.fails = True

    # An answer is used for six hours.
    await days.until(days.at("12:30"))
    assert [sent["message"] == CLEAR for sent in pushed.all] == [False, False]
    await days.until(days.at("14:00"))
    assert pushed.all[2]["message"] == CLEAR
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    await days.until(days.at("16:00"))
    assert [sent["message"] for sent in pushed.all[2:]] == [CLEAR, CLEAR]


async def test_one_sensor_that_is_gone_does_not_stop_the_other(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("07:10"), wet=SHOWERS)
    phone = await add_phone(hass)
    given = {**HOME, "motorcycle": "sensor.gone", "phone": phone}
    await automate(hass, given)

    await days.until(days.at("07:31"))

    (sent,) = pushed.all
    assert sent["message"].endswith("Start between 10:00 and 14:00 · Dry")


# --- Once a day -------------------------------------------------------------------


async def test_forecast_that_changes_sends_nothing_more(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await days.begin(days.at("07:10"))
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone})
    await days.until(days.at("07:31"))
    sky.wet = [(MONDAY, 9, 24)]
    await days.until(days.at("23:00"))
    assert len(pushed.all) == 1


async def test_only_on_the_chosen_days_of_the_week(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("07:10"))
    phone = await add_phone(hass)
    given = {**HOME, "phone": phone, "send_on": ["tue"], "forecast_day": "tomorrow"}
    await automate(hass, given)

    await days.until(days.at("07:31"))
    assert pushed.all == []
    # The day it is sent counts, not the day it is about.
    await days.until(days.at("07:31", MONDAY + timedelta(days=1)))
    assert [sent["title"] for sent in pushed.all] == ["SkyLuma · Tomorrow, 30 Dec"]


async def test_hour_that_comes_twice_sends_one_message(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sunday = date(2027, 10, 31)
    await days.begin(days.at("02:10", sunday))
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone, "send_at": "02:30:00"})

    await days.until(days.at("02:30", sunday))
    assert [sent["title"] for sent in pushed.all] == ["SkyLuma · Today, 31 Oct"]
    await days.until(days.at("02:30", sunday, fold=1))
    await days.until(days.at("04:00", sunday))
    assert len(pushed.all) == 1

    # And again on the next day.
    await days.until(days.at("02:30", sunday + timedelta(days=1)))
    assert len(pushed.all) == 2


async def test_hour_that_is_left_out_sends_none_that_day(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sunday = date(2027, 3, 28)
    await days.begin(days.at("01:10", sunday))
    phone = await add_phone(hass)
    await automate(
        hass,
        {**HOME, "phone": phone, "send_at": "02:30:00"},
        {**HOME, "phone": phone, "send_at": "07:30:00"},
    )
    await days.until(days.at("08:00", sunday))
    assert [sent["data"]["tag"] for sent in pushed.all] == ["skyluma_times_times_1"]


async def test_run_by_hand_before_does_not_replace_the_message(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("07:10"))
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone})
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": "automation.times_0"}
    )
    await days.until(days.at("07:20"))
    assert len(pushed.all) == 1
    await days.until(days.at("07:31"))
    assert len(pushed.all) == 2


async def test_restart_neither_sends_nor_makes_up(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    """Started at 07:40, after a run on the day before."""
    mock_restore_cache(
        hass,
        [
            State(
                "automation.times_0",
                "on",
                {"last_triggered": "2026-12-27T06:30:00.200000+00:00"},
            )
        ],
    )
    await days.begin(days.at("07:40"))
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone})
    async_fire_time_changed(hass)
    await days.until(days.at("23:00"))
    assert pushed.all == []
    await days.until(days.at("07:31", MONDAY + timedelta(days=1)))
    assert [sent["title"] for sent in pushed.all] == ["SkyLuma · Today, 29 Dec"]


async def test_restart_within_the_repeated_hour_sends_no_second_message(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sunday = date(2027, 10, 31)
    mock_restore_cache(
        hass,
        [
            State(
                "automation.times_0",
                "on",
                {"last_triggered": "2027-10-31T00:30:00.200000+00:00"},
            )
        ],
    )
    await days.begin(days.at("02:10", sunday, fold=1))
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone, "send_at": "02:30:00"})
    await days.until(days.at("02:30", sunday, fold=1))
    assert pushed.all == []


# --- Several automations and places -------------------------------------------------


async def test_two_automations_do_not_take_each_others_message_away(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("07:10"), wet=[(MONDAY, 0, 24)])
    phone = await add_phone(hass)
    same = {**HOME, "phone": phone}
    await automate(hass, same, {**same, "forecast_day": "tomorrow"})

    await days.until(days.at("07:31"))

    by_tag = {sent["data"]["tag"]: sent["message"] for sent in pushed.all}
    assert set(by_tag) == {"skyluma_times_times_0", "skyluma_times_times_1"}
    assert by_tag["skyluma_times_times_0"] == CLEAR
    assert by_tag["skyluma_times_times_1"] != CLEAR
    assert not any(tag.startswith("skyluma_ventilation") for tag in by_tag)


async def add_cabin(
    hass: HomeAssistant,
    days: Days,
    clock: FrozenDateTimeFactory,
    mock: AiohttpClientMocker,
    zone: str,
) -> None:
    """Add a second location with a forecast of its own."""
    url = "https://cabin.example"
    days.skies[url] = Sky(mock, clock, ZoneInfo(zone))
    days.serve()
    await setup_integration(hass, make_entry("Cabin", url, 10.0))


async def test_places_are_named_when_there_are_several(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    pushed: Pushed,
    days: Days,
) -> None:
    await days.begin(days.at("20:10"))
    # Already Tuesday there: 01:00.
    await add_cabin(hass, days, freezer, aioclient_mock, "Asia/Kolkata")
    phone = await add_phone(hass)
    evening = {"phone": phone, "send_at": "20:30:00"}
    await automate(
        hass,
        {**evening, **HOME, "forecast_day": "tomorrow"},
        {**evening, **CABIN},
        {**evening, "laundry": CABIN["laundry"], "motorcycle": HOME["motorcycle"]},
    )

    await days.until(days.at("20:31"))

    sent = {one["data"]["tag"][-1]: one for one in pushed.all}
    assert sent["0"]["title"] == "SkyLuma · Home · Tomorrow, 29 Dec"
    assert sent["1"]["title"] == "SkyLuma · Cabin · Today, 29 Dec"
    assert sent["1"]["message"].startswith("🧺 Laundry: Start between 07:00 and 17:00")
    # One message for two places: each line has its own place and day.
    assert sent["2"]["title"] == "SkyLuma · Today"
    assert sent["2"]["message"].startswith("🧺 Laundry (Cabin, 29 Dec): Start ")


@pytest.mark.parametrize(
    "zone",
    [
        "Asia/Kolkata",
        "Asia/Kathmandu",
        "Pacific/Kiritimati",
        "Pacific/Honolulu",
        "Australia/Lord_Howe",
    ],
)
async def test_zones_far_from_utc(
    hass: HomeAssistant, pushed: Pushed, days: Days, zone: str
) -> None:
    due = datetime(2026, 12, 28, 6, 0, tzinfo=ZoneInfo(zone))
    await days.begin(due - timedelta(minutes=20), zone=ZoneInfo(zone))
    phone = await add_phone(hass)
    given = {"laundry": HOME["laundry"], "phone": phone, "send_at": "06:00:00"}
    await automate(hass, given)

    await days.until(due)

    (sent,) = pushed.all
    assert sent["title"] == "SkyLuma · Today, 28 Dec"
    assert sent["message"] == "🧺 Laundry: Start between 07:00 and 17:00 · Dry"


@pytest.mark.parametrize(
    ("chosen", "message"),
    [
        ("laundry", "🧺 Άπλωμα: Απλώστε από τις 10:00 έως τις 14:00 · Χωρίς βροχή"),
        ("motorcycle", "🏍️ Μοτοσυκλέτα: 13:00–18:00 · Ριπές έως 22 km/h"),  # noqa: RUF001
    ],
)
async def test_message_is_greek_where_the_texts_are(
    hass: HomeAssistant, pushed: Pushed, days: Days, chosen: str, message: str
) -> None:
    hass.config.language = "el"
    await days.begin(days.at("07:10"), wet=SHOWERS)
    await automate(hass, {chosen: HOME[chosen], "phone": await add_phone(hass)})
    await days.until(days.at("07:31"))

    (sent,) = pushed.all
    assert sent["title"] == "SkyLuma · Σήμερα, 28 Δεκ"
    assert sent["message"] == message


@pytest.mark.parametrize("language", [*LANGUAGES, "es-419"])
async def test_message_is_in_the_language_of_the_texts(
    hass: HomeAssistant, pushed: Pushed, days: Days, language: str
) -> None:
    await days.begin(days.at("07:10"), wet=SHOWERS)
    await hass.config.async_update(language=language)
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await days.until(days.at("07:31"))

    words = blueprint_words("good_times_outdoors")[spoken(language)]
    date = words["date"] % (28, words["months"].split()[-1])
    (sent,) = pushed.all
    assert sent["title"] == f"SkyLuma · {words['today']}, {date}"
    said = {}
    for one, entity_id in HOME.items():
        shown = hass.states.get(entity_id)
        assert shown is not None
        said[one] = shown.attributes["today_summary"]
    assert sent["message"].splitlines() == [
        f"🧺 {words['laundry']}{words['colon']}{said['laundry']}",
        f"🏍️ {words['riding']}{words['colon']}{said['motorcycle']}",
    ]


# A day of each language as the Unicode CLDR writes it, in its short form: what
# `Intl.DateTimeFormat(language, {day: "numeric", month: "short"})` gives, by CLDR 48.
# Portuguese is that of Brazil, because Portugal has the month as a number there,
# and English has "Sep", which only British English writes "Sept".
DATES = {
    "en": ("28 {}", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec"),
    "el": ("28 {}", "Ιαν Φεβ Μαρ Απρ Μαΐ Ιουν Ιουλ Αυγ Σεπ Οκτ Νοε Δεκ"),  # noqa: RUF001
    "de": ("28. {}", "Jan. Feb. März Apr. Mai Juni Juli Aug. Sept. Okt. Nov. Dez."),
    "es": ("28 {}", "ene feb mar abr may jun jul ago sept oct nov dic"),
    "fr": (
        "28 {}",
        "janv. févr. mars avr. mai juin juil. août sept. oct. nov. déc.",
    ),
    "it": ("28 {}", "gen feb mar apr mag giu lug ago set ott nov dic"),
    "pt": (
        "28 de {}",
        "jan. fev. mar. abr. mai. jun. jul. ago. set. out. nov. dez.",
    ),
    "nl": ("28 {}", "jan feb mrt apr mei jun jul aug sep okt nov dec"),
    "sv": ("28 {}", "jan. feb. mars apr. maj juni juli aug. sep. okt. nov. dec."),
    "da": ("28. {}", "jan. feb. mar. apr. maj jun. jul. aug. sep. okt. nov. dec."),
    "nb": ("28. {}", "jan. feb. mars apr. mai juni juli aug. sep. okt. nov. des."),
    "fi": ("28.{}.", "1 2 3 4 5 6 7 8 9 10 11 12"),
    "pl": ("28 {}", "sty lut mar kwi maj cze lip sie wrz paź lis gru"),
    "ro": ("28 {}", "ian. feb. mar. apr. mai iun. iul. aug. sept. oct. nov. dec."),
    "bg": ("28.{}", "01 02 03 04 05 06 07 08 09 10 11 12"),
    "tr": ("28 {}", "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara"),
}


def test_dates_are_written_as_the_languages_write_them() -> None:
    table = blueprint_words("good_times_outdoors")
    assert table.keys() == DATES.keys()
    for language, (day, months) in DATES.items():
        words = table[language]
        own = [words["date"] % (28, month) for month in words["months"].split()]
        assert own == [day.format(month) for month in months.split()], language


@pytest.mark.parametrize(
    ("language", "month", "title"),
    [
        ("en", 1, "SkyLuma · Today, 28 Jan"),
        ("de", 3, "SkyLuma · Heute, 28. März"),
        ("pt", 5, "SkyLuma · Hoje, 28 de mai."),
        ("fi", 6, "SkyLuma · Tänään, 28.6."),
        ("bg", 7, "SkyLuma · Днес, 28.07"),
        ("fr", 8, "SkyLuma · Aujourd’hui, 28 août"),  # noqa: RUF001
        ("pl", 9, "SkyLuma · Dziś, 28 wrz"),
        ("tr", 11, "SkyLuma · Bugün, 28 Kas"),
    ],
)
async def test_message_names_the_month(
    hass: HomeAssistant,
    pushed: Pushed,
    days: Days,
    language: str,
    month: int,
    title: str,
) -> None:
    await days.begin(days.at("07:10", date(2027, month, 28)))
    await hass.config.async_update(language=language)
    given = {"laundry": HOME["laundry"], "phone": await add_phone(hass)}
    await automate(hass, given)
    await days.until(days.at("07:31", date(2027, month, 28)))

    (sent,) = pushed.all
    assert sent["title"] == title


@pytest.mark.parametrize("without", ["removed", "unavailable", "never there", "older"])
@pytest.mark.parametrize("left", ["laundry", "motorcycle"])
async def test_language_is_that_of_the_sensor_that_tells_it(
    hass: HomeAssistant, pushed: Pushed, days: Days, left: str, without: str
) -> None:
    hass.config.language = "el"
    await days.begin(days.at("07:10"), wet=SHOWERS)
    given = {**HOME, "phone": await add_phone(hass)}
    other = "motorcycle" if left == "laundry" else "laundry"
    if without == "never there":
        given[other] = "sensor.gone"
    await automate(hass, given)
    await days.until(days.at("07:29"))
    before = hass.states.get(HOME[other])
    assert before is not None
    if without == "removed":
        er.async_get(hass).async_remove(HOME[other])
        await hass.async_block_till_done()
        assert hass.states.get(HOME[other]) is None
    elif without == "unavailable":
        hass.states.async_set(HOME[other], "unavailable")
    elif without == "older":
        told = {k: v for k, v in before.attributes.items() if k != "text_language"}
        hass.states.async_set(HOME[other], before.state, told)
    await days.until(days.at("07:31"))

    (sent,) = pushed.all
    # The day is in the title, or in the line where only that has a place.
    assert sent["title"].startswith("SkyLuma · Σήμερα")
    assert "28 Δεκ" in sent["title"] + sent["message"]
    lines = sent["message"].splitlines()
    labels = {"laundry": "🧺 Άπλωμα", "motorcycle": "🏍️ Μοτοσυκλέτα"}
    expected = list(labels) if without == "older" else [left]
    assert len(lines) == len(expected)
    for line, one in zip(lines, expected, strict=True):
        assert line.startswith(labels[one])


@pytest.mark.parametrize("chosen", [["laundry"], ["motorcycle"], [*HOME]])
async def test_message_is_english_where_no_sensor_tells_the_language(
    hass: HomeAssistant, pushed: Pushed, days: Days, chosen: list[str]
) -> None:
    """As with a version of SkyLuma that knew English only."""
    await days.begin(days.at("07:10"), wet=SHOWERS)
    given = {one: HOME[one] for one in chosen}
    await automate(hass, {**given, "phone": await add_phone(hass)})
    await days.until(days.at("07:29"))
    for entity_id in given.values():
        now = hass.states.get(entity_id)
        assert now is not None
        told = {k: v for k, v in now.attributes.items() if k != "text_language"}
        hass.states.async_set(entity_id, now.state, told)
    await days.until(days.at("07:31"))

    (sent,) = pushed.all
    assert sent["title"] == "SkyLuma · Today, 28 Dec"
    assert len(sent["message"].splitlines()) == len(chosen)

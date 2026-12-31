"""Shared fixtures for the SkyLuma tests."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import re
import sys
from types import ModuleType
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import section
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
import yaml

from custom_components.skyluma.const import DOMAIN, SOURCE_OPEN_METEO, SOURCE_SKYLUMA
from custom_components.skyluma.sensor import (
    ActivitySensor,
    VentilationRecommendationSensor,
)

URL = "https://skyluma.test"
ENVIRONMENT_URL = f"{URL}/api/environment"
WEATHER_URL = f"{URL}/api/weather"
LATITUDE = 37.98
LONGITUDE = 23.73


# The recorded answers in tests/fixtures were served at this time. They hold
# the forecast hours 12:00, 13:00 and 14:00 UTC.
RECORDED_AT = datetime(2026, 12, 26, 12, 18, 41, tzinfo=UTC)


def load_fixture(name: str) -> dict[str, Any]:
    """Load a recorded SkyLuma answer."""
    path = Path(__file__).parent / "fixtures" / name
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


@pytest.fixture
def environment_response() -> dict[str, Any]:
    """Return a recorded `/api/environment` answer."""
    return load_fixture("environment.json")


@pytest.fixture
def weather_response() -> dict[str, Any]:
    """Return a recorded `/api/weather` answer."""
    return load_fixture("weather.json")


@pytest.fixture
def mock_skyluma(
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> AiohttpClientMocker:
    """Answer both SkyLuma endpoints with the recorded responses."""
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    return aioclient_mock


def make_entry(options: dict[str, str] | None = None) -> MockConfigEntry:
    """Return a SkyLuma config entry that is not yet added to Home Assistant."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Home",
        data={CONF_URL: URL, CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
        options=options or {},
    )


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Return a SkyLuma config entry without indoor sensors."""
    return make_entry()


@pytest.fixture
def recorded_time(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    """Set the clock to the moment the recorded answers were served."""
    freezer.move_to(RECORDED_AT)
    return freezer


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Add a config entry to Home Assistant and set it up."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def reported_earlier(hass: HomeAssistant, entity_id: str, minutes: float) -> None:
    """Make a sensor's last report this many minutes old, as if silent since then."""
    state = hass.states.get(entity_id)
    assert state is not None
    reported_at = dt_util.utcnow() - timedelta(minutes=minutes)
    hass.states.async_set(
        entity_id,
        state.state,
        state.attributes,
        timestamp=reported_at.timestamp(),
    )


async def advance(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta
) -> None:
    """Move the clock forward and let everything that became due run."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    # Scheduled coordinator refreshes run as background tasks.
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.fixture(autouse=True)
def storage(hass_storage: dict[str, Any]) -> dict[str, Any]:
    """Keep everything Home Assistant stores in memory instead of on disk."""
    return hass_storage


@pytest.fixture(scope="session")
def frontend_files(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Return a folder that stands for the built frontend, which is not installed."""
    return tmp_path_factory.mktemp("hass_frontend")


@pytest.fixture(autouse=True)
def frontend(frontend_files: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Let Home Assistant set up its frontend integration without the frontend.

    SkyLuma depends on it to load the dashboard card.
    """
    package = ModuleType("hass_frontend")
    package.where = lambda: frontend_files  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "hass_frontend", package)


@pytest.fixture
def serve(
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
):
    """Return a function that makes SkyLuma answer with the given conditions."""

    def serve(
        *, outdoor_pm25: float | None = 8.0, temperature: float | None = 18.0
    ) -> None:
        aioclient_mock.clear_requests()
        if outdoor_pm25 is None:
            aioclient_mock.get(ENVIRONMENT_URL, status=503)
        else:
            for hour in environment_response["hourly"]:
                hour["pm25"] = outdoor_pm25
            aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
        if temperature is None:
            aioclient_mock.get(WEATHER_URL, status=503)
        else:
            weather_response["current"]["temperature"] = temperature
            for hour in weather_response["hourly"]:
                hour["temperature"] = temperature
            aioclient_mock.get(WEATHER_URL, json=weather_response)

    return serve


def form_fields(result: Any) -> dict[Any, Any]:
    """Return the fields of a form by their key, whatever section they are in."""
    fields: dict[Any, Any] = {}
    for key, value in result["data_schema"].schema.items():
        if isinstance(value, section):
            fields.update(value.schema.schema)
        else:
            fields[key] = value
    return fields


def options_input(result: Any, flat: dict[str, Any]) -> dict[str, Any]:
    """Arrange a flat submission the way the options form sends it.

    The form has sections; `flat` names fields by their key alone. What is
    not named is left out, as before the form had sections: a sensor is then
    cleared and a limit takes its default.
    """
    given: dict[str, Any] = {}
    known: set[str] = set()
    for name, value in result["data_schema"].schema.items():
        if isinstance(value, section):
            inside = {str(key) for key in value.schema.schema}
            given[str(name)] = {key: flat[key] for key in inside if key in flat}
            known |= inside
        else:
            known.add(str(name))
            if str(name) in flat:
                given[str(name)] = flat[str(name)]
    assert set(flat) <= known, f"not in the form: {set(flat) - known}"
    return given


async def configure_options(
    hass: HomeAssistant, flow_id: str, flat: dict[str, Any]
) -> Any:
    """Submit the options form that is being shown."""
    # The form as it was last shown; the manager's own lookup leaves the
    # fields out.
    shown = hass.config_entries.options._progress[flow_id].cur_step
    assert shown is not None
    return await hass.config_entries.options.async_configure(
        flow_id, options_input(shown, flat)
    )


async def configure_flow(
    hass: HomeAssistant, flow_id: str, user_input: dict[str, Any]
) -> Any:
    """Submit a step of the config flow.

    At the menu that asks for the source, the input says which one is
    meant: with a server address it is for a SkyLuma server, with a
    location alone for Open-Meteo itself. The source is chosen and its form
    submitted. A new location is called Athens, unless the input has a name:
    an empty one stands for a field that was left empty.
    """
    flow = hass.config_entries.flow
    step = flow.async_get(flow_id)["step_id"]
    if step in ("user", "reconfigure"):
        source = SOURCE_SKYLUMA if CONF_URL in user_input else SOURCE_OPEN_METEO
        prefix = "" if step == "user" else "reconfigure_"
        result = await flow.async_configure(
            flow_id, {"next_step_id": f"{prefix}{source}"}
        )
        assert result["step_id"] == f"{prefix}{source}"
    if step in ("user", SOURCE_OPEN_METEO, SOURCE_SKYLUMA):
        user_input = {CONF_NAME: "Athens"} | user_input
    return await flow.async_configure(flow_id, user_input)


BLUEPRINT_NAMES = (
    "bring_laundry_in",
    "good_times_outdoors",
    "ventilation_recommendation",
)


def blueprint_words(name: str) -> dict[str, dict[str, str]]:
    """Return the fixed words of a blueprint by language, as they are written there."""
    folder = Path(__file__).parents[1] / "blueprints/automation/skyluma"
    text = (folder / f"{name}.yaml").read_text()
    found = re.search(r"^( +)words:\n((?:\1 .*\n)+)", text, re.MULTILINE)
    assert found is not None
    words: dict[str, dict[str, str]] = yaml.safe_load(found[2])
    return words


@pytest.fixture
def tell_language(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Return a function that changes what the sensors tell of their language.

    Without one they tell none, as in SkyLuma 0.4.0 and 0.5.0. That attribute
    is all that those versions lack of what the blueprints read.
    """

    def tell(**told: Any) -> None:
        for sensor in (VentilationRecommendationSensor, ActivitySensor):
            real = sensor.extra_state_attributes.fget
            assert real is not None

            def attributes(self: Any, real: Any = real) -> dict[str, Any]:
                own = dict(real(self))
                del own["text_language"]
                return own | told

            monkeypatch.setattr(sensor, "extra_state_attributes", property(attributes))

    return tell


# What a sensor can tell of its language that no blueprint has words for: nothing,
# as older versions do, and a language of a later version.
UNKNOWN_LANGUAGES = [
    pytest.param({}, id="older version"),
    pytest.param({"text_language": None}, id="none"),
    pytest.param({"text_language": ""}, id="empty"),
    pytest.param({"text_language": "xx"}, id="unsupported"),
]

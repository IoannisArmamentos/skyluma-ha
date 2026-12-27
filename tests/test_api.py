"""Tests for the SkyLuma API client."""

import asyncio
import json
from pathlib import Path
import tomllib
from typing import Any

from aiohttp import ClientConnectionError, ClientSession, web
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.api import (
    USER_AGENT,
    SkyLumaClient,
    SkyLumaConnectionError,
    SkyLumaResponseError,
    normalize_url,
)
from custom_components.skyluma.coordinator import async_check_source

from .conftest import (
    ENVIRONMENT_URL,
    LATITUDE,
    LONGITUDE,
    URL,
    WEATHER_URL,
    make_entry,
)

REPOSITORY = Path(__file__).parent.parent


@pytest.fixture
async def client(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> SkyLumaClient:
    """Return a client whose session is the mocked one."""
    return SkyLumaClient(async_get_clientsession(hass), URL)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://skyluma.app", "https://skyluma.app"),
        ("https://skyluma.app/", "https://skyluma.app"),
        (" https://skyluma.app/api/ ", "https://skyluma.app"),
        ("http://192.168.1.20:8080", "http://192.168.1.20:8080"),
        ("http://nas.local:8080/skyluma/api", "http://nas.local:8080/skyluma"),
    ],
)
def test_normalize_url(value: str, expected: str) -> None:
    assert normalize_url(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "skyluma.app",
        "ftp://skyluma.app",
        "https://",
        "https://user:secret@skyluma.app",
        "https://skyluma.app?latitude=1",
        "https://skyluma.app/#top",
    ],
)
def test_normalize_url_rejects(value: str) -> None:
    with pytest.raises(ValueError):  # noqa: PT011
        normalize_url(value)


async def test_get_environment(
    client: SkyLumaClient, mock_skyluma: AiohttpClientMocker
) -> None:
    data = await client.async_get_environment(LATITUDE, LONGITUDE)

    assert data.current is not None
    assert data.current.pm25 == 4.3
    method, url, _, headers = mock_skyluma.mock_calls[0]
    assert method == "GET"
    assert str(url) == f"{ENVIRONMENT_URL}?latitude=37.98&longitude=23.73"
    assert headers["Accept"] == "application/json"
    assert headers["User-Agent"] == "SkyLuma-HA/0.1.0"


async def test_get_weather(
    client: SkyLumaClient, mock_skyluma: AiohttpClientMocker
) -> None:
    data = await client.async_get_weather(LATITUDE, LONGITUDE)

    assert data.current.temperature == 11.3
    assert str(mock_skyluma.mock_calls[0][1]) == (
        f"{WEATHER_URL}?latitude=37.98&longitude=23.73"
    )


@pytest.mark.parametrize("status", [429, 500, 502, 503])
async def test_temporary_failure(
    client: SkyLumaClient, aioclient_mock: AiohttpClientMocker, status: int
) -> None:
    aioclient_mock.get(
        ENVIRONMENT_URL,
        status=status,
        json={"status": status, "code": "RETRYABLE_OVERLOAD"},
        headers={"Retry-After": "30"},
    )

    with pytest.raises(SkyLumaConnectionError) as error:
        await client.async_get_environment(LATITUDE, LONGITUDE)

    assert error.value.retry_after == 30


@pytest.mark.parametrize("retry_after", ["soon", "0", "-5"])
async def test_unusable_retry_after_is_ignored(
    client: SkyLumaClient, aioclient_mock: AiohttpClientMocker, retry_after: str
) -> None:
    aioclient_mock.get(
        ENVIRONMENT_URL, status=503, headers={"Retry-After": retry_after}
    )

    with pytest.raises(SkyLumaConnectionError) as error:
        await client.async_get_environment(LATITUDE, LONGITUDE)

    assert error.value.retry_after is None


@pytest.mark.parametrize(
    "exc", [TimeoutError(), ConnectionResetError(), ClientConnectionError()]
)
async def test_transport_failure(
    client: SkyLumaClient, aioclient_mock: AiohttpClientMocker, exc: Exception
) -> None:
    aioclient_mock.get(WEATHER_URL, exc=exc)

    with pytest.raises(SkyLumaConnectionError):
        await client.async_get_weather(LATITUDE, LONGITUDE)


@pytest.mark.parametrize(
    "response",
    [
        {"status": 400, "json": {"status": 400, "messages": ["Latitude must be less"]}},
        {"status": 404, "text": "Not found"},
        {"status": 301, "text": ""},
        {"status": 200, "text": "<html>Welcome</html>"},
        {"status": 200, "json": {"unexpected": True}},
        {"status": 200, "json": []},
    ],
)
async def test_unusable_answer(
    client: SkyLumaClient,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, **response)
    aioclient_mock.get(WEATHER_URL, **response)

    with pytest.raises(SkyLumaResponseError):
        await client.async_get_environment(LATITUDE, LONGITUDE)
    with pytest.raises(SkyLumaResponseError):
        await client.async_get_weather(LATITUDE, LONGITUDE)


async def test_oversized_answer(
    client: SkyLumaClient, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, content=b" " * (2 * 1024 * 1024 + 1))

    with pytest.raises(SkyLumaResponseError, match="too large"):
        await client.async_get_environment(LATITUDE, LONGITUDE)


@pytest.mark.usefixtures("socket_enabled")
async def test_answer_that_arrives_in_several_chunks(
    aiohttp_server: Any, environment_response: dict[str, Any]
) -> None:
    """Read the whole body from a real connection, not only its first chunk."""
    body = json.dumps(environment_response).encode()

    async def handler(request: web.Request) -> web.StreamResponse:
        response = web.StreamResponse(headers={"Content-Type": "application/json"})
        await response.prepare(request)
        for start in range(0, len(body), 512):
            await response.write(body[start : start + 512])
            await asyncio.sleep(0)
        return response

    app = web.Application()
    app.router.add_get("/api/environment", handler)
    server = await aiohttp_server(app)

    async with ClientSession() as session:
        client = SkyLumaClient(session, str(server.make_url("")))
        data = await client.async_get_environment(LATITUDE, LONGITUDE)

    assert data.current is not None
    assert data.current.pm25 == 4.3
    assert len(data.hourly) == 3


def test_client_names_the_version_of_the_integration() -> None:
    manifest = json.loads(
        (REPOSITORY / "custom_components/skyluma/manifest.json").read_text()
    )
    project = tomllib.loads((REPOSITORY / "pyproject.toml").read_text())

    assert f"SkyLuma-HA/{manifest['version']}" == USER_AGENT
    assert project["project"]["version"] == manifest["version"]


@pytest.mark.usefixtures("socket_enabled")
async def test_every_request_names_the_integration_and_no_other_request_does(
    hass: HomeAssistant,
    aiohttp_server: Any,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> None:
    """What a real server receives, through Home Assistant's own session."""
    received: list[tuple[str, dict[str, str]]] = []
    fail = False

    def answer(body: dict[str, Any]) -> Any:
        async def handler(request: web.Request) -> web.Response:
            received.append((request.path, dict(request.headers)))
            if fail:
                return web.Response(status=503)
            return web.json_response(body)

        return handler

    app = web.Application()
    app.router.add_get("/api/environment", answer(environment_response))
    app.router.add_get("/api/weather", answer(weather_response))
    app.router.add_get("/elsewhere", answer({}))
    server = await aiohttp_server(app)
    url = str(server.make_url("")).rstrip("/")

    # The check of a new configuration, then the setup that follows it.
    await async_check_source(hass, url, LATITUDE, LONGITUDE)
    entry = make_entry()
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_URL: url})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert [path for path, _ in received] == ["/api/environment", "/api/weather"]

    # A request that fails, as a retry or a refresh by hand would be sent.
    fail = True
    client = SkyLumaClient(async_get_clientsession(hass), url)
    with pytest.raises(SkyLumaConnectionError):
        await client.async_get_weather(LATITUDE, LONGITUDE)
    with pytest.raises(SkyLumaConnectionError):
        await client.async_get_environment(LATITUDE, LONGITUDE)

    assert len(received) == 4
    for _, headers in received:
        assert headers["User-Agent"] == "SkyLuma-HA/0.1.0"
        assert headers["Accept"] == "application/json"

    # Someone else's request through the same session is as it was.
    fail = False
    session = async_get_clientsession(hass)
    async with session.get(server.make_url("/elsewhere")) as response:
        assert response.status == 200
    other = received[-1][1]["User-Agent"]
    assert other.startswith("HomeAssistant/")
    assert "SkyLuma" not in other
    assert "User-Agent" not in session.headers or session.headers[
        "User-Agent"
    ].startswith("HomeAssistant/")

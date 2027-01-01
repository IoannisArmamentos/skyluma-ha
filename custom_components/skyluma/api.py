"""Client for the SkyLuma REST API."""

import json
import math
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout, StreamReader
from yarl import URL

from .models import EnvironmentData, InvalidResponseError, WeatherData

# A SkyLuma server gives up on its own upstream calls after 23 seconds.
REQUEST_TIMEOUT = ClientTimeout(total=30)
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
# Tells the source which client is asking, so that it can tell this integration
# from other Home Assistant traffic. The version is the one in manifest.json.
USER_AGENT = "SkyLuma-HA/0.7.1"


class SkyLumaError(Exception):
    """Base class for SkyLuma API errors."""


class SkyLumaConnectionError(SkyLumaError):
    """SkyLuma could not be reached or is temporarily unable to answer."""

    def __init__(self, message: str, *, retry_after: float | None = None) -> None:
        """Keep the server's Retry-After hint, in seconds, when it sent one."""
        super().__init__(message)
        self.retry_after = retry_after


class SkyLumaResponseError(SkyLumaError):
    """SkyLuma answered with something this client does not understand."""


def normalize_url(value: str) -> str:
    """Return the base URL of a SkyLuma server, without path or trailing slash.

    Raises ValueError when the value is not an absolute HTTP or HTTPS URL.
    """
    url = URL(value.strip())
    if url.scheme not in ("http", "https") or not url.host:
        raise ValueError("not an HTTP or HTTPS URL")
    if url.user or url.password or url.query_string or url.fragment:
        raise ValueError("credentials, query and fragment are not supported")
    path = url.path.rstrip("/").removesuffix("/api")
    return str(url.with_path(path)).rstrip("/")


def _retry_after(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        seconds = float(value)
    except ValueError:
        return None
    # "inf" and "1e999" are numbers to float(), but no time to wait.
    return seconds if math.isfinite(seconds) and seconds > 0 else None


async def _read_limited(stream: StreamReader) -> bytes:
    """Read a body to its end, stopping once it exceeds the size limit."""
    body = bytearray()
    async for chunk in stream.iter_any():
        body += chunk
        if len(body) > MAX_RESPONSE_BYTES:
            break
    return bytes(body)


async def async_get_json(
    session: ClientSession,
    url: URL | str,
    params: dict[str, str],
    service: str,
    what: str,
) -> Any:
    """Return the JSON a service answers a read-only request with.

    Raises SkyLumaConnectionError when the service cannot be reached or is
    temporarily unable to answer, and SkyLumaResponseError for any other
    answer that is not the JSON asked for.
    """
    try:
        async with session.get(
            url,
            params=params,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
        ) as response:
            status = response.status
            retry_after = _retry_after(response.headers.get("Retry-After"))
            body = await _read_limited(response.content)
    except TimeoutError as err:
        raise SkyLumaConnectionError(f"Timeout requesting {what}") from err
    except (ClientError, OSError) as err:
        raise SkyLumaConnectionError(
            f"Error requesting {what}: {type(err).__name__}"
        ) from err

    if status >= 500 or status == 429:
        raise SkyLumaConnectionError(
            f"{service} answered {status} for {what}", retry_after=retry_after
        )
    if status != 200:
        raise SkyLumaResponseError(f"{service} answered {status} for {what}")
    if len(body) > MAX_RESPONSE_BYTES:
        raise SkyLumaResponseError(f"Response for {what} is too large")
    try:
        return json.loads(body)
    except ValueError as err:
        raise SkyLumaResponseError(f"Response for {what} is not JSON") from err


class SkyLumaClient:
    """Read-only access to one SkyLuma server."""

    def __init__(self, session: ClientSession, base_url: str) -> None:
        """Create a client that sends its requests through `session`."""
        self._session = session
        self._api = URL(base_url) / "api"

    async def async_get_environment(
        self, latitude: float, longitude: float
    ) -> EnvironmentData:
        """Return the air-quality forecast for a location."""
        data = await self._get(
            "environment", {"latitude": str(latitude), "longitude": str(longitude)}
        )
        try:
            return EnvironmentData.from_api(data)
        except InvalidResponseError as err:
            raise SkyLumaResponseError(f"Invalid environment response: {err}") from err

    async def async_get_weather(self, latitude: float, longitude: float) -> WeatherData:
        """Return the weather forecast for a location."""
        data = await self._get(
            "weather", {"latitude": str(latitude), "longitude": str(longitude)}
        )
        try:
            return WeatherData.from_api(data)
        except InvalidResponseError as err:
            raise SkyLumaResponseError(f"Invalid weather response: {err}") from err

    async def _get(self, path: str, params: dict[str, str]) -> Any:
        return await async_get_json(
            self._session, self._api / path, params, "SkyLuma", path
        )

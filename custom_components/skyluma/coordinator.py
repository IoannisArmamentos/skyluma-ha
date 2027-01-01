"""Data update coordinator for the SkyLuma integration."""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta, tzinfo
from typing import TYPE_CHECKING, Any, override

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from .api import (
    SkyLumaClient,
    SkyLumaConnectionError,
    SkyLumaError,
    SkyLumaResponseError,
)
from .const import (
    CONF_SOURCE,
    DOMAIN,
    ENVIRONMENT_INTERVAL,
    ENVIRONMENT_RETRY_INTERVAL,
    LOGGER,
    MAX_RETRY_AFTER,
    REQUESTED_REFRESH_INTERVAL,
    SOURCE_OPEN_METEO,
    WEATHER_INTERVAL,
    WEATHER_RETRY_INTERVAL,
)
from .context import OutdoorData
from .health import Endpoint, EndpointError, EndpointStatus
from .models import EnvironmentData, WeatherData
from .open_meteo import OpenMeteoClient

if TYPE_CHECKING:
    from .manager import SkyLumaContext

type SkyLumaConfigEntry = ConfigEntry[SkyLumaRuntimeData]

# Home Assistant may run a planned update almost a second early. Planning it
# this much later keeps it from arriving before a request is allowed again.
_SCHEDULE_MARGIN = timedelta(seconds=1)
_ALWAYS = datetime.min.replace(tzinfo=UTC)


@dataclass(slots=True, kw_only=True)
class SkyLumaRuntimeData:
    """What a loaded config entry keeps at runtime."""

    coordinator: SkyLumaCoordinator
    context: SkyLumaContext


@dataclass(slots=True)
class _Endpoint:
    """When one SkyLuma endpoint was last asked and when it may be asked again."""

    name: str
    # Time between two regular requests.
    interval: timedelta
    # Time after an answer before the user's request is passed on.
    requested_interval: timedelta
    # Time after a failed request before any further request.
    retry_interval: timedelta
    attempted_at: datetime | None = None
    succeeded: bool = False
    # Until when SkyLuma asked not to be called, with Retry-After.
    retry_at: datetime | None = None
    failing: bool = False
    # How the last request that ended went, for the user. Unlike `succeeded`
    # it does not change while a request is under way.
    answered: bool | None = None
    error: EndpointError | None = None
    failed_until: datetime | None = None

    def due_at(self, *, on_request: bool) -> datetime:
        """Return from when the endpoint may be asked.

        The time runs from the last attempt, answered or not. After a failure
        it is the same for everyone who asks, so that nothing gets around it.
        """
        if self.attempted_at is None:
            return _ALWAYS
        if not self.succeeded:
            wait = self.retry_interval
        elif on_request:
            wait = self.requested_interval
        else:
            wait = self.interval
        due = self.attempted_at + wait
        return due if self.retry_at is None else max(due, self.retry_at)

    def status(self, last_success: datetime | None) -> EndpointStatus:
        """Describe how the requests are going, for the user."""
        return EndpointStatus(
            connected=self.answered,
            last_success=last_success,
            retry_at=self.failed_until,
            error=self.error,
        )

    def begin(self, now: datetime) -> None:
        """Note that a request is being made."""
        self.attempted_at = now
        # Until it has ended well, it counts as failed.
        self.succeeded = False

    def record(self, result: object, now: datetime) -> None:
        """Note how the request that was just made ended."""
        self.succeeded = not isinstance(result, BaseException)
        self.retry_at = None
        self.answered = self.succeeded
        self.error = self.failed_until = None
        if isinstance(result, SkyLumaConnectionError) and result.retry_after:
            # Limited as a number: a timedelta cannot hold every float.
            self.retry_at = now + timedelta(
                seconds=min(result.retry_after, MAX_RETRY_AFTER.total_seconds())
            )
        if isinstance(result, BaseException):
            self.error = (
                EndpointError.INVALID_RESPONSE
                if isinstance(result, SkyLumaResponseError)
                else EndpointError.CANNOT_CONNECT
            )
            self.failed_until = self.due_at(on_request=False)
            if not self.failing:
                self.failing = True
                LOGGER.warning(
                    "SkyLuma %s forecast is unavailable: %s", self.name, result
                )
        elif self.failing:
            self.failing = False
            LOGGER.info("SkyLuma %s forecast is available again", self.name)


@dataclass(slots=True)
class _Outdoor:
    """What is known from one source about one location.

    The source is Open-Meteo or one SkyLuma server. What is known belongs to it
    and the location, not to a config entry, and is kept in memory. A reload, a
    repeated setup and the check of a configuration therefore all see when the
    source was last asked.
    """

    data: OutdoorData | None = None
    # The time zone the weather answer names, once it was looked up. Looking
    # it up reads a file, which is why it is done once and kept here.
    zone_name: str | None = None
    zone: tzinfo | None = None
    # The same for the zone the environment answer names.
    environment_zone_name: str | None = None
    environment_zone: tzinfo | None = None
    environment: _Endpoint = field(
        default_factory=lambda: _Endpoint(
            "air quality",
            ENVIRONMENT_INTERVAL,
            ENVIRONMENT_RETRY_INTERVAL,
            ENVIRONMENT_RETRY_INTERVAL,
        )
    )
    weather: _Endpoint = field(
        default_factory=lambda: _Endpoint(
            "weather",
            WEATHER_INTERVAL,
            REQUESTED_REFRESH_INTERVAL,
            WEATHER_RETRY_INTERVAL,
        )
    )
    # One request at a time, whoever makes it.
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    # How many coordinators are working with it at the moment.
    users: int = 0

    def free_at(self) -> datetime:
        """Return from when both endpoints may be asked by the schedule."""
        return max(
            self.environment.due_at(on_request=False),
            self.weather.due_at(on_request=False),
        )


type _Source = tuple[str, float, float]
# What stands for Open-Meteo itself where a server has its address.
_OPEN_METEO = "open-meteo"


def server_url(data: Mapping[str, Any]) -> str | None:
    """Return the SkyLuma server an entry asks, or None when it asks Open-Meteo."""
    if data.get(CONF_SOURCE) == SOURCE_OPEN_METEO:
        return None
    url: str = data[CONF_URL]
    return url


@callback
def _async_client(
    hass: HomeAssistant, url: str | None
) -> SkyLumaClient | OpenMeteoClient:
    """Return the client for a SkyLuma server, or without one for Open-Meteo."""
    session = async_get_clientsession(hass)
    return OpenMeteoClient(session) if url is None else SkyLumaClient(session, url)


_OUTDOOR: HassKey[dict[_Source, _Outdoor]] = HassKey(f"{DOMAIN}_outdoor")


@callback
def _async_outdoor(hass: HomeAssistant, source: _Source) -> _Outdoor:
    """Return what is kept about a source and location, starting it if needed."""
    kept = hass.data.setdefault(_OUTDOOR, {})
    if (outdoor := kept.get(source)) is None:
        # What no longer holds any request back is not worth keeping.
        now = dt_util.utcnow()
        for other in [
            key
            for key, value in kept.items()
            if not value.users and value.free_at() <= now
        ]:
            del kept[other]
        outdoor = kept[source] = _Outdoor()
    return outdoor


class SkyLumaNotAskedError(SkyLumaError):
    """The source was not asked, because the last request is too recent."""


@callback
def async_source_retry_at(
    hass: HomeAssistant, url: str | None, latitude: float, longitude: float
) -> datetime | None:
    """Return from when a source may be checked again for a location.

    `url` is the SkyLuma server, or None for Open-Meteo itself.
    None when it may be checked now.
    """
    source = (url or _OPEN_METEO, latitude, longitude)
    if (outdoor := hass.data.get(_OUTDOOR, {}).get(source)) is None:
        return None
    due = outdoor.environment.due_at(on_request=True)
    return due if due > dt_util.utcnow() else None


async def async_check_source(
    hass: HomeAssistant, url: str | None, latitude: float, longitude: float
) -> None:
    """Check that a source answers for a location.

    `url` is the SkyLuma server, or None for Open-Meteo itself.

    The check is an air-quality request like any other. An answer from the
    last 30 minutes is taken as the result, and the answer of a new request
    is kept for the setup that follows, so that one configuration costs one
    request. Raises `SkyLumaError` when the source does not answer properly,
    and `SkyLumaNotAskedError` when it failed too recently to be asked again.
    """
    outdoor = _async_outdoor(hass, (url or _OPEN_METEO, latitude, longitude))
    async with outdoor.lock:
        endpoint = outdoor.environment
        started = dt_util.utcnow()
        if endpoint.due_at(on_request=True) > started:
            if endpoint.succeeded:
                return
            raise SkyLumaNotAskedError("The last request failed too recently")
        endpoint.begin(started)
        client = _async_client(hass, url)
        try:
            result = await client.async_get_environment(latitude, longitude)
        except SkyLumaError as err:
            endpoint.record(err, dt_util.utcnow())
            raise
        now = dt_util.utcnow()
        endpoint.record(result, now)
        outdoor.data = replace(
            outdoor.data or OutdoorData(),
            environment=result,
            environment_received_at=now,
        )


class SkyLumaCoordinator(DataUpdateCoordinator[OutdoorData]):
    """Asks the source for the weather and air quality of one location.

    The two endpoints are asked independently, each at its own interval
    (`const.py`). An answer keeps the time it arrived, so data that
    was not asked for again never looks newer than it is.
    """

    config_entry: SkyLumaConfigEntry

    def __init__(self, hass: HomeAssistant, config_entry: SkyLumaConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=WEATHER_INTERVAL + _SCHEDULE_MARGIN,
        )
        url = server_url(config_entry.data)
        # Whether Open-Meteo is asked itself, without a SkyLuma server.
        self.direct = url is None
        self._latitude: float = config_entry.data[CONF_LATITUDE]
        self._longitude: float = config_entry.data[CONF_LONGITUDE]
        self.client = _async_client(hass, url)
        self._outdoor = _async_outdoor(
            hass, (url or _OPEN_METEO, self._latitude, self._longitude)
        )
        self._outdoor.users += 1
        self._request_lock = asyncio.Lock()
        self._on_request = False

    async def async_refresh_on_request(self) -> None:
        """Fetch now because the user asked, as far as the source may be asked.

        Requests that arrive together, as when the update_entity action names
        several entities, wait for one fetch and share its result.
        """
        async with self._request_lock:
            if not self._due(dt_util.utcnow(), on_request=True):
                return
            self._on_request = True
            try:
                await self.async_refresh()
            finally:
                self._on_request = False

    @property
    def endpoints(self) -> dict[Endpoint, EndpointStatus]:
        """Return how the requests to each endpoint are going.

        Read from what is already known; nothing is asked.
        """
        outdoor = self._outdoor
        data = outdoor.data or OutdoorData()
        return {
            Endpoint.WEATHER: outdoor.weather.status(data.weather_received_at),
            Endpoint.AIR_QUALITY: outdoor.environment.status(
                data.environment_received_at
            ),
        }

    @property
    def time_zone(self) -> tzinfo | None:
        """Return the location's time zone as the weather answer names it.

        None when the answer names none, or one that is not known here.
        """
        return self._outdoor.zone

    @property
    def environment_time_zone(self) -> tzinfo | None:
        """Return the location's time zone as the environment answer names it.

        None when the answer names none, or one that is not known here.
        """
        return self._outdoor.environment_zone

    @override
    async def async_shutdown(self) -> None:
        """Stop, and let go of what is kept about the location."""
        if not self._shutdown_requested:
            self._outdoor.users -= 1
        await super().async_shutdown()

    def _due(self, now: datetime, *, on_request: bool) -> list[_Endpoint]:
        outdoor = self._outdoor
        return [
            endpoint
            for endpoint in (outdoor.environment, outdoor.weather)
            if endpoint.due_at(on_request=on_request) <= now
        ]

    @override
    async def _async_update_data(self) -> OutdoorData:
        """Ask the endpoints that are due, keeping what the others said before."""
        async with self._outdoor.lock:
            try:
                return await self._async_fetch_due()
            finally:
                self._plan_next_update()

    async def _async_fetch_due(self) -> OutdoorData:
        outdoor = self._outdoor
        started = dt_util.utcnow()
        due = self._due(started, on_request=self._on_request)
        for endpoint in due:
            endpoint.begin(started)
        fetch: dict[str, Callable[[], Awaitable[EnvironmentData | WeatherData]]] = {
            outdoor.environment.name: lambda: self.client.async_get_environment(
                self._latitude, self._longitude
            ),
            outdoor.weather.name: lambda: self.client.async_get_weather(
                self._latitude, self._longitude
            ),
        }
        results = await asyncio.gather(
            *(fetch[endpoint.name]() for endpoint in due), return_exceptions=True
        )
        now = dt_util.utcnow()
        data = outdoor.data
        for endpoint, result in zip(due, results, strict=True):
            if isinstance(result, BaseException) and not isinstance(
                result, SkyLumaError
            ):
                raise result
            endpoint.record(result, now)
            if isinstance(result, EnvironmentData):
                data = replace(
                    data or OutdoorData(),
                    environment=result,
                    environment_received_at=now,
                )
            elif isinstance(result, WeatherData):
                data = replace(
                    data or OutdoorData(), weather=result, weather_received_at=now
                )
        outdoor.data = data
        name = None if data is None or data.weather is None else data.weather.timezone
        if name != outdoor.zone_name:
            outdoor.zone = (
                None if name is None else await dt_util.async_get_time_zone(name)
            )
            outdoor.zone_name = name
        name = (
            None
            if data is None or data.environment is None
            else data.environment.timezone
        )
        if name != outdoor.environment_zone_name:
            outdoor.environment_zone = (
                None if name is None else await dt_util.async_get_time_zone(name)
            )
            outdoor.environment_zone_name = name
        if data is None:
            # Nothing was ever received. Home Assistant repeats the setup; it
            # is told when a request will be possible again, and a repetition
            # before that makes none.
            wait = min(
                endpoint.due_at(on_request=False)
                for endpoint in (outdoor.environment, outdoor.weather)
            )
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                retry_after=max((wait - now).total_seconds(), 0.0)
                + _SCHEDULE_MARGIN.total_seconds(),
            )
        return data

    def _plan_next_update(self) -> None:
        """Wake up again when the next endpoint is due for a regular request."""
        outdoor = self._outdoor
        due = min(
            endpoint.due_at(on_request=False)
            for endpoint in (outdoor.environment, outdoor.weather)
        )
        wait = max(due - dt_util.utcnow(), timedelta())
        self.update_interval = wait + _SCHEDULE_MARGIN

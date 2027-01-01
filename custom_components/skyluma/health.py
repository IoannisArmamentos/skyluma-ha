"""How well the source is being reached, and whether its data can be used.

Three things are kept apart, because each can be true without the others:
whether the last request to an endpoint was answered, whether an earlier
answer is being used in its place, and whether the values are still current.
Nothing here asks the source anything or depends on Home Assistant.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from .context import Measurement, OutdoorConditions, Status


class EndpointError(StrEnum):
    """Why a request to the source failed."""

    # No answer, or one that says the service cannot answer at the moment.
    CANNOT_CONNECT = "cannot_connect"
    # An answer that is not what the source is expected to send.
    INVALID_RESPONSE = "invalid_response"


@dataclass(frozen=True, slots=True, kw_only=True)
class EndpointStatus:
    """How the requests to one endpoint of the source are going.

    It changes only when a request is made. An endpoint that waits for its
    next regular request keeps the result of the last one.
    """

    # Whether the last request was answered properly. None before the first.
    connected: bool | None = None
    # When an answer last arrived.
    last_success: datetime | None = None
    # After a failed request: from when the endpoint is asked again.
    retry_at: datetime | None = None
    # After a failed request: what went wrong.
    error: EndpointError | None = None

    @property
    def cached(self) -> bool:
        """Return whether an earlier answer stands in for a failed request."""
        return self.connected is False and self.last_success is not None


class DataStatus(StrEnum):
    """Whether the values of one endpoint can be used now."""

    # Every value is current.
    FRESH = "fresh"
    # Some values are current, others are not.
    PARTIAL = "partial"
    # No value is current, and at least one is only too old.
    STALE = "stale"
    # There is no value at all.
    MISSING = "missing"


class ServiceStatus(StrEnum):
    """SkyLuma as a whole, for one location."""

    OPERATIONAL = "operational"
    # Something is wrong, but outdoor PM2.5 or temperature can still be used.
    DEGRADED = "degraded"
    # Neither outdoor PM2.5 nor outdoor temperature can be used. Not called
    # "unavailable", which Home Assistant uses for an entity without state.
    NO_DATA = "no_data"


class Endpoint(StrEnum):
    """The two SkyLuma endpoints the integration asks."""

    WEATHER = "weather"
    AIR_QUALITY = "air_quality"


def measurements(
    endpoint: Endpoint, outdoor: OutdoorConditions
) -> dict[str, Measurement]:
    """Return the values an endpoint provides, by the key of their sensor."""
    if endpoint is Endpoint.AIR_QUALITY:
        return {"outdoor_pm25": outdoor.pm25, "outdoor_pm10": outdoor.pm10}
    return {
        "outdoor_temperature": outdoor.temperature,
        "outdoor_humidity": outdoor.humidity,
        "outdoor_pressure": outdoor.pressure,
        "wind_speed": outdoor.wind_speed,
        "wind_gusts": outdoor.wind_gusts,
    }


def data_status(values: Mapping[str, Measurement]) -> DataStatus:
    """Summarise whether a set of values can be used."""
    statuses = [value.status for value in values.values()]
    if all(status is Status.FRESH for status in statuses):
        return DataStatus.FRESH
    if Status.FRESH in statuses:
        return DataStatus.PARTIAL
    if Status.STALE in statuses:
        return DataStatus.STALE
    return DataStatus.MISSING


def unusable(values: Mapping[str, Measurement]) -> list[str]:
    """Return the keys of the values that cannot be used now."""
    return [key for key, value in values.items() if not value.is_fresh]


def problems(
    endpoints: Mapping[Endpoint, EndpointStatus], outdoor: OutdoorConditions
) -> list[str]:
    """Name what is wrong at the moment, in a fixed order.

    Of the data, only the two values the ventilation rules need are looked
    at: outdoor temperature from the weather and outdoor PM2.5 from the air
    quality. A value the provider never sends is no problem of the service.
    """
    needed = {Endpoint.WEATHER: outdoor.temperature, Endpoint.AIR_QUALITY: outdoor.pm25}
    found: list[str] = []
    for endpoint in Endpoint:
        if endpoints[endpoint].connected is False:
            found.append(f"{endpoint}_request_failed")
        if not (value := needed[endpoint]).is_fresh:
            found.append(f"{endpoint}_data_{value.status}")
    return found


def service_status(
    endpoints: Mapping[Endpoint, EndpointStatus], outdoor: OutdoorConditions
) -> ServiceStatus:
    """Return how SkyLuma is doing as a whole."""
    if not problems(endpoints, outdoor):
        return ServiceStatus.OPERATIONAL
    if outdoor.temperature.is_fresh or outdoor.pm25.is_fresh:
        return ServiceStatus.DEGRADED
    return ServiceStatus.NO_DATA

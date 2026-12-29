"""Diagnostics support for SkyLuma."""

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant

from .activities import summarize
from .const import CONF_SOURCE, DEFAULT_URL, SOURCE_OPEN_METEO, SOURCE_SKYLUMA
from .coordinator import SkyLumaConfigEntry, server_url
from .health import data_status, measurements, problems, service_status

TO_REDACT = {CONF_LATITUDE, CONF_LONGITUDE, "title"}
# The address of a server of the user's own says where it is.
TO_REDACT_SELF_HOSTED = {*TO_REDACT, CONF_URL}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SkyLumaConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry.

    The snapshot shows each measurement with its status and times, and the
    readings each further sensor likewise. The entity
    IDs of the selected sensors are left out, and of the feedback only the
    current values and the latest change are included.
    """
    runtime = entry.runtime_data
    data = runtime.coordinator.data
    adaptation = runtime.context.adaptation
    endpoints = runtime.coordinator.endpoints
    outdoor = runtime.context.snapshot.outdoor
    url = server_url(entry.data)
    return {
        "entry": async_redact_data(
            {
                "title": entry.title,
                **entry.data,
                # Also for an entry from before there was a choice.
                CONF_SOURCE: SOURCE_OPEN_METEO if url is None else SOURCE_SKYLUMA,
            },
            TO_REDACT if url in (None, DEFAULT_URL) else TO_REDACT_SELF_HOSTED,
        ),
        "selected_sensors": sorted(runtime.context.sensors),
        "skyluma": {
            "environment_received_at": data.environment_received_at,
            "environment_fetched_at": (
                None if data.environment is None else data.environment.fetched_at
            ),
            "air_quality_status": (
                None
                if data.environment is None
                else data.environment.air_quality_status
            ),
            "weather_received_at": data.weather_received_at,
            "weather_provider": None if data.weather is None else data.weather.provider,
            # What the answers say they cover. Neither names a place.
            "uv_status": (
                None if data.environment is None else data.environment.uv_status
            ),
            "pollen_status": (
                None if data.environment is None else data.environment.pollen_status
            ),
            "supports_solar_radiation": (
                None if data.weather is None else data.weather.supports_solar_radiation
            ),
        },
        # How each endpoint is being reached. Times and kinds of error only:
        # no address, no location and nothing the server sent.
        "connection": {
            "status": service_status(endpoints, outdoor),
            "problems": problems(endpoints, outdoor),
            **{
                endpoint: {
                    "connected": status.connected,
                    "last_success": status.last_success,
                    "using_cached_data": status.cached,
                    "retry_at": status.retry_at,
                    "last_error": status.error,
                    "data_status": data_status(measurements(endpoint, outdoor)),
                }
                for endpoint, status in endpoints.items()
            },
        },
        # The further sensors: what each has to say now, and why it has
        # nothing. Values, times and SkyLuma's codes only.
        "readings": {
            key: {
                "status": reading.status,
                "value": reading.value,
                "kind": reading.kind,
                "valid_from": reading.valid_from,
                **dict(reading.details),
            }
            for key, reading in runtime.context.readings.values.items()
        },
        "readings_next_change_at": runtime.context.readings.next_change_at,
        # What the forecast says about laundry: levels, codes and times only.
        "laundry": {
            **summarize(runtime.context.laundry),
            "next_change_at": runtime.context.laundry.next_change_at,
        },
        # The same about riding a motorcycle.
        "motorcycle": {
            **summarize(runtime.context.motorcycle),
            "uses_air_quality": runtime.context.motorcycle.uses_air_quality,
            "next_change_at": runtime.context.motorcycle.next_change_at,
        },
        # The same about the outdoor air for ventilating.
        "ventilation_conditions": {
            **summarize(runtime.context.ventilation),
            "uses_air_quality": runtime.context.ventilation.uses_air_quality,
            "next_change_at": runtime.context.ventilation.next_change_at,
        },
        "snapshot": asdict(runtime.context.snapshot),
        "decision": asdict(runtime.context.decision),
        "adaptation": {
            "configured_minimum": adaptation.baseline,
            "learned_adjustment": adaptation.adjustment,
            "effective_minimum": adaptation.effective_minimum,
            "ratings": adaptation.ratings,
            "changes_logged": len(adaptation.events),
            "last_change": (
                adaptation.events[-1].as_dict() if adaptation.events else None
            ),
            "feedback": asdict(runtime.context.feedback),
        },
    }

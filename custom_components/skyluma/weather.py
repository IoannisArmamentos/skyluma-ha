"""The weather at a location, with SkyLuma's hourly and daily forecasts."""

from collections.abc import Callable
from typing import Any, Literal, cast, override

from homeassistant.components.weather import (
    Forecast,
    WeatherEntity,
    WeatherEntityFeature,
)
from homeassistant.const import (
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .attribution import uv_source, weather_source
from .coordinator import SkyLumaConfigEntry
from .entity import SkyLumaEntity
from .forecast import CurrentWeather, DayForecast, HourForecast, WeatherView

# The entity only reads what is already known; nothing is fetched for it.
PARALLEL_UPDATES = 0

_METRES_PER_KILOMETRE = 1000


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SkyLumaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the SkyLuma weather entity of a config entry."""
    async_add_entities([SkyLumaWeather(entry)])


def _known(values: dict[str, Any]) -> Forecast:
    """Return a forecast with only the members that are known."""
    return cast(
        "Forecast", {key: value for key, value in values.items() if value is not None}
    )


def _whole(value: float | None) -> int | None:
    return None if value is None else round(value)


def _hour(hour: HourForecast) -> Forecast:
    return _known(
        {
            "datetime": hour.time.isoformat(),
            "condition": hour.condition,
            "native_temperature": hour.temperature,
            "native_apparent_temperature": hour.apparent_temperature,
            "native_dew_point": hour.dew_point,
            "humidity": hour.humidity,
            "native_pressure": hour.pressure,
            "native_precipitation": hour.precipitation,
            "precipitation_probability": _whole(hour.precipitation_probability),
            "native_wind_speed": hour.wind_speed,
            "native_wind_gust_speed": hour.wind_gusts,
            "wind_bearing": hour.wind_bearing,
            "uv_index": hour.uv_index,
        }
    )


def _day(day: DayForecast) -> Forecast:
    return _known(
        {
            "datetime": day.time.isoformat(),
            "condition": day.condition,
            "native_temperature": day.temperature_max,
            "native_templow": day.temperature_min,
            "native_precipitation": day.precipitation,
            "precipitation_probability": _whole(day.precipitation_probability),
            "native_wind_speed": day.wind_speed,
            "native_wind_gust_speed": day.wind_gusts,
            "uv_index": day.uv_index,
        }
    )


class SkyLumaWeather(SkyLumaEntity, WeatherEntity):
    """The weather SkyLuma reports for a location.

    Everything is model output for the location's grid cell, in metric
    units; Home Assistant converts to the units the user chose. The values
    of the present follow the same rules of freshness as the sensors.
    Forecasts are read from the answers already received and cut to the
    moment they are asked for: asking for one never sends a request.
    """

    # The entity is the device's main feature and carries its name.
    _attr_name = None
    _attr_translation_key = "weather"
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_native_pressure_unit = UnitOfPressure.HPA
    _attr_native_wind_speed_unit = UnitOfSpeed.METERS_PER_SECOND
    _attr_native_visibility_unit = UnitOfLength.KILOMETERS
    _attr_native_precipitation_unit = UnitOfPrecipitationDepth.MILLIMETERS
    _attr_supported_features = (
        WeatherEntityFeature.FORECAST_HOURLY | WeatherEntityFeature.FORECAST_DAILY
    )

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the weather entity."""
        super().__init__(entry, "weather")
        self._entry = entry
        # The forecasts as they were last sent to who follows them.
        self._sent: dict[Literal["hourly", "daily"], object] = {}

    @override
    def _async_follow(self) -> CALLBACK_TYPE:
        self._sent = self._forecasts()
        return self._snapshots.async_add_weather_listener(self._async_changed)

    def _forecasts(self) -> dict[Literal["hourly", "daily"], object]:
        """Return what decides whether a forecast has to be sent again."""
        view, units = self._view, self.hass.config.units
        return {
            "hourly": (view.available, view.hourly, units),
            "daily": (view.available, view.daily, units),
        }

    @callback
    def _async_changed(self) -> None:
        """Show the new weather and send the forecasts that are no longer the same.

        Most changes touch one of the two only: an hour that has passed
        leaves the days as they were.
        """
        self.async_write_ha_state()
        now = self._forecasts()
        changed = [kind for kind in now if self._sent[kind] != now[kind]]
        self._sent = now
        if changed:
            self._entry.async_create_task(
                self.hass, self.async_update_listeners(changed)
            )

    @property
    def _view(self) -> WeatherView:
        return self._snapshots.weather

    def _now[T](self, value_fn: Callable[[CurrentWeather], T | None]) -> T | None:
        current = self._view.current
        return None if current is None else value_fn(current)

    @property
    @override
    def available(self) -> bool:
        """Return False while there is no weather answer that may be used."""
        return self._view.available

    @property
    @override
    def attribution(self) -> str | None:
        """Return whose data is shown."""
        view = self._view
        if view.provider is None:
            return None
        direct = self._coordinator.direct
        source = weather_source(view.provider, direct=direct)
        if view.has_uv:
            return f"{source}. {uv_source(direct=direct)}."
        return f"{source}."

    @property
    @override
    def condition(self) -> str | None:
        """Return the condition, None when the provider's code is not known."""
        return self._now(lambda current: current.condition)

    @property
    @override
    def native_temperature(self) -> float | None:
        """Return the temperature in °C."""
        return self._now(lambda current: current.temperature)

    @property
    @override
    def native_apparent_temperature(self) -> float | None:
        """Return the apparent temperature in °C."""
        return self._now(lambda current: current.apparent_temperature)

    @property
    @override
    def native_dew_point(self) -> float | None:
        """Return the dew point in °C, forecast for the start of the present hour."""
        return self._now(lambda current: current.dew_point)

    @property
    @override
    def humidity(self) -> float | None:
        """Return the relative humidity in %."""
        return self._now(lambda current: current.humidity)

    @property
    @override
    def native_pressure(self) -> float | None:
        """Return the pressure at mean sea level in hPa."""
        return self._now(lambda current: current.pressure)

    @property
    @override
    def native_wind_speed(self) -> float | None:
        """Return the wind speed in m/s."""
        return self._now(lambda current: current.wind_speed)

    @property
    @override
    def native_wind_gust_speed(self) -> float | None:
        """Return the wind gust speed in m/s."""
        return self._now(lambda current: current.wind_gusts)

    @property
    @override
    def wind_bearing(self) -> float | None:
        """Return the direction the wind comes from, in degrees."""
        return self._now(lambda current: current.wind_bearing)

    @property
    @override
    def native_visibility(self) -> float | None:
        """Return the visibility in km, forecast for the start of the present hour."""
        metres = self._now(lambda current: current.visibility)
        return None if metres is None else metres / _METRES_PER_KILOMETRE

    @property
    @override
    def uv_index(self) -> float | None:
        """Return the UV index of the present hour."""
        return self._now(lambda current: current.uv_index)

    def _forecast_view(self) -> WeatherView | None:
        """Return the forecasts as they stand at this moment."""
        view = self._snapshots.weather_at(dt_util.utcnow())
        return view if view.available else None

    @override
    async def async_forecast_hourly(self) -> list[Forecast] | None:
        """Return the hours that have not passed, the present one first."""
        if (view := self._forecast_view()) is None:
            return None
        return [_hour(hour) for hour in view.hourly]

    @override
    async def async_forecast_daily(self) -> list[Forecast] | None:
        """Return the days that have not passed at the location, today first."""
        if (view := self._forecast_view()) is None:
            return None
        return [_day(day) for day in view.daily]

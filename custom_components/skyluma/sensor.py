"""Sensors with the outdoor conditions SkyLuma reports for a location."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    DEGREE,
    PERCENTAGE,
    UV_INDEX,
    EntityCategory,
    UnitOfDensity,
    UnitOfIrradiance,
    UnitOfLength,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .activities import ActivityPlan, Level, summarize
from .adaptation import RATINGS_NEEDED, FeedbackStatus
from .attribution import (
    air_quality_source,
    environment_source,
    pollen_level_source,
    weather_source,
)
from .context import Measurement, OutdoorConditions, Source
from .coordinator import SkyLumaConfigEntry
from .decision import ReasonCode, Verdict
from .entity import SkyLumaEntity
from .health import Endpoint, ServiceStatus, problems, service_status
from .manager import LAUNDRY_KEY, MOTORCYCLE_KEY, VENTILATION_KEY, SkyLumaContext
from .models import POLLEN_LEVELS, POLLEN_TYPES
from .readings import LEVELLED_POLLEN, WEATHER_KEYS, Reading, code
from .units import difference_from_celsius, from_celsius

# Entities only read the context snapshot; nothing is fetched per entity.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class SkyLumaSensorEntityDescription(SensorEntityDescription):
    """Describes a SkyLuma sensor."""

    measurement_fn: Callable[[OutdoorConditions], Measurement]


SENSORS: tuple[SkyLumaSensorEntityDescription, ...] = (
    SkyLumaSensorEntityDescription(
        key="outdoor_pm25",
        translation_key="outdoor_pm25",
        device_class=SensorDeviceClass.PM25,
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        measurement_fn=lambda outdoor: outdoor.pm25,
    ),
    SkyLumaSensorEntityDescription(
        key="outdoor_pm10",
        translation_key="outdoor_pm10",
        device_class=SensorDeviceClass.PM10,
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        measurement_fn=lambda outdoor: outdoor.pm10,
    ),
    SkyLumaSensorEntityDescription(
        key="outdoor_temperature",
        translation_key="outdoor_temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        measurement_fn=lambda outdoor: outdoor.temperature,
    ),
    SkyLumaSensorEntityDescription(
        key="outdoor_humidity",
        translation_key="outdoor_humidity",
        device_class=SensorDeviceClass.HUMIDITY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        measurement_fn=lambda outdoor: outdoor.humidity,
    ),
    SkyLumaSensorEntityDescription(
        key="outdoor_pressure",
        translation_key="outdoor_pressure",
        device_class=SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        native_unit_of_measurement=UnitOfPressure.HPA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        measurement_fn=lambda outdoor: outdoor.pressure,
    ),
    SkyLumaSensorEntityDescription(
        key="wind_speed",
        translation_key="wind_speed",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        measurement_fn=lambda outdoor: outdoor.wind_speed,
    ),
    SkyLumaSensorEntityDescription(
        key="wind_gusts",
        translation_key="wind_gusts",
        device_class=SensorDeviceClass.WIND_SPEED,
        native_unit_of_measurement=UnitOfSpeed.METERS_PER_SECOND,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        measurement_fn=lambda outdoor: outdoor.wind_gusts,
    ),
)


# The further values of the two answers. Each is read from the readings
# built beside the snapshot; none of them is among what the ventilation
# rules or the service status look at. Four are useful to most; the others
# are for those who ask for them, and start disabled.
POLLEN_UNIT = "grains/m³"


def _described(
    key: str, *, enabled: bool = False, **described: Any
) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        entity_registry_enabled_default=enabled,
        **described,
    )


def _concentration(
    key: str, device_class: SensorDeviceClass | None
) -> SensorEntityDescription:
    return _described(
        key,
        device_class=device_class,
        native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    )


READINGS: tuple[SensorEntityDescription, ...] = (
    _described(
        "apparent_temperature",
        enabled=True,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _described(
        "precipitation_probability",
        enabled=True,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _described(
        "european_aqi",
        enabled=True,
        device_class=SensorDeviceClass.AQI,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _described(
        "uv_index",
        enabled=True,
        native_unit_of_measurement=UV_INDEX,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _described(
        "us_aqi",
        device_class=SensorDeviceClass.AQI,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _concentration("nitrogen_dioxide", SensorDeviceClass.NITROGEN_DIOXIDE),
    _concentration("ozone", SensorDeviceClass.OZONE),
    _concentration("sulphur_dioxide", SensorDeviceClass.SULPHUR_DIOXIDE),
    _concentration("carbon_monoxide", SensorDeviceClass.CO),
    _concentration("dust", None),
    _described(
        "uv_index_clear_sky",
        native_unit_of_measurement=UV_INDEX,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _described(
        "dew_point",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    _described(
        "visibility",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.METERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    _described(
        "wind_direction",
        device_class=SensorDeviceClass.WIND_DIRECTION,
        native_unit_of_measurement=DEGREE,
        state_class=SensorStateClass.MEASUREMENT_ANGLE,
        suggested_display_precision=0,
    ),
    _described(
        "solar_radiation",
        device_class=SensorDeviceClass.IRRADIANCE,
        native_unit_of_measurement=UnitOfIrradiance.WATTS_PER_SQUARE_METER,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    # The total of the present hour, which begins anew every hour: neither
    # a measurement of the moment nor a sum that only grows, so it has no
    # state class and no long-term statistics.
    _described(
        "precipitation",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        suggested_display_precision=1,
    ),
    *(
        _described(
            f"pollen_{kind}",
            native_unit_of_measurement=POLLEN_UNIT,
            state_class=SensorStateClass.MEASUREMENT,
            suggested_display_precision=1,
        )
        for kind in POLLEN_TYPES
    ),
    _described(
        "pollen_level",
        device_class=SensorDeviceClass.ENUM,
        options=[code(level) for level in POLLEN_LEVELS],
    ),
)

RECOMMENDATION = SensorEntityDescription(
    key="ventilation_recommendation",
    translation_key="ventilation_recommendation",
    device_class=SensorDeviceClass.ENUM,
    options=[verdict.value for verdict in Verdict],
)


@dataclass(frozen=True, kw_only=True)
class ActivitySensorEntityDescription(SensorEntityDescription):
    """Describes the sensor of an activity."""

    device_class: SensorDeviceClass = SensorDeviceClass.ENUM
    # Without enough data the state is unknown, which is no option.
    options: list[str] = field(
        default_factory=lambda: [
            level.value for level in Level if level is not Level.UNKNOWN
        ]
    )
    activity_fn: Callable[[SkyLumaContext], ActivityPlan]
    summary_fn: Callable[[SkyLumaContext], str]
    explanation_fn: Callable[[SkyLumaContext], str]
    days_fn: Callable[[SkyLumaContext], dict[str, str | None]]
    # What only this activity has to tell.
    own_fn: Callable[[SkyLumaContext], Mapping[str, Any]] = lambda _: {}


ACTIVITIES: tuple[ActivitySensorEntityDescription, ...] = (
    ActivitySensorEntityDescription(
        key=LAUNDRY_KEY,
        translation_key=LAUNDRY_KEY,
        activity_fn=lambda context: context.laundry,
        summary_fn=lambda context: context.laundry_summary,
        explanation_fn=lambda context: context.laundry_explanation,
        days_fn=lambda context: context.laundry_days,
        own_fn=lambda context: context.laundry_outside,
    ),
    ActivitySensorEntityDescription(
        key=MOTORCYCLE_KEY,
        translation_key=MOTORCYCLE_KEY,
        activity_fn=lambda context: context.motorcycle,
        summary_fn=lambda context: context.motorcycle_summary,
        explanation_fn=lambda context: context.motorcycle_explanation,
        days_fn=lambda context: context.motorcycle_days,
    ),
    # The outdoor air alone. The recommendation, which knows the room, is another
    # sensor.
    ActivitySensorEntityDescription(
        key=VENTILATION_KEY,
        translation_key=VENTILATION_KEY,
        activity_fn=lambda context: context.ventilation,
        summary_fn=lambda context: context.ventilation_summary,
        explanation_fn=lambda context: context.ventilation_explanation,
        days_fn=lambda context: context.ventilation_days,
    ),
)
REASON = SensorEntityDescription(
    key="ventilation_reason",
    translation_key="ventilation_reason",
    device_class=SensorDeviceClass.ENUM,
    options=[code.value for code in ReasonCode],
)
LAST_UPDATES: dict[Endpoint, SensorEntityDescription] = {
    endpoint: SensorEntityDescription(
        key=f"{endpoint}_last_update",
        translation_key=f"{endpoint}_last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for endpoint in Endpoint
}
SERVICE_STATUS = SensorEntityDescription(
    key="service_status",
    translation_key="service_status",
    device_class=SensorDeviceClass.ENUM,
    options=[status.value for status in ServiceStatus],
    entity_category=EntityCategory.DIAGNOSTIC,
)

# SkyLuma delivers model output only. "estimate" is the provider's value for
# the present; "forecast" is the forecast hour that contains the present.
# Neither is a measurement at the location.
_DATA_KINDS: dict[Source, str] = {
    Source.AIR_QUALITY_FORECAST: "forecast",
    Source.WEATHER_CURRENT: "estimate",
    Source.WEATHER_FORECAST: "forecast",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SkyLumaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the SkyLuma sensors of a config entry."""
    async_add_entities(
        [
            *(SkyLumaSensor(entry, description) for description in SENSORS),
            VentilationRecommendationSensor(entry),
            VentilationReasonSensor(entry),
            *(ActivitySensor(entry, description) for description in ACTIVITIES),
            MinimumOutdoorTemperatureSensor(entry),
            TooColdRatingsSensor(entry),
            FeedbackStatusSensor(entry),
            ServiceStatusSensor(entry),
            *(LastUpdateSensor(entry, endpoint) for endpoint in Endpoint),
            *(SkyLumaReadingSensor(entry, description) for description in READINGS),
        ]
    )


class SkyLumaSensor(SkyLumaEntity, SensorEntity):
    """One outdoor value from SkyLuma."""

    entity_description: SkyLumaSensorEntityDescription

    def __init__(
        self, entry: SkyLumaConfigEntry, description: SkyLumaSensorEntityDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def _measurement(self) -> Measurement:
        return self.entity_description.measurement_fn(self._snapshots.snapshot.outdoor)

    @property
    @override
    def available(self) -> bool:
        """Return False while the value is missing, invalid or stale."""
        return self._measurement.is_fresh

    @property
    @override
    def native_value(self) -> float | None:
        """Return the current value."""
        return self._measurement.value

    @property
    @override
    def attribution(self) -> str | None:
        """Return whose data is shown."""
        if self.entity_description.key in ("outdoor_pm25", "outdoor_pm10"):
            return environment_source(**self._credit)
        provider = self._snapshots.weather.provider
        return (
            None if provider is None else f"{weather_source(provider, **self._credit)}."
        )

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Say that the value is model output, and for which time it stands."""
        measurement = self._measurement
        return {
            "data_kind": _DATA_KINDS[measurement.source],
            "valid_from": measurement.measured_at,
        }


class SkyLumaReadingSensor(SkyLumaEntity, SensorEntity):
    """One of the further values SkyLuma reports for a location.

    Unknown while an answer is in use that has no such value, and
    unavailable only when there is no answer to take it from. A value that
    is not there is never shown as zero.
    """

    def __init__(
        self, entry: SkyLumaConfigEntry, description: SensorEntityDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @override
    def _async_follow(self) -> CALLBACK_TYPE:
        return self._snapshots.async_add_reading_listener(
            self.entity_description.key, self.async_write_ha_state
        )

    @property
    def _reading(self) -> Reading:
        return self._snapshots.readings.values[self.entity_description.key]

    @property
    @override
    def available(self) -> bool:
        """Return False while there is no answer the value could come from."""
        return self._reading.usable

    @property
    @override
    def native_value(self) -> float | str | None:
        """Return the value, if the answer in use has one."""
        return self._reading.value

    @property
    @override
    def attribution(self) -> str | None:
        """Return whose data is shown."""
        key = self.entity_description.key
        if key in WEATHER_KEYS:
            provider = self._snapshots.weather.provider
            return (
                None
                if provider is None
                else f"{weather_source(provider, **self._credit)}."
            )
        if key == "pollen_level" or key.removeprefix("pollen_") in LEVELLED_POLLEN:
            return pollen_level_source(**self._credit)
        return environment_source(**self._credit)

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Say what kind of value it is, for which time, and why there is none."""
        reading = self._reading
        return {
            "data_kind": reading.kind,
            "valid_from": reading.valid_from,
            "value_status": reading.status.value,
            **dict(reading.details),
        }


def _degrees(celsius: float | None, unit: str) -> float | None:
    """Return a temperature in the unit of the instance, or None without one."""
    return None if celsius is None else from_celsius(celsius, unit)


def _value(measurement: Measurement) -> float | None:
    """Return a value only while it may be relied on."""
    return measurement.value if measurement.is_fresh else None


class VentilationRecommendationSensor(SkyLumaEntity, SensorEntity):
    """Whether to ventilate now, with the explanation as attributes."""

    # The texts repeat what the other attributes hold as values, and they
    # change with every reading. They are shown, not stored in the history.
    _unrecorded_attributes = frozenset({"summary", "explanation"})

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, RECOMMENDATION.key)
        self.entity_description = RECOMMENDATION

    @property
    @override
    def native_value(self) -> str:
        """Return the verdict."""
        return self._snapshots.decision.verdict.value

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the explanation, the inputs and the limits of the decision.

        Temperatures are in the unit of this Home Assistant instance.
        """
        decision = self._snapshots.decision
        thresholds = decision.thresholds
        unit = self.hass.config.units.temperature_unit
        return {
            "summary": self._snapshots.summary,
            "explanation": self._snapshots.explanation,
            "reasons": [code.value for code in decision.reasons],
            "indoor_pm25": _value(decision.indoor_pm25),
            "indoor_pm25_status": decision.indoor_pm25.status.value,
            "indoor_sensor_problem": decision.indoor_sensor_problem,
            "outdoor_pm25": _value(decision.outdoor_pm25),
            "outdoor_pm25_status": decision.outdoor_pm25.status.value,
            "outdoor_pm25_kind": _DATA_KINDS[decision.outdoor_pm25.source],
            "outdoor_temperature": _degrees(_value(decision.outdoor_temperature), unit),
            "outdoor_temperature_status": decision.outdoor_temperature.status.value,
            "outdoor_temperature_kind": _DATA_KINDS[
                decision.outdoor_temperature.source
            ],
            "indoor_absolute_humidity": decision.indoor_absolute_humidity,
            "outdoor_absolute_humidity": decision.outdoor_absolute_humidity,
            "indoor_humidity": _value(decision.indoor_humidity),
            "indoor_humidity_status": decision.indoor_humidity.status.value,
            "indoor_pm25_threshold": thresholds.indoor_pm25,
            "outdoor_pm25_clean_threshold": thresholds.outdoor_pm25_clean,
            "outdoor_pm25_polluted_threshold": thresholds.outdoor_pm25_polluted,
            "min_outdoor_temperature": _degrees(
                thresholds.effective_outdoor_temperature_min, unit
            ),
            "indoor_humidity_threshold": thresholds.indoor_humidity,
            "temperature_unit": unit,
            "weather_provider": self._snapshots.weather.provider,
            "text_language": self._snapshots.text_language(),
        }


class ActivitySensor(SkyLumaEntity, SensorEntity):
    """How well the forecast suits starting an activity now, and the best times.

    The state rates starting now: every hour the activity takes, not the
    present hour alone, which `current_conditions` holds. Unknown when the
    forecast does not have the data to judge by.
    """

    entity_description: ActivitySensorEntityDescription
    _unrecorded_attributes = frozenset(
        {
            "summary",
            "explanation",
            "today_date",
            "today_summary",
            "tomorrow_summary",
            "bring_in_summary",
        }
    )

    def __init__(
        self, entry: SkyLumaConfigEntry, description: ActivitySensorEntityDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @override
    def _async_follow(self) -> CALLBACK_TYPE:
        return self._snapshots.async_add_reading_listener(
            self.entity_description.key, self.async_write_ha_state
        )

    @property
    def _activity(self) -> ActivityPlan:
        return self.entity_description.activity_fn(self._snapshots)

    @property
    @override
    def native_value(self) -> str | None:
        """Return how starting now is rated."""
        level: str = summarize(self._activity)["level"]
        return None if level == Level.UNKNOWN else level

    @property
    @override
    def attribution(self) -> str | None:
        """Return whose forecasts are judged."""
        provider = self._snapshots.weather.provider
        if provider is None:
            return None
        source = f"{weather_source(provider, **self._credit)}."
        if self._activity.uses_air_quality:
            source += f" {air_quality_source(**self._credit)}."
        return source

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the explanation, the reasons and the suggested times."""
        summary = summarize(self._activity)
        del summary["level"]
        return {
            "summary": self.entity_description.summary_fn(self._snapshots),
            "explanation": self.entity_description.explanation_fn(self._snapshots),
            **self.entity_description.days_fn(self._snapshots),
            **self.entity_description.own_fn(self._snapshots),
            **summary,
            "text_language": self._snapshots.text_language(self.entity_description.key),
        }


class VentilationReasonSensor(SkyLumaEntity, SensorEntity):
    """The deciding factor behind the ventilation recommendation."""

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, REASON.key)
        self.entity_description = REASON

    @property
    @override
    def native_value(self) -> str:
        """Return the deciding reason code."""
        return self._snapshots.decision.reason.value


class MinimumOutdoorTemperatureSensor(SkyLumaEntity, SensorEntity):
    """The minimum outdoor temperature in use: configured plus learned."""

    _attr_translation_key = "min_outdoor_temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_suggested_display_precision = 1

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, "min_outdoor_temperature")

    @property
    @override
    def native_value(self) -> float:
        """Return the minimum the ventilation rules use."""
        return self._snapshots.thresholds.effective_outdoor_temperature_min

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return where the value comes from and when it last changed.

        Temperatures are in the unit of this Home Assistant instance.
        """
        thresholds = self._snapshots.thresholds
        events = self._snapshots.adaptation.events
        last = events[-1] if events else None
        unit = self.hass.config.units.temperature_unit
        return {
            "configured_minimum": _degrees(thresholds.outdoor_temperature_min, unit),
            "learned_adjustment": difference_from_celsius(
                thresholds.outdoor_temperature_adjustment, unit
            ),
            "last_change": None if last is None else last.at,
            "last_change_reason": None if last is None else last.reason.value,
            "last_change_from": None if last is None else _degrees(last.previous, unit),
            "last_change_to": None if last is None else _degrees(last.new, unit),
            "temperature_unit": unit,
        }


class TooColdRatingsSensor(SkyLumaEntity, SensorEntity):
    """How many "too cold" ratings count towards the next change."""

    _attr_translation_key = "too_cold_ratings"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, "too_cold_ratings")

    @property
    @override
    def native_value(self) -> int:
        """Return the ratings since the minimum last changed."""
        return self._snapshots.adaptation.ratings

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return how many ratings change the minimum."""
        return {"ratings_needed": RATINGS_NEEDED}


class FeedbackStatusSensor(SkyLumaEntity, SensorEntity):
    """Whether a "too cold" rating can be given now, and on which recommendation."""

    _attr_translation_key = "feedback_status"
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, "feedback_status")
        self._attr_options = [status.value for status in FeedbackStatus]

    @property
    @override
    def native_value(self) -> str:
        """Return what can be rated now."""
        return self._snapshots.feedback.status.value

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the times of the recommendation the rating would be about."""
        feedback = self._snapshots.feedback
        return {
            "ratings": self._snapshots.adaptation.ratings,
            "ratings_needed": RATINGS_NEEDED,
            "recommended_at": feedback.recommended_at,
            "recommendation_ended_at": feedback.ended_at,
            "can_be_rated_until": (
                feedback.rate_until
                if feedback.status is FeedbackStatus.PREVIOUS
                else None
            ),
        }


class ServiceStatusSensor(SkyLumaEntity, SensorEntity):
    """SkyLuma as a whole: working, partly working or not usable."""

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(entry, SERVICE_STATUS.key)
        self.entity_description = SERVICE_STATUS

    @property
    @override
    def native_value(self) -> str:
        """Return the status."""
        return service_status(
            self._coordinator.endpoints, self._snapshots.snapshot.outdoor
        ).value

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Name what is wrong, if anything."""
        return {
            "problems": problems(
                self._coordinator.endpoints, self._snapshots.snapshot.outdoor
            )
        }


class LastUpdateSensor(SkyLumaEntity, SensorEntity):
    """When one SkyLuma endpoint last answered.

    A time, not an age: it changes when an answer arrives and not in between.
    """

    def __init__(self, entry: SkyLumaConfigEntry, endpoint: Endpoint) -> None:
        """Initialize the sensor."""
        self.entity_description = LAST_UPDATES[endpoint]
        super().__init__(entry, self.entity_description.key)
        self._endpoint = endpoint

    @property
    @override
    def native_value(self) -> datetime | None:
        """Return when the last answer arrived."""
        return self._coordinator.endpoints[self._endpoint].last_success

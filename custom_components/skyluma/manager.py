"""Keeps the snapshot, the decision and the adaptation of a config entry current."""

import asyncio
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from functools import partial
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_CORE_CONFIG_UPDATE,
    UnitOfLength,
    UnitOfSpeed,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    CoreState,
    Event,
    EventStateChangedData,
    EventStateReportedData,
    HomeAssistant,
    callback,
)
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import (
    async_call_later,
    async_track_entity_registry_updated_event,
    async_track_point_in_utc_time,
    async_track_state_change_event,
    async_track_state_report_event,
)
from homeassistant.helpers.start import async_at_started
from homeassistant.util import dt as dt_util

from .activities import (
    MOTORCYCLE_PHRASES,
    PHRASES as LAUNDRY_PHRASES,
    VENTILATION_PHRASES,
    ActivityPlan,
    LaundryPlan,
    MotorcyclePlan,
    Precipitation,
    Units,
    VentilationPlan,
    bring_laundry_in,
    explain_laundry,
    explain_motorcycle,
    explain_ventilation,
    first_to_spoil,
    laundry_on,
    motorcycle_on,
    plan_laundry,
    plan_motorcycle,
    plan_ventilation,
    remember_precipitation,
    summarize_laundry,
    summarize_motorcycle,
    summarize_ventilation,
    ventilation_on,
)
from .adaptation import (
    AdaptationState,
    FeedbackView,
    airing,
    feedback_view,
    rebase,
    recover,
    reset,
    submit_too_cold,
    track,
)
from .const import (
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25_THRESHOLD,
    CONF_INDOOR_SENSOR_IDS,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
    CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
    DOMAIN,
    MIN_OUTDOOR_TEMPERATURE_HIGHEST,
)
from .context import (
    DEFAULT_POLICY,
    ContextSnapshot,
    Measurement,
    Quantity,
    SensorProblem,
    SensorReading,
    build_snapshot,
    remember_temperature,
)
from .coordinator import SkyLumaConfigEntry, SkyLumaCoordinator
from .decision import (
    DIRECT_PHRASES,
    PHRASES,
    Decision,
    VentilationThresholds,
    evaluate_ventilation,
    explain,
    summarize_decision,
)
from .forecast import WeatherView, build_weather_view
from .indoor_sensors import (
    INDOOR_OPTIONS,
    SensorState,
    async_remember_sensors,
    async_sensor_states,
)
from .languages import spoken
from .readings import (
    TEMPERATURE_KEYS,
    WEATHER_KEYS,
    Readings,
    build_readings,
)
from .store import AdaptationStore

# A selected entity that never was in the entity registry and has no state is
# only reported after it stayed away this long, with Home Assistant running.
# Such entities disappear for a moment when their integration is reloaded.
ABSENT_SENSOR_GRACE = timedelta(minutes=2)

DEFAULT_THRESHOLDS = VentilationThresholds()

# The keys the activity sensors are told of their changes by.
LAUNDRY_KEY = "laundry_drying"
MOTORCYCLE_KEY = "motorcycle_riding"
VENTILATION_KEY = "ventilation_conditions"


def thresholds_from_options(options: Mapping[str, Any]) -> VentilationThresholds:
    """Return the limits of the ventilation rules, with defaults where unset.

    Raises ValueError when the limits contradict each other.
    """
    return VentilationThresholds(
        indoor_pm25=options.get(
            CONF_INDOOR_PM25_THRESHOLD, DEFAULT_THRESHOLDS.indoor_pm25
        ),
        outdoor_pm25_clean=options.get(
            CONF_OUTDOOR_PM25_CLEAN_THRESHOLD, DEFAULT_THRESHOLDS.outdoor_pm25_clean
        ),
        outdoor_pm25_polluted=options.get(
            CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
            DEFAULT_THRESHOLDS.outdoor_pm25_polluted,
        ),
        outdoor_temperature_min=options.get(
            CONF_MIN_OUTDOOR_TEMPERATURE, DEFAULT_THRESHOLDS.outdoor_temperature_min
        ),
        indoor_humidity=options.get(CONF_INDOOR_HUMIDITY_THRESHOLD),
    )


# The repair notices about selected sensors, by their translation key.
SENSOR_ISSUES = (
    "indoor_sensor_missing",
    "indoor_sensor_disabled",
    "indoor_sensor_replaced",
)

# The states of a selected sensor in which it is not read, with the reason
# the snapshot gives for it.
_PROBLEMS = {
    SensorState.REMOVED: SensorProblem.REMOVED,
    SensorState.DISABLED: SensorProblem.DISABLED,
    SensorState.REPLACED: SensorProblem.REPLACED,
}


def sensor_issue_id(problem: str, entry_id: str) -> str:
    """Return the ID of a config entry's repair notice about its sensors."""
    return f"{problem}_{entry_id}"


# A measurement is still fresh at the exact moment it expires, so look again
# just after that moment.
_EXPIRY_MARGIN = timedelta(seconds=1)

# The phrases of a text, by language code.
type _Catalogues = Mapping[str, Mapping[str, str]]
_ACTIVITY_PHRASES: Mapping[str, _Catalogues] = {
    LAUNDRY_KEY: LAUNDRY_PHRASES,
    MOTORCYCLE_KEY: MOTORCYCLE_PHRASES,
    VENTILATION_KEY: VENTILATION_PHRASES,
}


class SkyLumaContext:
    """Rebuilds the snapshot and the decision whenever their inputs change.

    That is: a selected sensor reports, SkyLuma is polled, or time passes the
    point at which a measurement goes stale or another forecast hour applies.
    Sensor readings are only read from Home Assistant's state machine; nothing
    here sends them anywhere.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        entry: SkyLumaConfigEntry,
        coordinator: SkyLumaCoordinator,
        store: AdaptationStore,
        adaptation: AdaptationState,
    ) -> None:
        """Initialize the context of a config entry."""
        self.hass = hass
        self._entry = entry
        self._coordinator = coordinator
        self.sensors: dict[Quantity, str] = {
            quantity: entry.options[option]
            for option, quantity in INDOOR_OPTIONS.items()
            if entry.options.get(option)
        }
        self._listeners: list[Callable[[], None]] = []
        self._weather_listeners: list[Callable[[], None]] = []
        self._reading_listeners: dict[str, list[Callable[[], None]]] = {}
        self._unsubscribe: list[CALLBACK_TYPE] = []
        self._cancel_timer: CALLBACK_TYPE | None = None
        self._cancel_sensor_check: CALLBACK_TYPE | None = None
        # Since when a selected entity without registry entry has no state.
        self._absent_since: dict[str, datetime] = {}
        self._stopped = False
        # What the entities showed last, to tell them only about changes.
        self._shown: object = None
        self._weather_shown: object = None
        self._readings_shown: Mapping[str, object] = {}
        self._configured = thresholds_from_options(entry.options)
        self._store = store
        self._saved = adaptation
        self._feedback_lock = asyncio.Lock()
        # A configured minimum that differs from the stored one was changed by
        # the user, which replaces what was learned on top of the old one.
        self.adaptation: AdaptationState = rebase(
            adaptation, self._configured.outdoor_temperature_min, now=dt_util.utcnow()
        )
        self.snapshot: ContextSnapshot
        self.decision: Decision
        self.weather: WeatherView
        self.readings: Readings
        self.laundry: LaundryPlan
        self.motorcycle: MotorcyclePlan
        self.ventilation: VentilationPlan
        # The precipitation forecast for the hours just past, which a new
        # answer no longer has. In memory only.
        self._precipitation: Precipitation = {}
        # The last valid temperature of the room, for the comparison with the
        # heat outside while the sensor is silent. In memory only.
        self._last_indoor_temperature: Measurement | None = None
        self._update()

    @property
    def thresholds(self) -> VentilationThresholds:
        """Return the configured limits with what was learned from feedback."""
        return replace(
            self._configured, outdoor_temperature_adjustment=self.adaptation.adjustment
        )

    @property
    def explanation(self) -> str:
        """Return the decision in words, in this instance's temperature unit."""
        return self._in_words(explain)

    @property
    def summary(self) -> str:
        """Return the deciding factor of the decision in a few words."""
        return self._in_words(summarize_decision)

    @property
    def language(self) -> str:
        """Return the language of this instance, without its region."""
        return spoken(self.hass.config.language)

    def text_language(self, key: str | None = None) -> str:
        """Return the language of the advice, or of the activity with this key.

        It is this instance's, or English where there is no catalogue in that.
        Blueprints go by it, as no template can ask for the language.
        """
        catalogues = self._decision_phrases if key is None else _ACTIVITY_PHRASES[key]
        return self._language_in(catalogues)

    def _language_in(self, catalogues: _Catalogues) -> str:
        return self.language if self.language in catalogues else "en"

    @property
    def _decision_phrases(self) -> _Catalogues:
        return DIRECT_PHRASES if self._coordinator.direct else PHRASES

    def _in_words(self, say: Callable[..., str]) -> str:
        catalogues = self._decision_phrases
        return say(
            self.decision,
            phrases=catalogues[self._language_in(catalogues)],
            temperature_unit=self.hass.config.units.temperature_unit,
        )

    @property
    def laundry_explanation(self) -> str:
        """Return what the forecast says about laundry, in this instance's units."""
        return self._activity_in_words(explain_laundry, self.laundry, LAUNDRY_PHRASES)

    @property
    def laundry_summary(self) -> str:
        """Return the main reason and when to hang laundry out, in a few words."""
        return self._activity_in_words(summarize_laundry, self.laundry, LAUNDRY_PHRASES)

    @property
    def motorcycle_explanation(self) -> str:
        """Return what the forecast says about riding, in this instance's units."""
        return self._activity_in_words(
            explain_motorcycle, self.motorcycle, MOTORCYCLE_PHRASES
        )

    @property
    def motorcycle_summary(self) -> str:
        """Return the main reason and the next useful time, in a few words."""
        return self._activity_in_words(
            summarize_motorcycle, self.motorcycle, MOTORCYCLE_PHRASES
        )

    @property
    def laundry_days(self) -> dict[str, str | None]:
        """Return when to hang laundry out today and tomorrow, for a message."""
        return self._days_in_words(laundry_on, self.laundry, LAUNDRY_PHRASES)

    @property
    def laundry_outside(self) -> dict[str, datetime | str | None]:
        """Return from when the forecast spoils laundry outside, and by what."""
        found = first_to_spoil(self.laundry.plan)
        return {
            "bring_in_before": None if found is None else found[0].time,
            "bring_in_summary": self._activity_in_words(
                bring_laundry_in, self.laundry, LAUNDRY_PHRASES
            ),
        }

    @property
    def motorcycle_days(self) -> dict[str, str | None]:
        """Return the good times for riding today and tomorrow, for a message."""
        return self._days_in_words(motorcycle_on, self.motorcycle, MOTORCYCLE_PHRASES)

    @property
    def ventilation_explanation(self) -> str:
        """Return what the forecasts say about the outdoor air, in sentences."""
        return self._activity_in_words(
            explain_ventilation, self.ventilation, VENTILATION_PHRASES
        )

    @property
    def ventilation_summary(self) -> str:
        """Return how good the outdoor air is and until or from when."""
        return self._activity_in_words(
            summarize_ventilation, self.ventilation, VENTILATION_PHRASES
        )

    @property
    def ventilation_days(self) -> dict[str, str | None]:
        """Return when the outdoor air suits ventilating today and tomorrow."""
        return self._days_in_words(
            ventilation_on, self.ventilation, VENTILATION_PHRASES
        )

    def _days_in_words(
        self,
        say: Callable[..., str | None],
        activity: ActivityPlan,
        catalogues: _Catalogues,
    ) -> dict[str, str | None]:
        """Return the good times of two days, counted where the forecast is for.

        The date says which day "today" is, as it can be another one where
        Home Assistant runs. Everything is None without a forecast.
        """
        today = self.snapshot.created_at.astimezone(activity.zone).date()
        return {
            "today_date": None if activity.plan is None else today.isoformat(),
            **{
                name: self._activity_in_words(
                    partial(say, day=day), activity, catalogues
                )
                for name, day in (
                    ("today_summary", today),
                    ("tomorrow_summary", today + timedelta(days=1)),
                )
            },
        }

    def _activity_in_words[Words: (str, str | None)](
        self,
        say: Callable[..., Words],
        activity: ActivityPlan,
        catalogues: _Catalogues,
    ) -> Words:
        units = self.hass.config.units
        return say(
            activity,
            now=self.snapshot.created_at,
            phrases=catalogues[self._language_in(catalogues)],
            # The units Home Assistant converts the sensors of this location to.
            # What a user sets for a single entity is that entity's alone.
            units=Units(
                temperature=units.temperature_unit,
                wind_speed=units.get_converted_unit(
                    SensorDeviceClass.WIND_SPEED, UnitOfSpeed.METERS_PER_SECOND
                )
                or UnitOfSpeed.METERS_PER_SECOND,
                precipitation=units.accumulated_precipitation_unit,
                distance=units.get_converted_unit(
                    SensorDeviceClass.DISTANCE, UnitOfLength.METERS
                )
                or UnitOfLength.METERS,
            ),
        )

    @property
    def feedback(self) -> FeedbackView:
        """Return whether a "too cold" rating can be given now, and on what."""
        return feedback_view(
            self.adaptation,
            now=dt_util.utcnow(),
            maximum=MIN_OUTDOOR_TEMPERATURE_HIGHEST,
        )

    async def async_request_refresh(self) -> None:
        """Ask SkyLuma for new data now, unless that was just done."""
        await self._coordinator.async_refresh_on_request()

    async def async_submit_too_cold(
        self, recommended_at: datetime | None = None
    ) -> None:
        """Rate the latest ventilation recommendation as too cold.

        With `recommended_at` only the one that began then. Raises
        FeedbackError when there is nothing to rate, SupersededError when
        another one is the latest, and HomeAssistantError when the rating
        cannot be saved.
        """
        async with self._feedback_lock:
            await self._async_commit(
                submit_too_cold(
                    self.adaptation,
                    now=dt_util.utcnow(),
                    maximum=MIN_OUTDOOR_TEMPERATURE_HIGHEST,
                    recommended_at=recommended_at,
                )
            )

    async def async_reset_adaptation(self) -> None:
        """Forget what was learned and use the configured minimum again.

        This also replaces a stored state that could not be read.
        """
        async with self._feedback_lock:
            await self._async_commit(
                reset(self.adaptation, now=dt_util.utcnow()), overwrite=True
            )

    async def _async_commit(
        self, changed: AdaptationState, *, overwrite: bool = False
    ) -> None:
        """Save a change the user made, and only then put it into effect.

        The caller holds the feedback lock, so changes are saved one after
        the other and a recommendation cannot be rated twice.
        """
        followed = self.adaptation.recommendation
        if not await self._async_save(changed, overwrite=overwrite):
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="feedback_not_saved"
            )
        # The recommendation may have moved on while the change was written;
        # then it is kept as it is now.
        moved_on = self.adaptation.recommendation != followed
        self.adaptation = replace(
            changed,
            recommendation=(
                self.adaptation.recommendation if moved_on else changed.recommendation
            ),
        )
        # The decision is made again from data already here: no request is sent.
        self._async_refresh()

    async def _async_save(
        self, state: AdaptationState, *, overwrite: bool = False
    ) -> bool:
        """Write the state, and raise or clear the repair notice about storage."""
        if self._stopped:
            return False
        saved = await self._store.async_save(state, overwrite=overwrite)
        if saved:
            self._saved = state
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)
        elif not self._stopped:
            self._async_report_storage_problem()
        return saved

    @property
    def _issue_id(self) -> str:
        return f"feedback_storage_{self._entry.entry_id}"

    @callback
    def _async_report_storage_problem(self) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=(
                "feedback_unreadable"
                if self._store.unreadable
                else "feedback_not_saved"
            ),
            translation_placeholders={"name": self._entry.title},
        )

    def _update(self) -> None:
        """Build a new snapshot, decide again and follow the recommendation."""
        self.snapshot = self._build()
        self._last_indoor_temperature = remember_temperature(
            self._last_indoor_temperature,
            self.snapshot.indoor.temperature,
            now=self.snapshot.created_at,
            policy=DEFAULT_POLICY,
        )
        self.decision = evaluate_ventilation(
            self.snapshot,
            self.thresholds,
            airing=airing(self.adaptation, self.snapshot.created_at),
            last_indoor_temperature=self._last_indoor_temperature,
        )
        current = self.adaptation.recommendation
        self.adaptation = track(
            self.adaptation,
            self.decision.verdict,
            self.snapshot.created_at,
            humidity=None
            if self.decision.humidity_unchecked
            else self.decision.airs_humidity,
            heat_unchecked=self.decision.heat_unchecked(
                for_humidity=current is not None and current.for_humidity
            ),
        )
        current = self.adaptation.recommendation
        if current is not None and self.decision.has_recovered(
            for_humidity=current.for_humidity
        ):
            self.adaptation = recover(self.adaptation)
        # Made from the snapshot, never the other way round: nothing the
        # weather entity shows can reach the decision.
        self.weather = self.weather_at(self.snapshot.created_at)
        # Likewise the further sensors: built beside the snapshot from the
        # same answers, and read by nothing that decides.
        self.readings = build_readings(
            now=self.snapshot.created_at,
            outdoor=self._coordinator.data,
            zone=self._coordinator.environment_time_zone,
        )
        # And what the forecast says about the activities: from the forecasts
        # that are already here, for the same moment.
        now, outdoor = self.snapshot.created_at, self._coordinator.data
        zone = self._coordinator.time_zone
        local_zone = dt_util.get_default_time_zone()
        self.laundry = plan_laundry(
            now=now, outdoor=outdoor, zone=zone, local_zone=local_zone
        )
        self._precipitation = remember_precipitation(
            self._precipitation, now=now, outdoor=outdoor
        )
        self.motorcycle = plan_motorcycle(
            now=now,
            outdoor=outdoor,
            zone=zone,
            local_zone=local_zone,
            earlier=self._precipitation,
        )
        self.ventilation = plan_ventilation(
            now=now,
            outdoor=outdoor,
            present=self.snapshot.outdoor,
            thresholds=self.decision.thresholds,
            zone=zone,
            local_zone=local_zone,
        )

    def weather_at(self, now: datetime) -> WeatherView:
        """Return what the weather entity shows at a moment, from data already here.

        The forecasts are cut to that moment; the present values are those of
        the latest snapshot. Nothing is asked for.
        """
        return build_weather_view(
            now=now,
            outdoor=self._coordinator.data,
            conditions=self.snapshot.outdoor,
            zone=self._coordinator.time_zone,
        )

    @callback
    def _async_persist(self) -> None:
        """Store the adaptation state when it differs from what is stored."""
        if self.adaptation == self._saved or self._store.unreadable:
            return
        # Remembered at once, so that further reports do not write it again.
        # A write that fails raises a repair notice; the next change of the
        # state is written in full and makes up for it.
        self._saved = self.adaptation
        self._entry.async_create_task(self.hass, self._async_save(self.adaptation))

    @callback
    def async_start(self) -> None:
        """Start following the sensors, the coordinator and the clock."""
        self._unsubscribe += [
            self._coordinator.async_add_listener(self._async_refresh),
            # The units and the language decide how values are shown and worded.
            self.hass.bus.async_listen(
                EVENT_CORE_CONFIG_UPDATE, self._async_core_config_updated
            ),
        ]
        if entity_ids := sorted(set(self.sensors.values())):
            self._unsubscribe += [
                async_track_state_change_event(
                    self.hass, entity_ids, self._async_state_changed
                ),
                async_track_state_report_event(
                    self.hass, entity_ids, self._async_state_reported
                ),
                async_track_entity_registry_updated_event(
                    self.hass, entity_ids, self._async_registry_updated
                ),
                # Entities without registry entry may still be on their way
                # until Home Assistant has started.
                async_at_started(self.hass, self._async_check_sensors),
            ]
            self._async_check_sensors()
        if self._store.unreadable:
            self._async_report_storage_problem()
        self._async_refresh()

    @callback
    def async_stop(self) -> None:
        """Stop following everything. Work still under way changes nothing more."""
        self._stopped = True
        while self._unsubscribe:
            self._unsubscribe.pop()()
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        if self._cancel_sensor_check is not None:
            self._cancel_sensor_check()
            self._cancel_sensor_check = None
        # The notices describe a loaded entry. A reload raises them again.
        for problem in SENSOR_ISSUES:
            ir.async_delete_issue(
                self.hass, DOMAIN, sensor_issue_id(problem, self._entry.entry_id)
            )

    @callback
    def _async_check_sensors(self, _now: object = None) -> None:
        """Raise or clear the repair notices about selected sensors."""
        if self._cancel_sensor_check is not None:
            self._cancel_sensor_check()
            self._cancel_sensor_check = None
        entry = self._entry
        # A sensor that was entered into the registry only now is remembered
        # as what is selected. An identity that is known is never replaced.
        options = async_remember_sensors(
            self.hass, entry.options, previous=entry.options
        )
        if options != entry.options:
            self.hass.config_entries.async_update_entry(entry, options=options)
        states = async_sensor_states(self.hass, options)

        def selected(state: SensorState) -> list[str]:
            return [options[option] for option, is_ in states.items() if is_ is state]

        now = dt_util.utcnow()
        self._absent_since = {
            entity_id: self._absent_since.get(entity_id, now)
            for entity_id in selected(SensorState.ABSENT)
            if self.hass.state is CoreState.running
        }
        overdue = [
            entity_id
            for entity_id, since in self._absent_since.items()
            if now - since >= ABSENT_SENSOR_GRACE
        ]
        if len(overdue) < len(self._absent_since):
            self._cancel_sensor_check = async_call_later(
                self.hass,
                ABSENT_SENSOR_GRACE + _EXPIRY_MARGIN,
                self._async_check_sensors,
            )
        for problem, entity_ids in (
            ("indoor_sensor_missing", [*selected(SensorState.REMOVED), *overdue]),
            ("indoor_sensor_disabled", selected(SensorState.DISABLED)),
            ("indoor_sensor_replaced", selected(SensorState.REPLACED)),
        ):
            issue_id = sensor_issue_id(problem, entry.entry_id)
            if not entity_ids:
                ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=problem,
                translation_placeholders={
                    "name": entry.title,
                    "entities": ", ".join(f"`{entity_id}`" for entity_id in entity_ids),
                },
            )

    @callback
    def async_add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call `listener` after each new snapshot. Returns a function to stop."""
        self._listeners.append(listener)

        @callback
        def remove() -> None:
            self._listeners.remove(listener)

        return remove

    @callback
    def async_add_weather_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        """Call `listener` whenever the weather or its forecasts have changed.

        Returns a function to stop.
        """
        self._weather_listeners.append(listener)

        @callback
        def remove() -> None:
            self._weather_listeners.remove(listener)

        return remove

    @callback
    def async_add_reading_listener(
        self, key: str, listener: Callable[[], None]
    ) -> CALLBACK_TYPE:
        """Call `listener` whenever the further value `key` has changed.

        Returns a function to stop.
        """
        listeners = self._reading_listeners.setdefault(key, [])
        listeners.append(listener)

        @callback
        def remove() -> None:
            listeners.remove(listener)

        return remove

    def _build(self) -> ContextSnapshot:
        readings: dict[Quantity, SensorReading | SensorProblem | None] = {}
        states = async_sensor_states(self.hass, self._entry.options)
        for option, sensor in states.items():
            quantity = INDOOR_OPTIONS[option]
            if (problem := _PROBLEMS.get(sensor)) is not None:
                # Above all an entity that only took over the entity ID of
                # the selected sensor is not read.
                readings[quantity] = problem
                continue
            state = self.hass.states.get(self.sensors[quantity])
            readings[quantity] = (
                None
                if state is None
                else SensorReading(
                    state=state.state,
                    unit=state.attributes.get(ATTR_UNIT_OF_MEASUREMENT),
                    reported_at=state.last_reported,
                    changed_at=state.last_changed,
                )
            )
        return build_snapshot(
            now=dt_util.utcnow(), indoor=readings, outdoor=self._coordinator.data
        )

    @callback
    def _async_refresh(self) -> None:
        """Build a new snapshot, decide again, tell the listeners and plan ahead."""
        if self._stopped:
            return
        self._update()
        self._async_persist()
        if self._cancel_timer is not None:
            self._cancel_timer()
            self._cancel_timer = None
        now = self.snapshot.created_at
        # The weather entity also changes when a forecast hour has passed,
        # the sun rises or sets, or a new day begins at the location.
        changes = [
            moment
            for moment in (
                self.snapshot.next_change_at,
                self.decision.room_present_until,
                self.weather.next_change_at,
                self.readings.next_change_at,
                self.laundry.next_change_at,
                self.motorcycle.next_change_at,
                self.ventilation.next_change_at,
            )
            if moment is not None
        ]
        if self._last_indoor_temperature is not None:
            changes.append(self._last_indoor_temperature.valid_until or now)
        # The end of the time in which an ended recommendation can be rated
        # changes what the feedback entities show.
        rate_until = self.feedback.rate_until
        if rate_until is not None and rate_until >= now:
            changes.append(rate_until)
        if changes:
            self._cancel_timer = async_track_point_in_utc_time(
                self.hass,
                self._async_timer_fired,
                max(min(changes), now) + _EXPIRY_MARGIN,
            )
        # The forecasts change far more often than anything the other
        # entities show, so the weather entity is told on its own.
        weather_shown = (self.weather, self.hass.config.units, self.language)
        if weather_shown != self._weather_shown:
            self._weather_shown = weather_shown
            for listener in list(self._weather_listeners):
                listener()
        # The further sensors are told on their own as well, each only of
        # its own value, so that what one shows never causes another entity
        # to be written.
        before, self._readings_shown = self._readings_shown, self._readings_now()
        for key, now_shown in self._readings_shown.items():
            if now_shown != before.get(key):
                for listener in list(self._reading_listeners.get(key, ())):
                    listener()
        # A sensor may report the same value every second. The entities are
        # only written when something they show has changed.
        decision = self.decision
        shown = (
            self.snapshot.outdoor,
            self.weather.provider,
            decision.verdict,
            decision.reasons,
            decision.thresholds,
            decision.indoor_absolute_humidity,
            decision.outdoor_absolute_humidity,
            decision.indoor_pm25.status,
            decision.indoor_pm25.reason,
            decision.indoor_pm25.value,
            decision.indoor_humidity.status,
            decision.indoor_humidity.value,
            # In the heat it names the temperature of the room.
            self.explanation,
            self.adaptation,
            self.feedback,
            self._coordinator.endpoints,
            self.hass.config.units.temperature_unit,
            self.language,
        )
        if shown == self._shown:
            return
        self._shown = shown
        for listener in list(self._listeners):
            listener()

    def _readings_now(self) -> dict[str, object]:
        """Return what each further sensor shows: its value, source and unit.

        The source of a weather value is the provider, which can become
        another while every number stays what it was. A temperature is shown
        in the unit of the instance, which can be changed at any time. The
        other units are Home Assistant's to convert, and it writes those
        sensors itself when they change.
        """
        provider = self.weather.provider
        unit = self.hass.config.units.temperature_unit
        language = self.language
        return {
            # The activity sensors are told on their own in the same way. Their
            # sentences name values in the units of the instance.
            LAUNDRY_KEY: (self.laundry, provider, self.hass.config.units, language),
            MOTORCYCLE_KEY: (
                self.motorcycle,
                provider,
                self.hass.config.units,
                language,
            ),
            VENTILATION_KEY: (
                self.ventilation,
                provider,
                self.hass.config.units,
                language,
            ),
            **{
                key: (
                    reading,
                    provider if key in WEATHER_KEYS else None,
                    unit if key in TEMPERATURE_KEYS else None,
                    language,
                )
                for key, reading in self.readings.values.items()
            },
        }

    @callback
    def _async_core_config_updated(self, _event: Event[Any]) -> None:
        """Show the new unit or language at once, not at the next reading."""
        self._async_refresh()

    @callback
    def _async_timer_fired(self, _now: datetime) -> None:
        self._cancel_timer = None
        self._async_refresh()

    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        if event.data["old_state"] is None or event.data["new_state"] is None:
            # The entity appeared or went away.
            self._async_check_sensors()
        self._async_refresh()

    @callback
    def _async_state_reported(self, _event: Event[EventStateReportedData]) -> None:
        self._async_refresh()

    @callback
    def _async_registry_updated(
        self, event: Event[er.EventEntityRegistryUpdatedData]
    ) -> None:
        """Follow a selected sensor to its new entity ID when it is renamed.

        Anything else that happens to its registry entry, such as its removal
        or being disabled, can change the repair notices.
        """
        data = event.data
        if data["action"] != "update" or "old_entity_id" not in data:
            self._async_refresh_sensors()
            return
        # Only the sensor that was selected is followed, not another entity
        # that had taken over its entity ID.
        old, new = data["old_entity_id"], data["entity_id"]
        renamed = er.async_get(self.hass).async_get(new)
        registry_id = None if renamed is None else renamed.id
        known = self._entry.options.get(CONF_INDOOR_SENSOR_IDS, {})
        options = {
            option: new
            if option in INDOOR_OPTIONS
            and entity_id == old
            and known.get(option, registry_id) == registry_id
            else entity_id
            for option, entity_id in self._entry.options.items()
        }
        if options == self._entry.options:
            self._async_refresh_sensors()
            return
        self.hass.config_entries.async_update_entry(self._entry, options=options)
        self.hass.config_entries.async_schedule_reload(self._entry.entry_id)

    @callback
    def _async_refresh_sensors(self) -> None:
        """Look at the selected sensors again and decide with what is found."""
        self._async_check_sensors()
        self._async_refresh()

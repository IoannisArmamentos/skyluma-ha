"""Config flow for the SkyLuma integration."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from math import ceil
import re
from typing import Any, override

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_LATITUDE,
    ATTR_LONGITUDE,
    ATTR_UNIT_OF_MEASUREMENT,
    CONF_LATITUDE,
    CONF_LOCATION,
    CONF_LONGITUDE,
    CONF_NAME,
    CONF_URL,
    PERCENTAGE,
    Platform,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import AbortFlow, section
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    LocationSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util
from homeassistant.util.location import distance
import probatio

from .api import (
    SkyLumaConnectionError,
    SkyLumaResponseError,
    normalize_url,
)
from .card import card_is_loaded
from .const import (
    CONF_CONFIRM_REPLACED,
    CONF_HUMIDITY_ADVICE,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_PM25_THRESHOLD,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
    CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
    CONF_SOURCE,
    COORDINATE_PRECISION,
    DEFAULT_URL,
    DOMAIN,
    LOGGER,
    MIN_OUTDOOR_TEMPERATURE_HIGHEST,
    MIN_OUTDOOR_TEMPERATURE_LOWEST,
    SOURCE_OPEN_METEO,
    SOURCE_SKYLUMA,
)
from .context import Quantity
from .context.indoor import supported_units
from .coordinator import (
    SkyLumaConfigEntry,
    SkyLumaNotAskedError,
    async_check_source,
    async_source_retry_at,
    server_url,
)
from .decision import DEFAULT_THRESHOLDS
from .entity import device_name
from .indoor_sensors import (
    INDOOR_OPTIONS,
    SensorState,
    async_remember_sensors,
    async_sensor_states,
)
from .languages import LANGUAGES
from .manager import thresholds_from_options
from .units import from_celsius, to_celsius

# The fields of the forms. Only a server has an address. A new location is given
# a name as well, which has a form of its own later.
_LOCATION = {probatio.Required(CONF_LOCATION): LocationSelector()}
_NEW_NAME = {probatio.Optional(CONF_NAME): TextSelector()}
_SERVER = {
    probatio.Required(CONF_URL): TextSelector(
        TextSelectorConfig(type=TextSelectorType.URL)
    )
}
_NAME_SCHEMA = probatio.Schema({probatio.Required(CONF_NAME): TextSelector()})


def _same_source(data: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    """Return whether two entries ask the same source about the same place."""

    def asked(entry: Mapping[str, Any]) -> tuple[str | None, float, float]:
        return server_url(entry), entry[CONF_LATITUDE], entry[CONF_LONGITUDE]

    return asked(data) == asked(other)


# The device classes a sensor may have to be selected for a quantity.
_DEVICE_CLASSES: dict[Quantity, tuple[SensorDeviceClass, ...]] = {
    Quantity.PM25: (SensorDeviceClass.PM25,),
    Quantity.TEMPERATURE: (SensorDeviceClass.TEMPERATURE,),
    Quantity.HUMIDITY: (SensorDeviceClass.HUMIDITY,),
    Quantity.PRESSURE: (
        SensorDeviceClass.ATMOSPHERIC_PRESSURE,
        SensorDeviceClass.PRESSURE,
    ),
}


def _sensor_selector(quantity: Quantity) -> EntitySelector:
    return EntitySelector(
        EntitySelectorConfig(
            domain=Platform.SENSOR,
            device_class=[str(value) for value in _DEVICE_CLASSES[quantity]],
        )
    )


def _humidity_selector() -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=40,
            max=90,
            step=1,
            unit_of_measurement=PERCENTAGE,
            mode=NumberSelectorMode.BOX,
        )
    )


# The sensors offered during setup: those that can change the advice.
_INDOOR_SCHEMA = probatio.Schema(
    {
        probatio.Optional(option): _sensor_selector(INDOOR_OPTIONS[option])
        for option in (CONF_INDOOR_PM25, CONF_INDOOR_TEMPERATURE, CONF_INDOOR_HUMIDITY)
    }
)
# What the setup suggests as limit. It counts only together with the switch,
# which is off until the user turns it on.
_SUGGESTED_HUMIDITY = 60
_HUMIDITY_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_HUMIDITY_ADVICE, default=False): BooleanSelector(),
        probatio.Required(
            CONF_INDOOR_HUMIDITY_THRESHOLD, default=_SUGGESTED_HUMIDITY
        ): _humidity_selector(),
    }
)


def _pm25_selector(minimum: float) -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(
            min=minimum,
            max=500,
            step=0.1,
            unit_of_measurement="μg/m³",
            mode=NumberSelectorMode.BOX,
        )
    )


# The parts of the options form below the sensors. The options themselves
# are stored flat. The sensors are not in a section: the frontend shows no
# error for a field inside one, and a sensor that is refused must say why.
SECTION_REPLACED = "replaced"
SECTION_LIMITS = "limits"


def _options_schema(
    temperature_unit: str, *, replaced: Mapping[str, str], limits_open: bool
) -> probatio.Schema:
    """Return the options form, with the temperature in the instance's unit.

    `replaced` names, by option, the entities that took over the entity ID of
    a selected sensor. For them the form asks which are to be used.
    """

    def degrees(celsius: float) -> float:
        return from_celsius(celsius, temperature_unit)

    confirm = probatio.Schema(
        {
            probatio.Optional(CONF_CONFIRM_REPLACED, default=list): SelectSelector(
                SelectSelectorConfig(
                    options=[
                        SelectOptionDict(value=option, label=label)
                        for option, label in replaced.items()
                    ],
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                )
            )
        }
    )
    limits = probatio.Schema(
        {
            probatio.Required(
                CONF_INDOOR_PM25_THRESHOLD, default=DEFAULT_THRESHOLDS.indoor_pm25
            ): _pm25_selector(1),
            probatio.Required(
                CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
                default=DEFAULT_THRESHOLDS.outdoor_pm25_clean,
            ): _pm25_selector(0),
            probatio.Required(
                CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
                default=DEFAULT_THRESHOLDS.outdoor_pm25_polluted,
            ): _pm25_selector(1),
            probatio.Required(
                CONF_MIN_OUTDOOR_TEMPERATURE,
                default=degrees(DEFAULT_THRESHOLDS.outdoor_temperature_min),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=degrees(MIN_OUTDOOR_TEMPERATURE_LOWEST),
                    max=degrees(MIN_OUTDOOR_TEMPERATURE_HIGHEST),
                    step=0.1,
                    unit_of_measurement=temperature_unit,
                    mode=NumberSelectorMode.BOX,
                )
            ),
            # Empty means off. Nothing is filled in, or saving the form for
            # another reason would switch it on.
            probatio.Optional(CONF_INDOOR_HUMIDITY_THRESHOLD): _humidity_selector(),
        }
    )
    return probatio.Schema(
        {
            **{
                probatio.Optional(option): _sensor_selector(quantity)
                for option, quantity in INDOOR_OPTIONS.items()
            },
            **(
                {probatio.Required(SECTION_REPLACED): section(confirm)}
                if replaced
                else {}
            ),
            # The limits have sensible defaults and are rarely changed.
            probatio.Required(SECTION_LIMITS): section(
                limits, {"collapsed": not limits_open}
            ),
        }
    )


@callback
def _sensor_error(
    hass: HomeAssistant, quantity: Quantity, entity_id: str
) -> str | None:
    """Return why a sensor cannot provide a quantity, or None when it can.

    The selector has already made sure that the entity is a sensor.
    A sensor that is currently unavailable is accepted when the entity registry
    still describes what it measures.
    """
    state = hass.states.get(entity_id)
    registered = er.async_get(hass).async_get(entity_id)
    if state is None and registered is None:
        return "entity_not_found"
    if registered is not None and registered.platform == DOMAIN:
        # These are outdoor values. Following one would also make every new
        # snapshot report to itself.
        return "own_sensor"

    device_class = unit = None
    if state is not None:
        device_class = state.attributes.get(ATTR_DEVICE_CLASS)
        unit = state.attributes.get(ATTR_UNIT_OF_MEASUREMENT)
    if registered is not None:
        device_class = (
            device_class or registered.device_class or registered.original_device_class
        )
        unit = unit or registered.unit_of_measurement

    if device_class is None and unit is None:
        return "unknown_measurement"
    if device_class is not None and device_class not in _DEVICE_CLASSES[quantity]:
        return "wrong_device_class"
    if unit is not None and unit not in supported_units(quantity):
        return "unsupported_unit"
    return None


@callback
def _sensor_errors(hass: HomeAssistant, given: Mapping[str, Any]) -> dict[str, str]:
    """Return, by option, why selected sensors cannot be used."""
    return {
        option: error
        for option, quantity in INDOOR_OPTIONS.items()
        if (entity_id := given.get(option))
        and (error := _sensor_error(hass, quantity, entity_id))
    }


# What earlier versions called a place that is neither the home nor in a zone.
_PLACES = {
    "en": "Location",
    **{code: words.place for code, words in LANGUAGES.items() if words.place},
}
# How far rounding to two decimals can move a place, in metres.
_ROUNDING_MARGIN = 800
_NUMBERED = re.compile(r"^(?P<base>.+?)(?: \d+)?$")


@callback
def _zone_names(
    hass: HomeAssistant, latitude: float, longitude: float, margin: float = 0
) -> list[str]:
    """Return the names of the zones a place lies in, the smallest first.

    Zones are the user's own names for places, so they say where an entry is
    for without putting coordinates into titles, device names and entity IDs.
    `margin` widens every zone by so many metres.
    """
    inside: list[tuple[float, str]] = []
    for zone in hass.states.async_all("zone"):
        attributes = zone.attributes
        if attributes.get("passive") or ATTR_LATITUDE not in attributes:
            continue
        away = distance(
            latitude, longitude, attributes[ATTR_LATITUDE], attributes[ATTR_LONGITUDE]
        )
        radius = float(attributes.get("radius", 0))
        if away is not None and away <= radius + margin:
            inside.append((radius, zone.name))
    return [name for _, name in sorted(inside)]


@callback
def _is_home(hass: HomeAssistant, latitude: float, longitude: float) -> bool:
    """Return whether a place is the home, to the precision that is stored."""
    config = hass.config
    return (
        round(config.latitude, COORDINATE_PRECISION),
        round(config.longitude, COORDINATE_PRECISION),
    ) == (
        round(latitude, COORDINATE_PRECISION),
        round(longitude, COORDINATE_PRECISION),
    )


@callback
def _place_name(hass: HomeAssistant, latitude: float, longitude: float) -> str | None:
    """Name a place after the home or a zone, or return None for any other.

    Only the user knows what to call such a place: to find its name, its
    coordinates would have to be sent to another service.
    """
    if _is_home(hass, latitude, longitude):
        return hass.config.location_name
    return next(iter(_zone_names(hass, latitude, longitude)), None)


def _numbered(name: str, taken: Iterable[str]) -> str:
    """Return `name`, with the lowest free number when it is in use."""
    taken = set(taken)
    if name not in taken:
        return name
    return next(numbered for n in count(2) if (numbered := f"{name} {n}") not in taken)


@callback
def _was_generated(hass: HomeAssistant, title: str, data: Mapping[str, Any]) -> bool:
    """Return whether a title is one this flow made up for a location.

    A title the user chose is theirs to keep. Coordinates as title are what
    earlier versions made up.
    """
    latitude, longitude = data[CONF_LATITUDE], data[CONF_LONGITUDE]
    if title == f"{latitude}, {longitude}":
        return True
    # The stored place is rounded and may lie a little outside the zone the
    # entry was named after.
    names = {
        *_PLACES.values(),
        *_zone_names(hass, latitude, longitude, _ROUNDING_MARGIN),
    }
    if _is_home(hass, latitude, longitude):
        names.add(hass.config.location_name)
    match = _NUMBERED.match(title)
    return match is not None and match["base"] in names


@dataclass(frozen=True, slots=True)
class _Occupant:
    """The entity that has the entity ID of a selected sensor that is gone."""

    entity_id: str
    # Its entity registry ID; None for an entity that is not registered.
    registry_id: str | None
    # How the form names it: by its name and its entity ID.
    label: str


@callback
def _async_replaced(
    hass: HomeAssistant, options: Mapping[str, Any]
) -> dict[str, _Occupant]:
    """Return, by option, what took the place of selected sensors."""
    registry = er.async_get(hass)
    found: dict[str, _Occupant] = {}
    for option, sensor in async_sensor_states(hass, options).items():
        if sensor is not SensorState.REPLACED:
            continue
        entity_id: str = options[option]
        registered = registry.async_get(entity_id)
        state = hass.states.get(entity_id)
        name = (
            state.name
            if state is not None
            else (registered and (registered.name or registered.original_name))
        )
        found[option] = _Occupant(
            entity_id,
            None if registered is None else registered.id,
            f"{name} ({entity_id})" if name else entity_id,
        )
    return found


class SkyLumaOptionsFlow(OptionsFlowWithReload):
    """Select the indoor sensors and set the limits of the ventilation rules."""

    config_entry: SkyLumaConfigEntry

    def __init__(self) -> None:
        """Initialize the flow."""
        # The replacements the form on screen asks about, by option: what
        # has the entity ID of the selected sensor now. Only what the user
        # was shown can be confirmed.
        self._offered: dict[str, _Occupant] = {}

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the indoor sensors and the limits."""
        errors: dict[str, str] = {}
        unit = self.hass.config.units.temperature_unit
        stored = self.config_entry.options.get(CONF_MIN_OUTDOOR_TEMPERATURE)
        replaced = _async_replaced(self.hass, self.config_entry.options)
        given: dict[str, Any] = {}
        ticked: list[str] = []
        if user_input is not None:
            # The form has sections; the options are stored flat.
            given = {
                option: user_input[option]
                for option in INDOOR_OPTIONS
                if option in user_input
            } | user_input[SECTION_LIMITS]
            # Not an option: it only says how to read the selection.
            ticked = user_input.get(SECTION_REPLACED, {}).get(CONF_CONFIRM_REPLACED, [])
            # What was offered may have changed while the form was open. An
            # entity the user did not see is not confirmed by their tick.
            if any(replaced.get(option) != self._offered[option] for option in ticked):
                errors["base"] = "replacement_changed"
                ticked = []
            errors |= _sensor_errors(self.hass, given)
            # The limits are stored in °C. A temperature that was left as shown
            # keeps its stored value, so that converting it back and forth
            # cannot pass for a change and discard what was learned.
            shown = given[CONF_MIN_OUTDOOR_TEMPERATURE]
            options = {
                **given,
                CONF_MIN_OUTDOOR_TEMPERATURE: (
                    stored
                    if stored is not None and shown == from_celsius(stored, unit)
                    else to_celsius(shown, unit)
                ),
            }
            try:
                thresholds_from_options(options)
            except ValueError:
                # Reported for the section: an error for a field inside one
                # is not shown.
                errors[SECTION_LIMITS] = "clean_above_polluted"
            if not errors:
                return self.async_create_entry(
                    data=async_remember_sensors(
                        self.hass,
                        options,
                        previous=self.config_entry.options,
                        confirm_replaced=ticked,
                    )
                )

        self._offered = replaced
        suggested = dict(given or self.config_entry.options)
        if user_input is None and stored is not None:
            suggested[CONF_MIN_OUTDOOR_TEMPERATURE] = from_celsius(stored, unit)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                _options_schema(
                    unit,
                    replaced={
                        option: occupant.label for option, occupant in replaced.items()
                    },
                    # A limit that was refused must be in view.
                    limits_open=SECTION_LIMITS in errors,
                ),
                {
                    **suggested,
                    SECTION_LIMITS: suggested,
                    SECTION_REPLACED: {CONF_CONFIRM_REPLACED: ticked},
                },
            ),
            errors=errors,
        )


class SkyLumaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SkyLuma."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        # The checked location and source, kept while the later steps are shown.
        self._data: dict[str, Any] = {}
        # The checked indoor sensors, kept while the humidity step is shown.
        self._options: dict[str, Any] = {}
        # The place as the user picked it, before rounding: a small zone is
        # found by it more reliably.
        self._picked: dict[str, Any] = {}
        # What the new location is to be called.
        self._name = ""
        # After a check that failed: from when the server is asked again.
        self._retry_at: datetime | None = None

    @staticmethod
    @callback
    @override
    def async_get_options_flow(config_entry: SkyLumaConfigEntry) -> SkyLumaOptionsFlow:
        """Return the options flow."""
        return SkyLumaOptionsFlow()

    @override
    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask where the data is to come from.

        A menu, because it has no entry that is chosen already: who learns
        the location is for the user to decide.
        """
        return self.async_show_menu(
            step_id="user", menu_options=[SOURCE_OPEN_METEO, SOURCE_SKYLUMA]
        )

    async def async_step_open_meteo(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the location, to get its data from Open-Meteo itself."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = await self._async_validate(user_input, errors)
            if data is not None:
                return await self._async_checked(data, user_input.get(CONF_NAME, ""))

        return self.async_show_form(
            step_id=SOURCE_OPEN_METEO,
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(_NEW_NAME | _LOCATION),
                user_input or {CONF_LOCATION: self._home()},
            ),
            errors=errors,
            description_placeholders=self._wait(),
        )

    async def async_step_skyluma(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the location and the SkyLuma server."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = await self._async_validate(user_input, errors)
            if data is not None:
                return await self._async_checked(data, user_input.get(CONF_NAME, ""))

        suggested = user_input or {
            CONF_LOCATION: self._home(),
            CONF_URL: DEFAULT_URL,
        }
        return self.async_show_form(
            step_id=SOURCE_SKYLUMA,
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(_NEW_NAME | _LOCATION | _SERVER), suggested
            ),
            errors=errors,
            description_placeholders=self._wait(),
        )

    def _home(self) -> dict[str, float]:
        return {
            CONF_LATITUDE: self.hass.config.latitude,
            CONF_LONGITUDE: self.hass.config.longitude,
        }

    async def _async_checked(self, data: dict[str, Any], name: str) -> ConfigFlowResult:
        """Go on with a source that answered for the location."""
        self._abort_if_configured(data)
        self._data = data
        if name.strip():
            return await self.async_step_name({CONF_NAME: name})
        place = _place_name(
            self.hass, self._picked[CONF_LATITUDE], self._picked[CONF_LONGITUDE]
        )
        if place is None:
            return await self.async_step_name()
        self._name = place
        return await self.async_step_indoor()

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for a name that was left out where none is known, or is taken.

        In a step of its own, because the form of the location is long: an error
        at its top can be out of sight.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if error := self._name_error(name):
                errors[CONF_NAME] = error
            else:
                self._name = name
                return await self.async_step_indoor()

        return self.async_show_form(
            step_id="name",
            data_schema=self.add_suggested_values_to_schema(
                _NAME_SCHEMA, user_input or {}
            ),
            errors=errors,
        )

    def _name_error(
        self, name: str, entry: SkyLumaConfigEntry | None = None
    ) -> str | None:
        """Return why a name cannot be that of a new location, or of `entry`."""
        if not name:
            return "name_required"
        return "name_taken" if name in self._titles(entry) else None

    def _abort_if_configured(self, data: Mapping[str, Any]) -> None:
        if any(
            _same_source(data, other.data) for other in self._async_current_entries()
        ):
            raise AbortFlow("already_configured")

    async def async_step_indoor(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to select indoor sensors, which can also be done later."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = _sensor_errors(self.hass, user_input)
            if not errors:
                self._options = async_remember_sensors(self.hass, user_input)
                if {CONF_INDOOR_TEMPERATURE, CONF_INDOOR_HUMIDITY} <= user_input.keys():
                    return await self.async_step_humidity()
                return self._async_create()

        return self.async_show_form(
            step_id="indoor",
            data_schema=self.add_suggested_values_to_schema(
                _INDOOR_SCHEMA, user_input or {}
            ),
            errors=errors,
        )

    async def async_step_humidity(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask whether humidity is to call for ventilation as well.

        Asked only with the two sensors it needs, and never assumed.
        """
        if user_input is None:
            return self.async_show_form(
                step_id="humidity", data_schema=_HUMIDITY_SCHEMA, last_step=True
            )
        if user_input[CONF_HUMIDITY_ADVICE]:
            self._options[CONF_INDOOR_HUMIDITY_THRESHOLD] = user_input[
                CONF_INDOOR_HUMIDITY_THRESHOLD
            ]
        return self._async_create()

    def _async_create(self) -> ConfigFlowResult:
        """Create the entry from what the steps collected."""
        # Another flow may have added the location in the meantime.
        self._abort_if_configured(self._data)
        title = _numbered(self._name, self._titles())
        return self.async_create_entry(
            title=title,
            data=self._data,
            options=self._options,
            # The page this dialog is on was loaded without the card, and has to
            # be loaded again before it knows of the dashboard.
            description=(
                "next_location" if card_is_loaded(self.hass) else "first_location"
            ),
            description_placeholders={"name": title},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask where the data of an entry is to come from."""
        entry = self._get_reconfigure_entry()
        return self.async_show_menu(
            step_id="reconfigure",
            menu_options=[
                f"reconfigure_{SOURCE_OPEN_METEO}",
                f"reconfigure_{SOURCE_SKYLUMA}",
                "reconfigure_name",
            ],
            description_placeholders={
                "current": (
                    "Open-Meteo Direct"
                    if server_url(entry.data) is None
                    else "SkyLuma Server"
                ),
            },
        )

    async def async_step_reconfigure_open_meteo(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the location of an entry that asks Open-Meteo itself."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = await self._async_validate(user_input, errors)
            if data is not None:
                return await self._async_reconfigured(data)

        return self.async_show_form(
            step_id=f"reconfigure_{SOURCE_OPEN_METEO}",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(_LOCATION),
                user_input or {CONF_LOCATION: self._stored()},
            ),
            errors=errors,
            description_placeholders=self._wait(),
        )

    async def async_step_reconfigure_skyluma(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the location or the server of an entry that asks a server."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = await self._async_validate(user_input, errors)
            if data is not None:
                return await self._async_reconfigured(data)

        suggested = user_input or {
            CONF_LOCATION: self._stored(),
            # One who comes from Open-Meteo is offered the public server.
            CONF_URL: server_url(entry.data) or DEFAULT_URL,
        }
        return self.async_show_form(
            step_id=f"reconfigure_{SOURCE_SKYLUMA}",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(_LOCATION | _SERVER), suggested
            ),
            errors=errors,
            description_placeholders=self._wait(),
        )

    def _stored(self) -> dict[str, float]:
        entry = self._get_reconfigure_entry()
        return {
            CONF_LATITUDE: entry.data[CONF_LATITUDE],
            CONF_LONGITUDE: entry.data[CONF_LONGITUDE],
        }

    async def _async_reconfigured(self, data: dict[str, Any]) -> ConfigFlowResult:
        """Give the entry a source that answered for the location.

        The entry stays the same one, so its device, entities, options and
        what feedback taught stay with it.
        """
        entry = self._get_reconfigure_entry()
        if any(
            other.entry_id != entry.entry_id and _same_source(data, other.data)
            for other in self._async_current_entries()
        ):
            return self.async_abort(reason="already_configured")
        # A title the user gave the entry is kept. Only a name this flow
        # made up follows the entry to another location.
        moved = (data[CONF_LATITUDE], data[CONF_LONGITUDE]) != (
            entry.data[CONF_LATITUDE],
            entry.data[CONF_LONGITUDE],
        )
        title = entry.title
        if moved and _was_generated(self.hass, title, entry.data):
            place = _place_name(
                self.hass, self._picked[CONF_LATITUDE], self._picked[CONF_LONGITUDE]
            )
            if place is None:
                self._data = data
                return await self.async_step_reconfigure_name()
            title = _numbered(place, self._titles(entry))
        return self.async_update_reload_and_abort(entry, title=title, data=data)

    async def async_step_reconfigure_name(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change what a location is called.

        From the menu, or after a location that was named after the home or a
        zone moved to a place without a name. The source is not asked, so this
        works while it cannot be reached.
        """
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            if error := self._name_error(name, entry):
                errors[CONF_NAME] = error
            elif self._data:
                return self.async_update_reload_and_abort(
                    entry, title=name, data=self._data
                )
            else:
                self._async_rename(entry, name)
                return self.async_abort(reason="reconfigure_successful")

        suggested = user_input or ({} if self._data else {CONF_NAME: entry.title})
        return self.async_show_form(
            step_id="reconfigure_name",
            data_schema=self.add_suggested_values_to_schema(_NAME_SCHEMA, suggested),
            errors=errors,
        )

    @callback
    def _async_rename(self, entry: SkyLumaConfigEntry, name: str) -> None:
        """Give an entry and its device another name.

        Without loading the entry again: that would make its entities
        unavailable while the source cannot be reached. Entity IDs and a name
        the user gave the device stay.
        """
        devices = dr.async_get(self.hass)
        # Before the title changes, so that a failure leaves the old name on both.
        device = devices.async_get_device_by_identifier(
            (DOMAIN, entry.entry_id), entry.entry_id
        )
        self.hass.config_entries.async_update_entry(entry, title=name)
        if device is not None:
            devices.async_update_device(device.id, name=device_name(name))

    async def _async_validate(
        self, user_input: dict[str, Any], errors: dict[str, str]
    ) -> dict[str, Any] | None:
        """Return the entry data when the source answers, else fill `errors`.

        Input with an address is for a SkyLuma server, input without one for
        Open-Meteo itself.
        """
        url = None
        if CONF_URL in user_input:
            try:
                url = normalize_url(user_input[CONF_URL])
            except ValueError:
                errors[CONF_URL] = "invalid_url"
                return None

        self._picked = user_input[CONF_LOCATION]
        latitude = round(self._picked[CONF_LATITUDE], COORDINATE_PRECISION)
        longitude = round(self._picked[CONF_LONGITUDE], COORDINATE_PRECISION)
        # Each source has its own words for a failure: only a server has an
        # address that could be wrong.
        suffix = "" if url else "_open_meteo"

        try:
            await async_check_source(self.hass, url, latitude, longitude)
        except SkyLumaNotAskedError:
            errors["base"] = f"asked_recently{suffix}"
        except SkyLumaConnectionError:
            errors["base"] = f"cannot_connect{suffix}"
        except SkyLumaResponseError:
            errors["base"] = f"invalid_response{suffix}"
        except Exception:  # noqa: BLE001 - shown to the user as an unknown error
            LOGGER.exception("Unexpected error while checking the data source")
            errors["base"] = "unknown"
        else:
            place = {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude}
            if url is None:
                return {CONF_SOURCE: SOURCE_OPEN_METEO, **place}
            return {CONF_SOURCE: SOURCE_SKYLUMA, CONF_URL: url, **place}
        # The source is not asked again at once. The form says until when.
        self._retry_at = async_source_retry_at(self.hass, url, latitude, longitude)
        return None

    def _wait(self) -> dict[str, str]:
        """Return when the server can be checked again, for the error texts."""
        if self._retry_at is None:
            return {"retry_time": "", "retry_minutes": "0"}
        seconds = (self._retry_at - dt_util.utcnow()).total_seconds()
        return {
            "retry_time": dt_util.as_local(self._retry_at).strftime("%H:%M"),
            "retry_minutes": str(max(ceil(seconds / 60), 1)),
        }

    def _titles(self, entry: SkyLumaConfigEntry | None = None) -> set[str]:
        """Return the names in use, without that of `entry`."""
        return {
            other.title for other in self._async_current_entries() if other is not entry
        }

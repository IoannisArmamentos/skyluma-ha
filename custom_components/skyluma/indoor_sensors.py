"""Keeping hold of the sensors a user selected.

The options name sensors by entity ID, which the user can change and which
another entity can take over. Next to it the ID of the sensor's entity
registry entry is remembered. It stays the same through a rename and belongs
to no other entity, so it tells whether an entity ID still means the sensor
that was selected.
"""

from collections.abc import Collection, Mapping
from enum import StrEnum
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_PM25,
    CONF_INDOOR_PRESSURE,
    CONF_INDOOR_SENSOR_IDS,
    CONF_INDOOR_TEMPERATURE,
)
from .context import Quantity

INDOOR_OPTIONS: dict[str, Quantity] = {
    CONF_INDOOR_PM25: Quantity.PM25,
    CONF_INDOOR_TEMPERATURE: Quantity.TEMPERATURE,
    CONF_INDOOR_HUMIDITY: Quantity.HUMIDITY,
    CONF_INDOOR_PRESSURE: Quantity.PRESSURE,
}


class SensorState(StrEnum):
    """Whether a selected sensor can be read, and if not, why."""

    USABLE = "usable"
    # Never was in the entity registry and has no state. Such an entity may
    # only not have been created yet.
    ABSENT = "absent"
    # Its registry entry is gone and nothing has its entity ID.
    REMOVED = "removed"
    DISABLED = "disabled"
    # Its registry entry is gone and its entity ID belongs to something else.
    REPLACED = "replaced"


@callback
def async_sensor_states(
    hass: HomeAssistant, options: Mapping[str, Any]
) -> dict[str, SensorState]:
    """Return the state of each selected sensor, by its option.

    A sensor that is unavailable or reports nothing is usable here: that is
    its state at the moment, not a matter of the configuration.
    """
    registry = er.async_get(hass)
    known: Mapping[str, str] = options.get(CONF_INDOOR_SENSOR_IDS, {})
    states: dict[str, SensorState] = {}
    for option in INDOOR_OPTIONS:
        if not (entity_id := options.get(option)):
            continue
        now_there = registry.async_get(entity_id)
        has_state = hass.states.get(entity_id) is not None
        if (registry_id := known.get(option)) is None:
            # No identity is known: an entity without registry entry, or a
            # selection from before identities were remembered.
            selected = now_there
            gone = SensorState.USABLE if has_state else SensorState.ABSENT
        else:
            selected = registry.async_get(registry_id)
            gone = (
                SensorState.REPLACED
                if now_there is not None or has_state
                else SensorState.REMOVED
            )
        if selected is None:
            states[option] = gone
        elif selected.disabled_by is not None:
            states[option] = SensorState.DISABLED
        else:
            states[option] = SensorState.USABLE
    return states


@callback
def async_remember_sensors(
    hass: HomeAssistant,
    options: Mapping[str, Any],
    *,
    previous: Mapping[str, Any] | None = None,
    confirm_replaced: Collection[str] = (),
) -> dict[str, Any]:
    """Return the options with the registry IDs of the selected sensors.

    `previous` are the options these replace. A selection that is the same as
    before keeps the identity it had, also when that sensor is gone and
    another entity has its entity ID: only the user can say that the other
    one is meant, by naming the option in `confirm_replaced` or by selecting
    anew.
    """
    registry = er.async_get(hass)
    previous = previous or {}
    before: Mapping[str, str] = previous.get(CONF_INDOOR_SENSOR_IDS, {})
    ids: dict[str, str] = {}
    for option in INDOOR_OPTIONS:
        if not (entity_id := options.get(option)):
            continue
        kept = before.get(option) if previous.get(option) == entity_id else None
        if kept is not None and (
            registry.async_get(kept) is not None or option not in confirm_replaced
        ):
            ids[option] = kept
        elif (registered := registry.async_get(entity_id)) is not None:
            ids[option] = registered.id
    remembered = {
        key: value for key, value in options.items() if key != CONF_INDOOR_SENSOR_IDS
    }
    if ids:
        remembered[CONF_INDOOR_SENSOR_IDS] = ids
    return remembered


@callback
def async_follow_sensors(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Point the options at selected sensors that were renamed meanwhile.

    While the entry is loaded a rename is followed as it happens. This makes
    up for renames while it was not: disabled, or waiting for SkyLuma. It
    also learns the identity of sensors selected before it was remembered.
    """
    registry = er.async_get(hass)
    options = dict(entry.options)
    known: Mapping[str, str] = options.get(CONF_INDOOR_SENSOR_IDS, {})
    for option, registry_id in known.items():
        if option not in INDOOR_OPTIONS or not options.get(option):
            continue
        # The remembered sensor still exists: it is the one that was selected,
        # whatever it is called now and whatever else took over its old name.
        if (registered := registry.async_get(registry_id)) is not None:
            options[option] = registered.entity_id
    options = async_remember_sensors(hass, options, previous=options)
    if options != entry.options:
        hass.config_entries.async_update_entry(entry, options=options)

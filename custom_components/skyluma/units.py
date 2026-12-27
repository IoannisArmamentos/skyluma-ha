"""Temperatures between °C, which is stored and decided on, and the instance's unit."""

from homeassistant.const import UnitOfTemperature
from homeassistant.util.unit_conversion import (
    TemperatureConverter,
    TemperatureDeltaConverter,
)


def from_celsius(celsius: float, unit: str) -> float:
    """Return a temperature in `unit`, to one decimal as it is shown."""
    return round(
        TemperatureConverter.convert(celsius, UnitOfTemperature.CELSIUS, unit), 1
    )


def to_celsius(value: float, unit: str) -> float:
    """Return a temperature given in `unit` in °C, to two decimals as stored."""
    return round(
        TemperatureConverter.convert(value, unit, UnitOfTemperature.CELSIUS), 2
    )


def difference_from_celsius(celsius: float, unit: str) -> float:
    """Return a temperature difference in `unit`, to one decimal."""
    return round(
        TemperatureDeltaConverter.convert(celsius, UnitOfTemperature.CELSIUS, unit), 1
    )

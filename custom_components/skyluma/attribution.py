"""Whose data an entity shows."""

from .conditions import OPEN_METEO, OPEN_WEATHER

# Open-Meteo's data is passed on under CC BY 4.0. A SkyLuma server reshapes
# it on the way, which the licence wants said.
_ADAPTED = ", adapted by SkyLuma"
_OPEN_METEO_WEATHER = "Weather data by Open-Meteo.com (CC BY 4.0)"
_UV = "UV index from CAMS by Open-Meteo.com (CC BY 4.0)"
_AIR_QUALITY = "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0)"
_ENVIRONMENT = (
    "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0)"
)
_OPEN_WEATHER = "Weather data by OpenWeather, provided through SkyLuma"
_OTHER_SOURCE = "Weather data provided through SkyLuma"
# A level is SkyLuma's reading of the forecast, and must not pass for more.
_POLLEN_LEVELS = (
    "Pollen levels are SkyLuma's, from the forecast's daily mean with the "
    "MeteoSwiss classes: a model estimate, not a measurement and not an "
    "official warning."
)


def weather_source(provider: str, *, direct: bool) -> str:
    """Return whose weather is shown, without a full stop.

    `direct` says that Open-Meteo was asked itself, not a SkyLuma server.
    """
    if provider == OPEN_METEO:
        return _OPEN_METEO_WEATHER if direct else _OPEN_METEO_WEATHER + _ADAPTED
    return _OPEN_WEATHER if provider == OPEN_WEATHER else _OTHER_SOURCE


def uv_source(*, direct: bool) -> str:
    """Return whose UV index is shown: the air-quality forecast's."""
    return _UV if direct else _UV + _ADAPTED


def air_quality_source(*, direct: bool) -> str:
    """Return whose air quality is judged, without a full stop."""
    return _AIR_QUALITY if direct else _AIR_QUALITY + _ADAPTED


def environment_source(*, direct: bool) -> str:
    """Return whose air quality, UV index and pollen are shown."""
    return f"{_ENVIRONMENT}." if direct else f"{_ENVIRONMENT}{_ADAPTED}."


def pollen_level_source(*, direct: bool) -> str:
    """Return whose pollen levels are shown, and what they are."""
    return f"{environment_source(direct=direct)} {_POLLEN_LEVELS}"

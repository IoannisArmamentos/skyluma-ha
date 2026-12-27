"""Turning a provider's condition code into a Home Assistant weather condition.

Plain Python: nothing here is imported from Home Assistant, and the
conditions are spelled as Home Assistant spells them.

Home Assistant knows fifteen conditions, the providers many more, so some
detail is lost on the way:

- Freezing rain and freezing drizzle become "rainy". There is no condition
  for ice, and "snowy-rainy" would promise snow that is not forecast.
- Drizzle, rain and rain showers of the same strength are all "rainy".
- Open-Meteo's thunderstorm without hail becomes "lightning": the code does
  not say whether rain falls with it.
- Haze and mist become "fog". Smoke, dust, sand, ash and tornadoes become
  "exceptional".
- "Mainly clear" counts as clear.
- A code that is not in the tables gives no condition at all.

A clear sky is "sunny" by day and "clear-night" by night. Which of the two
applies is for the caller to say; when it cannot, there is no condition.
"""

from typing import Final

CLEAR_NIGHT: Final = "clear-night"
CLOUDY: Final = "cloudy"
EXCEPTIONAL: Final = "exceptional"
FOG: Final = "fog"
HAIL: Final = "hail"
LIGHTNING: Final = "lightning"
LIGHTNING_RAINY: Final = "lightning-rainy"
PARTLY_CLOUDY: Final = "partlycloudy"
POURING: Final = "pouring"
RAINY: Final = "rainy"
SNOWY: Final = "snowy"
SNOWY_RAINY: Final = "snowy-rainy"
SUNNY: Final = "sunny"
WINDY: Final = "windy"

# A clear sky, which is "sunny" or "clear-night" depending on the sun.
_CLEAR: Final = "clear"

OPEN_METEO: Final = "openmeteo"
OPEN_WEATHER: Final = "openweather"

# WMO 4677 codes as Open-Meteo sends them.
WMO_CONDITIONS: Final[dict[int, str]] = {
    0: _CLEAR,  # Clear sky
    1: _CLEAR,  # Mainly clear
    2: PARTLY_CLOUDY,  # Partly cloudy
    3: CLOUDY,  # Overcast
    45: FOG,  # Fog
    48: FOG,  # Depositing rime fog
    51: RAINY,  # Light drizzle
    53: RAINY,  # Moderate drizzle
    55: RAINY,  # Dense drizzle
    56: RAINY,  # Light freezing drizzle
    57: RAINY,  # Dense freezing drizzle
    61: RAINY,  # Slight rain
    63: RAINY,  # Moderate rain
    65: POURING,  # Heavy rain
    66: RAINY,  # Light freezing rain
    67: RAINY,  # Heavy freezing rain
    71: SNOWY,  # Slight snowfall
    73: SNOWY,  # Moderate snowfall
    75: SNOWY,  # Heavy snowfall
    77: SNOWY,  # Snow grains
    80: RAINY,  # Slight rain showers
    81: RAINY,  # Moderate rain showers
    82: POURING,  # Violent rain showers
    85: SNOWY,  # Slight snow showers
    86: SNOWY,  # Heavy snow showers
    95: LIGHTNING,  # Thunderstorm, slight or moderate
    97: LIGHTNING,  # Thunderstorm, heavy
    96: HAIL,  # Thunderstorm with slight hail
    99: HAIL,  # Thunderstorm with heavy hail
}

# OpenWeather condition IDs, each one on its own.
OPEN_WEATHER_CONDITIONS: Final[dict[int, str]] = {
    200: LIGHTNING_RAINY,  # Thunderstorm with light rain
    201: LIGHTNING_RAINY,  # Thunderstorm with rain
    202: LIGHTNING_RAINY,  # Thunderstorm with heavy rain
    210: LIGHTNING,  # Light thunderstorm
    211: LIGHTNING,  # Thunderstorm
    212: LIGHTNING,  # Heavy thunderstorm
    221: LIGHTNING,  # Ragged thunderstorm
    230: LIGHTNING_RAINY,  # Thunderstorm with light drizzle
    231: LIGHTNING_RAINY,  # Thunderstorm with drizzle
    232: LIGHTNING_RAINY,  # Thunderstorm with heavy drizzle
    300: RAINY,  # Light intensity drizzle
    301: RAINY,  # Drizzle
    302: RAINY,  # Heavy intensity drizzle
    310: RAINY,  # Light intensity drizzle rain
    311: RAINY,  # Drizzle rain
    312: RAINY,  # Heavy intensity drizzle rain
    313: RAINY,  # Shower rain and drizzle
    314: POURING,  # Heavy shower rain and drizzle
    321: RAINY,  # Shower drizzle
    500: RAINY,  # Light rain
    501: RAINY,  # Moderate rain
    502: POURING,  # Heavy intensity rain
    503: POURING,  # Very heavy rain
    504: POURING,  # Extreme rain
    511: RAINY,  # Freezing rain
    520: RAINY,  # Light intensity shower rain
    521: RAINY,  # Shower rain
    522: POURING,  # Heavy intensity shower rain
    531: RAINY,  # Ragged shower rain
    600: SNOWY,  # Light snow
    601: SNOWY,  # Snow
    602: SNOWY,  # Heavy snow
    611: SNOWY_RAINY,  # Sleet
    612: SNOWY_RAINY,  # Light shower sleet
    613: SNOWY_RAINY,  # Shower sleet
    615: SNOWY_RAINY,  # Light rain and snow
    616: SNOWY_RAINY,  # Rain and snow
    620: SNOWY,  # Light shower snow
    621: SNOWY,  # Shower snow
    622: SNOWY,  # Heavy shower snow
    701: FOG,  # Mist
    711: EXCEPTIONAL,  # Smoke
    721: FOG,  # Haze
    731: EXCEPTIONAL,  # Sand or dust whirls
    741: FOG,  # Fog
    751: EXCEPTIONAL,  # Sand
    761: EXCEPTIONAL,  # Dust
    762: EXCEPTIONAL,  # Volcanic ash
    771: WINDY,  # Squalls
    781: EXCEPTIONAL,  # Tornado
    800: _CLEAR,  # Clear sky
    801: PARTLY_CLOUDY,  # Few clouds, 11 to 25 %
    802: PARTLY_CLOUDY,  # Scattered clouds, 25 to 50 %
    803: CLOUDY,  # Broken clouds, 51 to 84 %
    804: CLOUDY,  # Overcast clouds, 85 to 100 %
}

# OpenWeather's pictures, by the two digits of their code. Only used when an
# answer has no condition ID: a picture stands for a whole group, so this is
# less exact. "13" is also drawn for freezing rain and "50" for everything
# from mist to a tornado; they are read as what the picture shows.
OPEN_WEATHER_ICONS: Final[dict[str, str]] = {
    "01": _CLEAR,  # Clear sky
    "02": PARTLY_CLOUDY,  # Few clouds
    "03": PARTLY_CLOUDY,  # Scattered clouds
    "04": CLOUDY,  # Broken or overcast clouds
    "09": RAINY,  # Shower rain, drizzle
    "10": RAINY,  # Rain
    "11": LIGHTNING,  # Thunderstorm
    "13": SNOWY,  # Snow
    "50": FOG,  # Mist
}

_ICON_LENGTH = 3
# WMO codes run from 0 to 99.
_WMO_DIGITS = 2
_ICON_DAYTIME = {"d": True, "n": False}


def _wmo(icon: str | None) -> str | None:
    # Digits only: int() would also take "+3", " 3" or "٣". And no more of
    # them than a code has: int() refuses a text of thousands of digits.
    if (
        icon is None
        or len(icon) > _WMO_DIGITS
        or not (icon.isascii() and icon.isdigit())
    ):
        return None
    return WMO_CONDITIONS.get(int(icon))


def _open_weather_icon(icon: str | None) -> tuple[str | None, bool | None]:
    """Return the group of an OpenWeather picture and whether it shows the day."""
    if icon is None or len(icon) != _ICON_LENGTH:
        return None, None
    return OPEN_WEATHER_ICONS.get(icon[:2]), _ICON_DAYTIME.get(icon[2])


def condition(
    provider: str,
    icon: str | None,
    condition_id: int | None,
    *,
    daytime: bool | None,
    whole_day: bool = False,
) -> str | None:
    """Return the Home Assistant condition for a provider's code, if any.

    `daytime` says whether the sun is up at the time the code is for, None
    when that is not known. For OpenWeather it is only asked when the
    picture's own day or night mark is missing. `whole_day` is for a daily
    forecast, whose picture always shows the day: then only `daytime` counts.
    """
    if provider == OPEN_METEO:
        found = _wmo(icon)
    elif provider == OPEN_WEATHER:
        group, marked = _open_weather_icon(icon)
        found = (
            group if condition_id is None else OPEN_WEATHER_CONDITIONS.get(condition_id)
        )
        if marked is not None and not whole_day:
            daytime = marked
    else:
        return None
    if found != _CLEAR:
        return found
    if daytime is None:
        return None
    return SUNNY if daytime else CLEAR_NIGHT

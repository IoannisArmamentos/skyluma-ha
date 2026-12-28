"""Turning a provider's condition code into the weather type the activity rules read.

Plain Python. The types and tables are those of the SkyLuma web application,
which keeps more of them apart than Home Assistant's fifteen conditions do:
freezing rain, sleet, squalls, smoke, dust, ash and tornadoes each count on
their own here.
"""

from typing import Final

CLEAR: Final = "clear"
PARTLY_CLOUDY: Final = "partly_cloudy"
CLOUDY: Final = "cloudy"
OVERCAST: Final = "overcast"
FOG: Final = "fog"
MIST: Final = "mist"
HAZE: Final = "haze"
DRIZZLE: Final = "drizzle"
FREEZING_DRIZZLE: Final = "freezing_drizzle"
RAIN: Final = "rain"
FREEZING_RAIN: Final = "freezing_rain"
RAIN_SHOWERS: Final = "rain_showers"
SLEET: Final = "sleet"
SNOW: Final = "snow"
SNOW_SHOWERS: Final = "snow_showers"
THUNDERSTORM: Final = "thunderstorm"
THUNDERSTORM_HAIL: Final = "thunderstorm_hail"
SMOKE: Final = "smoke"
DUST: Final = "dust"
ASH: Final = "ash"
SQUALL: Final = "squall"
TORNADO: Final = "tornado"

# The types that name precipitation, even when its forecast amount is zero.
PRECIPITATION: Final = frozenset(
    {
        DRIZZLE,
        FREEZING_DRIZZLE,
        RAIN,
        FREEZING_RAIN,
        RAIN_SHOWERS,
        SLEET,
        SNOW,
        SNOW_SHOWERS,
        THUNDERSTORM,
        THUNDERSTORM_HAIL,
    }
)


def _each(codes: tuple[int, ...], kind: str) -> dict[int, str]:
    return dict.fromkeys(codes, kind)


# WMO 4677 codes as Open-Meteo sends them.
_WMO: Final[dict[int, str]] = {
    0: CLEAR,
    **_each((1, 2), PARTLY_CLOUDY),
    3: OVERCAST,
    **_each((45, 48), FOG),
    **_each((51, 53, 55), DRIZZLE),
    **_each((56, 57), FREEZING_DRIZZLE),
    **_each((61, 63, 65), RAIN),
    **_each((66, 67), FREEZING_RAIN),
    **_each((71, 73, 75, 77), SNOW),
    **_each((80, 81, 82), RAIN_SHOWERS),
    **_each((85, 86), SNOW_SHOWERS),
    **_each((95, 97), THUNDERSTORM),
    **_each((96, 99), THUNDERSTORM_HAIL),
}

# OpenWeather condition IDs.
_OPEN_WEATHER_IDS: Final[dict[int, str]] = {
    **_each((200, 201, 202, 210, 211, 212, 221, 230, 231, 232), THUNDERSTORM),
    **_each((300, 301, 302, 310, 311, 312, 313, 314, 321), DRIZZLE),
    **_each((500, 501, 502, 503, 504), RAIN),
    511: FREEZING_RAIN,
    **_each((520, 521, 522, 531), RAIN_SHOWERS),
    **_each((600, 601, 602), SNOW),
    **_each((611, 612, 613, 615, 616), SLEET),
    **_each((620, 621, 622), SNOW_SHOWERS),
    701: MIST,
    711: SMOKE,
    721: HAZE,
    **_each((731, 751, 761), DUST),
    741: FOG,
    762: ASH,
    771: SQUALL,
    781: TORNADO,
    800: CLEAR,
    **_each((801, 802), PARTLY_CLOUDY),
    803: CLOUDY,
    804: OVERCAST,
}

# OpenWeather's pictures, by the two digits of their code: used when an hour
# has no condition ID, or one that is not in the table.
_OPEN_WEATHER_ICONS: Final[dict[str, str]] = {
    "01": CLEAR,
    "02": PARTLY_CLOUDY,
    "03": CLOUDY,
    "04": OVERCAST,
    "09": RAIN,
    "10": RAIN_SHOWERS,
    "11": THUNDERSTORM,
    "13": SNOW,
    "50": FOG,
}

_DAY_OR_NIGHT = ("d", "n")
_WMO_DIGITS = 2
_ICON_DIGITS = 2
_ID_DIGITS = 3


def _digits(text: str) -> bool:
    # ASCII digits only: int() would also take "٣".
    return text.isascii() and text.isdigit()


def weather_type(icon: str | None, condition_id: int | None) -> str | None:
    """Return the weather type of a provider's code, None when it names none.

    The code says by its form whose it is: one or two digits are a WMO code,
    two digits with "d" or "n" an OpenWeather picture, which a known
    condition ID makes exact. A picture code that carries the ID itself
    ("511d") is read as that ID.
    """
    code = "" if icon is None else icon.strip()
    if code.endswith(_DAY_OR_NIGHT) and _digits(code[:-1]):
        number = code[:-1]
        if len(number) == _ICON_DIGITS:
            exact = (
                None if condition_id is None else _OPEN_WEATHER_IDS.get(condition_id)
            )
            return exact or _OPEN_WEATHER_ICONS.get(number)
        if len(number) == _ID_DIGITS:
            return _OPEN_WEATHER_IDS.get(int(number))
        return None
    if _digits(code) and len(code) <= _WMO_DIGITS:
        return _WMO.get(int(code))
    return None

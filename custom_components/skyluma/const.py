"""Constants for the SkyLuma integration."""

from datetime import timedelta
import logging

DOMAIN = "skyluma"
LOGGER = logging.getLogger(__package__)

# The key of the button that a rating is given by, in every location.
TOO_COLD_KEY = "too_cold"

DEFAULT_URL = "https://skyluma.app"

# Where an entry gets weather and air quality from. An entry from before the
# choice existed names no source and asks a SkyLuma server.
CONF_SOURCE = "source"
SOURCE_OPEN_METEO = "open_meteo"
SOURCE_SKYLUMA = "skyluma"

# How often the schedule asks, whichever the source. A SkyLuma server caches
# weather for 10 minutes and air quality for 30, every answer it has to fetch
# counts against a budget all its users share, and Open-Meteo limits requests
# too. So the schedule asks no more often than the freshness rules need:
# weather counts as current for an hour, air quality for two.
WEATHER_INTERVAL = timedelta(minutes=30)
ENVIRONMENT_INTERVAL = timedelta(minutes=60)
# Air quality is not requested again sooner than this after any request for
# it, answered or not, whoever wants it: the schedule after a failure, the
# update_entity action, a repeated setup, a reload or the check of a new
# configuration.
ENVIRONMENT_RETRY_INTERVAL = timedelta(minutes=30)
# A weather request that failed is not repeated sooner than this, whoever
# wants it. An outage therefore causes no more requests than normal operation.
WEATHER_RETRY_INTERVAL = WEATHER_INTERVAL
# After an answer, the update_entity action asks for the weather at most this
# often.
REQUESTED_REFRESH_INTERVAL = timedelta(seconds=30)
# The longest Retry-After that is followed as sent. The request budgets of a
# SkyLuma server are per minute, hour and day, so it cannot mean more than a
# day, and Home Assistant bounds the retry of a setup the same way. A larger
# value is followed for a day; the answer to the next request then says how to
# go on.
MAX_RETRY_AFTER = timedelta(hours=24)

# Coordinates are rounded to about 1 km before they are stored or sent.
COORDINATE_PRECISION = 2

# Options: the user's own sensors.
CONF_INDOOR_PM25 = "indoor_pm25"
CONF_INDOOR_TEMPERATURE = "indoor_temperature"
CONF_INDOOR_HUMIDITY = "indoor_humidity"
CONF_INDOOR_PRESSURE = "indoor_pressure"
# Options: the entity registry IDs of those sensors, kept by the integration
# to find a sensor again after it was renamed.
CONF_INDOOR_SENSOR_IDS = "indoor_sensor_ids"
# Options form only, never stored: the user's word that an entity which took
# over the entity ID of a selected sensor is the one to use.
CONF_CONFIRM_REPLACED = "confirm_replaced_sensors"

# Options: the limits of the ventilation rules. PM2.5 in μg/m³, temperature in °C.
CONF_INDOOR_PM25_THRESHOLD = "indoor_pm25_threshold"
CONF_OUTDOOR_PM25_CLEAN_THRESHOLD = "outdoor_pm25_clean_threshold"
CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD = "outdoor_pm25_polluted_threshold"
CONF_MIN_OUTDOOR_TEMPERATURE = "min_outdoor_temperature"
# Relative humidity in %. Without it humidity plays no part in the advice.
CONF_INDOOR_HUMIDITY_THRESHOLD = "indoor_humidity_threshold"
# Setup form only, never stored: whether humidity is to play a part.
CONF_HUMIDITY_ADVICE = "humidity_advice"

# The range in which the minimum outdoor temperature may be set, and the
# highest value feedback may raise it to.
MIN_OUTDOOR_TEMPERATURE_LOWEST = -30.0
MIN_OUTDOOR_TEMPERATURE_HIGHEST = 40.0

"""The entities of a location, as tests expect them."""

# The entities of a location before the further sensors, by entity ID.
EARLIER_ENTITY_IDS = {
    "sensor.skyluma_home_outdoor_pm2_5",
    "sensor.skyluma_home_outdoor_pm10",
    "sensor.skyluma_home_outdoor_temperature",
    "sensor.skyluma_home_outdoor_humidity",
    "sensor.skyluma_home_outdoor_pressure",
    "sensor.skyluma_home_wind_speed",
    "sensor.skyluma_home_wind_gusts",
    "sensor.skyluma_home_ventilation_recommendation",
    "sensor.skyluma_home_ventilation_reason",
    "sensor.skyluma_home_minimum_outdoor_temperature",
    "sensor.skyluma_home_too_cold_ratings",
    "sensor.skyluma_home_feedback",
    "button.skyluma_home_too_cold",
    "button.skyluma_home_reset_learned_temperature",
    "binary_sensor.skyluma_home_weather_connection",
    "binary_sensor.skyluma_home_air_quality_connection",
    "sensor.skyluma_home_weather_last_update",
    "sensor.skyluma_home_air_quality_last_update",
    "sensor.skyluma_home_service_status",
    "weather.skyluma_home",
}

# The further sensors, by the end of their unique ID: the end of their
# entity ID. Written out, because both must stay as they are.
ENABLED_READINGS = {
    "apparent_temperature": "apparent_temperature",
    "precipitation_probability": "precipitation_probability",
    "european_aqi": "european_aqi",
    "uv_index": "uv_index",
}
DISABLED_READINGS = {
    "us_aqi": "us_aqi",
    "nitrogen_dioxide": "nitrogen_dioxide",
    "ozone": "ozone",
    "sulphur_dioxide": "sulphur_dioxide",
    "carbon_monoxide": "carbon_monoxide",
    "dust": "dust",
    "uv_index_clear_sky": "uv_index_clear_sky",
    "dew_point": "dew_point",
    "visibility": "visibility",
    "wind_direction": "wind_direction",
    "solar_radiation": "solar_radiation",
    "precipitation": "precipitation",
    "pollen_alder": "alder_pollen",
    "pollen_birch": "birch_pollen",
    "pollen_grass": "grass_pollen",
    "pollen_mugwort": "mugwort_pollen",
    "pollen_olive": "olive_pollen",
    "pollen_ragweed": "ragweed_pollen",
    "pollen_level": "pollen_level",
}
READINGS = {**ENABLED_READINGS, **DISABLED_READINGS}

# The activities judged from the forecast, which came after those. By the
# end of their unique ID, with the end of their entity ID.
ACTIVITIES = {
    "laundry_drying": "laundry_drying",
    "motorcycle_riding": "motorcycle_riding",
    "ventilation_conditions": "ventilation_conditions",
}
ACTIVITY_ENTITY_IDS = {f"sensor.skyluma_home_{name}" for name in ACTIVITIES.values()}

ENABLED_BY_DEFAULT = (
    len(EARLIER_ENTITY_IDS) + len(ENABLED_READINGS) + len(ACTIVITY_ENTITY_IDS)
)
AT_MOST = len(EARLIER_ENTITY_IDS) + len(READINGS) + len(ACTIVITY_ENTITY_IDS)


def reading_id(key: str, device: str = "skyluma_home") -> str:
    """Return the entity ID of one of the further sensors."""
    return f"sensor.{device}_{READINGS[key]}"

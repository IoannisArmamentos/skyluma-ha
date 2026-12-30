"""SkyLuma in Spanish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Ventila brevemente: {indoor}, {outdoor} y {temperature}.",
    "do_not_ventilate": "Evita ventilar debido {causes}: {facts}.",
    "no_action_needed": "No hace falta ventilar: {indoor}.",
    "no_recommendation": (
        "Sin recomendación: {indoor}, pero se prevé un nivel de PM2.5 exterior de "
        "{value} μg/m³, entre el límite de aire limpio ({clean}) y el de aire "
        "contaminado ({polluted})."
    ),
    "ventilate_humidity": (
        "Ventila brevemente: {humidity}, {moisture}, {outdoor} y {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Evita ventilar debido a la humedad del aire exterior: {humidity} y {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Sin recomendación: {humidity}, pero ventilar apenas la reduciría, porque "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Sin recomendación: {indoor}, pero al ventilar entraría calor, porque "
        "{heat}.{moderate} Si puedes, reduce la fuente de partículas y usa una "
        "campana extractora o un purificador de aire, si tienes."
    ),
    "too_hot_for_humidity": (
        "Evita ventilar debido al calor exterior: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, superior a la de la habitación ({room} {unit})",
    "hotter_than_last": (
        "{outside} y la habitación estaba a {room} {unit} en la última lectura"
    ),
    "hot_room_unknown": (
        "{outside} (igual o superior a {limit}) y se desconoce la temperatura actual "
        "de la habitación"
    ),
    "outside_estimate": "la temperatura exterior estimada es de {value} {unit}",
    "outside_forecast": "la temperatura exterior prevista es de {value} {unit}",
    "and_moderate": (
        " Se prevé un nivel de PM2.5 exterior de {value} μg/m³, por encima del límite "
        "de aire limpio ({clean})."
    ),
    "insufficient_data": "No hay datos suficientes para una recomendación: {problems}.",
    "and": " y ",
    "next_problem": "; ",
    "indoor_pm25": (
        "el nivel de PM2.5 interior es de {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_pm25": (
        "el nivel de PM2.5 exterior previsto es de {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "la temperatura exterior estimada es de {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "la temperatura exterior prevista es de {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "la humedad interior es del {value} % ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "la humedad interior es del {value} % (la recomendación empezó en {limit} y "
        "termina por debajo de {end})"
    ),
    "drier": (
        "el aire exterior contiene {value} g/m³ menos de humedad ({comparison} {limit})"
    ),
    "more_humid": (
        "el aire exterior contiene {value} g/m³ más de humedad ({comparison} {limit})"
    ),
    "hardly_drier": (
        "el aire exterior contiene solo {value} g/m³ menos de humedad ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "el aire exterior contiene más o menos la misma humedad",
    "not_drier": "el aire exterior no contiene menos humedad",
    "limit_raised": "{limit}, elevado desde {configured} por tus valoraciones",
    "at_or_above": "igual o superior a",
    "at_or_below": "igual o inferior a",
    "below": "inferior a",
    "at_least": "al menos",
    "cause_outdoor_pm25_high": "a la contaminación del aire exterior",
    "cause_outdoor_temperature_too_low": "a la baja temperatura exterior",
    "name_indoor_pm25": "PM2.5 interior",
    "name_indoor_temperature": "temperatura interior",
    "name_indoor_humidity": "humedad interior",
    "name_outdoor_humidity": "humedad exterior",
    "name_outdoor_pm25": "PM2.5 exterior",
    "name_outdoor_temperature": "temperatura exterior",
    "unusable": "{status} de {name}",
    "unusable_because": "{status} de {name} ({why})",
    "status_missing": "faltan datos",
    "status_stale": "datos desactualizados",
    "status_invalid": "datos no válidos",
    "why_not_configured": (
        "no hay ningún sensor seleccionado; elige uno en «Configurar», en la página de "
        "la integración"
    ),
    "why_entity_not_found": "el sensor seleccionado no existe",
    "why_entity_removed": (
        "el sensor seleccionado se ha eliminado; selecciona otro en «Configurar»"
    ),
    "why_entity_disabled": (
        "el sensor seleccionado está deshabilitado; habilítalo o selecciona otro en "
        "«Configurar»"
    ),
    "why_entity_replaced": (
        "otra entidad ha reemplazado al sensor seleccionado; confírmala o cámbiala en "
        "«Configurar»"
    ),
    "why_unavailable": "el sensor no está disponible",
    "why_unknown": "el sensor aún no tiene ningún valor",
    "why_no_data": "SkyLuma no los ha proporcionado",
    "why_value_not_reported": "SkyLuma no indica ningún valor",
    "why_period_not_covered": "el pronóstico no cubre el momento actual",
    "why_not_numeric": "el valor no es un número",
    "why_unsupported_unit": "la unidad no es compatible",
    "why_out_of_range": "el valor no es verosímil",
    "why_future_timestamp": "su hora está en el futuro",
    "why_too_old": "el último valor es demasiado antiguo",
    "moisture_less": (
        " El aire exterior contiene menos humedad que el interior ({outdoor} frente a "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " El aire exterior no contiene menos humedad que el interior ({outdoor} frente "
        "a {indoor} g/m³)."
    ),
    "pm25_not_measured": " El nivel de PM2.5 interior no se mide.",
    "humidity_not_checked": " No se ha comprobado la humedad interior: {problems}.",
    "room_not_checked": (
        " No se ha podido comprobar si la habitación está mucho más fresca que el "
        "exterior: {problem}."
    ),
    "drier_but_cold": (
        " La humedad interior es alta y el aire exterior contiene menos, pero la "
        "temperatura exterior está por debajo de tu mínimo."
    ),
    "brief_ventilate": "PM2.5 interior alto · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 interior bajo · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 exterior · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 exterior alto · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Demasiado frío fuera · {temperature}",
    "brief_room_unchecked": "Interior: PM2.5 {indoor} μg/m³ · Temp. desconocida",
    "brief_too_hot_for_pm25": "PM2.5 interior {indoor} μg/m³ · Calor fuera",
    "brief_outdoor_temperature_too_high": "Demasiado calor fuera · {temperature}",
    "brief_ventilate_humidity": "Humedad interior alta · {humidity} %",
    "brief_continuing": "Humedad interior aún elevada · {humidity} %",
    "brief_outdoor_air_more_humid": "Más humedad fuera que dentro",
    "brief_outdoor_air_not_drier": "Humedad interior alta · Poca diferencia fuera",
    "brief_humidity_acceptable": "La humedad interior no es alta · {humidity} %",
    "brief_humidity_not_checked": "PM2.5 interior bajo · Humedad sin comprobar",
    "brief_both": "PM2.5 exterior alto · Demasiado frío",
    "brief_more": "{problem} · {count} más",
    "brief_missing": "Faltan datos de {name}",
    "brief_stale": "Datos antiguos de {name}",
    "brief_invalid": "Datos no válidos de {name}",
    "brief_not_configured": "Sin sensor de {name}",
    "brief_entity_not_found": "Sensor de {name} no encontrado",
    "brief_entity_removed": "Sensor de {name} eliminado",
    "brief_entity_disabled": "Sensor de {name} deshabilitado",
    "brief_entity_replaced": "Sensor de {name} reemplazado",
    "brief_name_outdoor_temperature": "temperatura exterior",
    "brief_name_indoor_temperature": "temperatura interior",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo no los ha proporcionado",
    "why_value_not_reported": "Open-Meteo no indica ningún valor",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "No hay ningún pronóstico del tiempo en uso, así que no se puede evaluar si "
        "conviene tender la ropa fuera."
    ),
    "start_favourable": (
        "Condiciones favorables para tender la ropa ahora: las próximas {hours} horas "
        "cumplen todos los criterios."
    ),
    "start_favourable_unchecked": (
        "Condiciones favorables para tender la ropa ahora, hasta donde se ha podido "
        "comprobar: ninguna de las comprobaciones hechas para las próximas {hours} "
        "horas lo desaconseja."
    ),
    "start_less_favourable": (
        "Condiciones menos favorables para tender la ropa ahora: {reasons}."
    ),
    "start_unfavourable": (
        "Condiciones desfavorables para tender la ropa ahora: {reasons}."
    ),
    "start_unknown": (
        "No hay datos suficientes para evaluar si conviene tender la ropa ahora: "
        "{reasons}."
    ),
    "current_differs": (
        "Esta hora por sí sola es {level}, pero la ropa necesita {hours} horas "
        "adecuadas seguidas."
    ),
    "best": "Mejor momento del pronóstico: {window}, {level}.",
    "best_because": "Mejor momento del pronóstico: {window}, {level} ({reasons}).",
    "first_favourable": "Primer momento favorable: {window}.",
    "earlier": "Antes: {window}, {level}.",
    "earlier_because": "Antes: {window}, {level} ({reasons}).",
    "none": (
        "En el pronóstico, que llega hasta {day} a las {time}, no hay ningún momento "
        "adecuado de al menos {hours} horas entre las {start} y las {end}."
    ),
    "none_uncertain": (
        "No se ha encontrado ningún momento adecuado de al menos {hours} horas entre "
        "las {start} y las {end}, pero al pronóstico, que llega hasta {day} a las "
        "{time}, le faltan datos para descartarlo."
    ),
    "limits": "Limitaciones principales: {reasons}.",
    "not_checked": "Sin comprobar: {checks}.",
    "later": "{reason}, desde las {time}",
    "next_reason": "; ",
    "and": " y ",
    "now_until": (
        "desde ahora hasta las {time} (tiende la ropa a más tardar a las {last})"
    ),
    "now_until_day": "desde ahora hasta {day} a las {time}",
    "range": "{day} de {start} a {end}",
    "today": "hoy",
    "tomorrow": "mañana",
    "weekdays": (
        "el lunes,el martes,el miércoles,el jueves,el viernes,el sábado,el domingo"
    ),
    "level_favourable": "favorable",
    "level_less_favourable": "menos favorable",
    "level_unfavourable": "desfavorable",
    "level_unknown": "sin evaluar",
    "condition": "pronóstico de {condition}",
    "freezing_air": "aire a {value}, la ropa se congelaría",
    "cold_air": "aire a {value}, la ropa se seca despacio",
    "too_wet": "demasiado riesgo de que la ropa se moje ({detail})",
    "rain_chance": "{chance} % de probabilidad de precipitación",
    "rain_amount": "hasta {amount} por hora",
    "rain_trace": "menos de {amount} por hora",
    "less_than": "<{amount}",
    "wind": "viento de {value}",
    "calm": "poco viento ({value})",
    "gusts": "rachas de {value}",
    "humidity": "humedad del {value} %",
    "near_dew": "aire a solo {value} del punto de rocío",
    "low_sun": "poca insolación ({value} W/m²)",
    "dark": "sin luz del día",
    "outside_suggested_hours": "fuera del horario de {start} a {end}",
    "missing": "faltan datos de {name}",
    "missing_forecast": (
        "el pronóstico no cubre por completo las próximas {hours} horas"
    ),
    "name_temperature": "temperatura",
    "name_precipitation": "precipitación",
    "name_wind": "viento",
    "name_humidity": "humedad",
    "check_condition": "el tipo de tiempo",
    "check_gusts": "las rachas",
    "check_dew_point": "el punto de rocío",
    "check_solar_radiation": "la insolación",
    "check_daylight": "la luz del día",
    "type_thunderstorm": "tormenta",
    "type_thunderstorm_hail": "tormenta con granizo",
    "type_freezing_rain": "lluvia helada",
    "type_freezing_drizzle": "llovizna helada",
    "type_snow": "nieve",
    "type_snow_showers": "chubascos de nieve",
    "type_sleet": "aguanieve",
    "type_tornado": "tornado",
    "type_ash": "ceniza volcánica",
    "type_squall": "turbonada",
    "type_smoke": "humo",
    "type_dust": "polvo o arena",
    "brief": "{reason} · {detail}",
    "brief_dry": "Seco",
    "brief_good": "Buen tiempo",
    "brief_hours": "{verdict} durante {hours} horas",
    "brief_unchecked": "{verdict}, {check} sin comprobar",
    "brief_unchecked_several": "{verdict}, {count} datos sin comprobar",
    "brief_check_condition": "tipo de tiempo",
    "brief_check_gusts": "rachas",
    "brief_check_dew_point": "punto de rocío",
    "brief_check_solar_radiation": "sol",
    "brief_check_daylight": "luz del día",
    "brief_no_forecast": "Sin pronóstico actual",
    "brief_missing": "faltan datos de {name}",
    "brief_missing_several": "Pronóstico incompleto",
    "brief_name_precipitation": "lluvia",
    "brief_thunderstorm": "Tormenta",
    "brief_rain": "Lluvia",
    "brief_rain_risk": "Riesgo de lluvia",
    "brief_freezing_air": "Aire helado",
    "brief_cold_air": "Aire fresco",
    "brief_wind": "Viento fuerte",
    "brief_calm": "Poco viento",
    "brief_gusts": "Rachas fuertes",
    "brief_too_humid": "Demasiada humedad",
    "brief_humidity": "Humedad alta",
    "brief_near_dew": "Aire húmedo",
    "brief_low_sun": "Poco sol",
    "brief_dark": "Es de noche",
    "brief_dark_later": "De noche",
    "brief_too_early": "Aún es temprano",
    "brief_too_late": "Hoy ya es tarde",
    "brief_none": "Ningún momento adecuado en el pronóstico",
    "brief_none_uncertain": "Ningún momento hallado · Pronóstico parcial",
    "brief_this_hour": "{reason} a esta hora",
    "brief_at": "{reason} a las {time}",
    "brief_start_by": "Tiende a más tardar a las {time}",
    "brief_better_from": "Mejor desde las {time}",
    "brief_better_at": "Mejor a las {time}",
    "brief_better_day": "Mejor {day} a las {time}",
    "brief_good_from": "Favorable desde las {time}",
    "brief_good_at": "Favorable a las {time}",
    "brief_good_day": "{day} a las {time}",
    "brief_ok_from": "Aceptable desde las {time}",
    "brief_ok_at": "Aceptable a las {time}",
    "brief_ok_day": "Aceptable {day} a las {time}",
    "day_start_between": "Tiende entre las {first} y las {last}",
    "day_start_by": "Tiende a más tardar a las {last}",
    "day_start_at": "Tiende a las {last}",
    "day_dry": "Seco",
    "day_hardly_wet": "Bajo riesgo de lluvia",
    "day_not_ideal": "No es ideal: {reasons}",
    "day_unchecked": "{checks} sin comprobar",
    "day_range": "{start}–{end}",
    "day_until": "Hasta las {end}",
    "day_two": "{first} y {second}",
    "day_until_two": "{first} y luego {second}",
    "air_quality": "calidad del aire {category} ({scale})",
    "scale_european": "índice europeo",
    "scale_us": "índice de EE. UU.",
    "category_poor": "desfavorable",
    "category_very-poor": "muy desfavorable",
    "category_extremely-poor": "extremadamente desfavorable",
    "category_unhealthy": "dañina para la salud",
    "category_very-unhealthy": "muy dañina para la salud",
    "category_hazardous": "peligrosa",
    "check_air_quality": "la calidad del aire",
    "brief_check_air_quality": "calidad del aire",
    "brief_air_quality": "Mala calidad del aire",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "No hay ningún pronóstico del tiempo en uso, así que no se puede evaluar el "
        "tiempo para ir en moto."
    ),
    "start_favourable": (
        "Tiempo favorable para ir en moto ahora: la próxima hora cumple todos los "
        "criterios."
    ),
    "start_favourable_unchecked": (
        "Tiempo favorable para ir en moto ahora, hasta donde se ha podido comprobar: "
        "ninguna de las comprobaciones hechas para la próxima hora indica lo contrario."
    ),
    "start_less_favourable": "Tiempo menos favorable para ir en moto ahora: {reasons}.",
    "start_unfavourable": "Tiempo desfavorable para ir en moto ahora: {reasons}.",
    "start_unknown": (
        "No hay datos suficientes para evaluar el tiempo para ir en moto ahora: "
        "{reasons}."
    ),
    "current_differs": (
        "Esta hora por sí sola es {level}, pero un trayecto de una hora se prolonga "
        "hasta la siguiente."
    ),
    "wind_and_gusts": "Viento previsto de hasta {wind}, con rachas de hasta {gusts}.",
    "wind_only": "Viento previsto de hasta {wind}.",
    "gusts_unknown": "Las rachas se desconocen y pueden ser más fuertes.",
    "now_until": "desde ahora hasta las {time} (sal a más tardar a las {last})",
    "none": (
        "En el pronóstico, que llega hasta {day} a las {time}, no hay ningún momento "
        "adecuado de al menos una hora entre las {start} y las {end}."
    ),
    "none_uncertain": (
        "No se ha encontrado ningún momento adecuado de al menos una hora entre las "
        "{start} y las {end}, pero al pronóstico, que llega hasta {day} a las {time}, "
        "le faltan datos para descartarlo."
    ),
    "latest_start": (
        "Hora límite de salida para tener una hora de tiempo favorable: {time}."
    ),
    "too_wet": "{detail}",
    "frostbite": "sensación térmica de {value}, alto riesgo de congelación de la piel",
    "heat": "sensación térmica de {value}, calor para ir en moto",
    "cold_air": "aire a {value}, frío para ir en moto",
    "near_freezing": "aire cerca del punto de congelación o por debajo ({value})",
    "ice_possible": (
        "posible hielo (aire a {value} con precipitación prevista ahora o en las tres "
        "horas anteriores)"
    ),
    "rain_uncertain": "el tipo de tiempo es lluvia, pero apenas se prevé precipitación",
    "wind_gusts_unknown": (
        "viento de {value} con rachas desconocidas, que pueden ser más fuertes"
    ),
    "recent_rain": "precipitación prevista en las horas anteriores",
    "visibility": "visibilidad de {value}",
    "missing_forecast": "el pronóstico no cubre por completo la próxima hora",
    "check_visibility": "la visibilidad",
    "check_recent_rain": "la precipitación de las horas anteriores",
    "type_fog": "niebla",
    "type_mist": "neblina",
    "brief_good": "Bajo riesgo de lluvia",
    "brief_wind": "Viento fuerte",
    "brief_wind_gusts_unknown": "Rachas desconocidas",
    "brief_wind_up_to": "Viento {wind}",
    "brief_wind_only": "Viento {wind}, rachas desconocidas",
    "brief_gusts_up_to": "Rachas {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "day_time": "{day} a las {time}",
    "brief_start_by": "Salida límite: {time}",
    "brief_improves_from": "Mejora desde las {time}",
    "brief_improves_at": "Mejora a las {time}",
    "brief_improves_day": "Mejora {day} a las {time}",
    "brief_check_visibility": "visibilidad",
    "brief_check_recent_rain": "lluvia reciente",
    "brief_frostbite": "Frío extremo",
    "brief_heat": "Calor",
    "brief_cold_air": "Frío",
    "brief_near_freezing": "Cerca de la congelación",
    "brief_ice_possible": "Posible hielo",
    "brief_rain_uncertain": "Lluvia incierta",
    "brief_below_freezing": "Aire helado",
    "brief_recent_rain": "Lluvia reciente",
    "brief_visibility": "Poca visibilidad",
    "day_gusts": "Rachas de hasta {gusts}",
    "day_wind_only": "Viento de hasta {wind}, rachas desconocidas",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "No hay ningún pronóstico del tiempo en uso, así que no se pueden evaluar las "
        "condiciones exteriores para ventilar."
    ),
    "start_favourable": (
        "Las condiciones exteriores son favorables para ventilar a esta hora."
    ),
    "start_favourable_unchecked": (
        "Las condiciones exteriores son favorables para ventilar a esta hora, hasta "
        "donde se han podido comprobar."
    ),
    "start_less_favourable": (
        "Las condiciones exteriores son menos favorables para ventilar a esta hora: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Las condiciones exteriores son desfavorables para ventilar a esta hora: "
        "{reasons}."
    ),
    "start_unknown": (
        "No hay datos suficientes para evaluar las condiciones exteriores de esta "
        "hora: {reasons}."
    ),
    "best": "Mejores condiciones exteriores del pronóstico: {window}.",
    "earlier": "Momento favorable anterior: {window}.",
    "now_until": "desde ahora hasta las {time}",
    "none": (
        "En el pronóstico, que llega hasta {day} a las {time}, no hay ningún momento "
        "favorable entre las {start} y las {end}."
    ),
    "none_uncertain": (
        "No se ha encontrado ningún momento favorable entre las {start} y las {end}, "
        "pero al pronóstico, que llega hasta {day} a las {time}, le faltan datos para "
        "descartarlo."
    ),
    "none_later": (
        "En el pronóstico, que llega hasta {day} a las {time}, no hay ningún otro "
        "momento favorable más tarde entre las {start} y las {end}."
    ),
    "none_later_uncertain": (
        "No se ha encontrado ningún otro momento favorable más tarde entre las {start} "
        "y las {end}, pero al pronóstico, que llega hasta {day} a las {time}, le "
        "faltan datos para descartarlo."
    ),
    "missing_forecast": "el pronóstico no la cubre",
    "outdoors_only": (
        "Esto se refiere solo al aire exterior, no a si hace falta ventilar tus "
        "habitaciones."
    ),
    "pm25": "PM2.5 exterior de {value}",
    "cold_air": "{value} en el exterior, por debajo de tu mínimo de {minimum}",
    "minimum_raised": "{minimum}, elevado desde {configured} por tus valoraciones",
    "heat": "calor en el exterior ({value})",
    "name_pm25": "PM2.5 exterior",
    "check_precipitation": "la precipitación",
    "brief_good_air": "Buen aire exterior",
    "brief_good": "Buen aire exterior",
    "brief_dry": "Buen aire exterior",
    "brief_until": "Hasta las {time}",
    "brief_until_day": "Hasta {day} a las {time}",
    "brief_throughout": "Todo el pronóstico",
    "brief_good_day": "Favorable {day} a las {time}",
    "brief_pm25": "PM2.5 exterior {value}",
    "brief_cold_air": "{value}, bajo el mínimo de {minimum}",
    "brief_heat": "Calor, {value}",
    "brief_check_precipitation": "lluvia",
    "day_until": "hasta las {end}",
    "day_favourable": "Favorable {times}",
    "day_less_favourable": "Menos favorable {times}",
}

CREDITS: Catalogue = {
    "adapted": ", con adaptación de SkyLuma",
    "open_meteo": "Datos meteorológicos de Open-Meteo.com (CC BY 4.0)",
    "open_weather": (
        "Datos meteorológicos de OpenWeather, proporcionados a través de SkyLuma"
    ),
    "other": "Datos meteorológicos proporcionados a través de SkyLuma",
    "uv": "Índice UV de CAMS a través de Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Pronóstico de calidad del aire de CAMS a través de Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Pronóstico de calidad del aire, UV y polen de CAMS a través de Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Los niveles de polen son de SkyLuma, calculados a partir de la media diaria "
        "del pronóstico con las clases de MeteoSwiss: son una estimación de un modelo, "
        "no una medición ni un aviso oficial."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Ubicación",
)

"""SkyLuma in French."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Aérez brièvement : {indoor}, {outdoor} et {temperature}.",
    "do_not_ventilate": "Évitez d’aérer en raison {causes} : {facts}.",
    "no_action_needed": "Pas besoin d’aérer : {indoor}.",
    "no_recommendation": (
        "Pas de recommandation : {indoor}, mais les PM2.5 extérieures sont prévues à "
        "{value} μg/m³, entre le seuil d’air propre ({clean}) et le seuil d’air pollué "
        "({polluted})."
    ),
    "ventilate_humidity": (
        "Aérez brièvement : {humidity}, {moisture}, {outdoor} et {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Évitez d’aérer, car l’air extérieur est humide : {humidity} et {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Pas de recommandation : {humidity}, mais aérer ne la réduirait guère, car "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Pas de recommandation : {indoor}, mais aérer ferait entrer la chaleur, car "
        "{heat}.{moderate} Si possible, limitez la source de pollution, et utilisez "
        "une hotte aspirante ou un purificateur d’air si vous en avez un."
    ),
    "too_hot_for_humidity": (
        "Évitez d’aérer en raison de la chaleur dehors : {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, plus élevée que dans la pièce ({room} {unit})",
    "hotter_than_last": (
        "{outside}, et la pièce était à {room} {unit} lors du dernier relevé"
    ),
    "hot_room_unknown": (
        "{outside} (seuil atteint ou dépassé : {limit}) et la température actuelle de "
        "la pièce est inconnue"
    ),
    "outside_estimate": "la température extérieure est estimée à {value} {unit}",
    "outside_forecast": "la température extérieure est prévue à {value} {unit}",
    "and_moderate": (
        " Les PM2.5 extérieures sont prévues à {value} μg/m³, au-dessus du seuil d’air "
        "propre ({clean})."
    ),
    "insufficient_data": "Pas assez de données pour une recommandation : {problems}.",
    "and": " et ",
    "next_problem": " ; ",
    "indoor_pm25": "les PM2.5 intérieures sont à {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "les PM2.5 extérieures sont prévues à {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "la température extérieure est estimée à {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "la température extérieure est prévue à {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "l’humidité intérieure est de {value} % ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "l’humidité intérieure est de {value} % (la recommandation a commencé à "
        "{limit} et prend fin en dessous de {end})"
    ),
    "drier": (
        "l’air extérieur contient {value} g/m³ d’humidité en moins ({comparison} "
        "{limit})"
    ),
    "more_humid": (
        "l’air extérieur contient {value} g/m³ d’humidité en plus ({comparison} "
        "{limit})"
    ),
    "hardly_drier": (
        "l’air extérieur ne contient que {value} g/m³ d’humidité en moins "
        "({comparison} {limit})"
    ),
    "similar_moisture": "l’air extérieur contient à peu près autant d’humidité",
    "not_drier": "l’air extérieur ne contient pas moins d’humidité",
    "limit_raised": "{limit}, relevé à partir de {configured} selon vos avis",
    "at_or_above": "seuil atteint ou dépassé :",
    "at_or_below": "seuil maximal :",
    "below": "sous le seuil de",
    "at_least": "seuil minimal :",
    "cause_outdoor_pm25_high": "de la pollution de l’air extérieur",
    "cause_outdoor_temperature_too_low": "du froid dehors",
    "name_indoor_pm25": "les PM2.5 intérieures",
    "name_indoor_temperature": "la température intérieure",
    "name_indoor_humidity": "l’humidité intérieure",
    "name_outdoor_humidity": "l’humidité extérieure",
    "name_outdoor_pm25": "les PM2.5 extérieures",
    "name_outdoor_temperature": "la température extérieure",
    "unusable": "{status} pour {name}",
    "unusable_because": "{status} pour {name} ({why})",
    "status_missing": "données manquantes",
    "status_stale": "données obsolètes",
    "status_invalid": "données non valides",
    "why_not_configured": (
        "aucun capteur n’est sélectionné ; choisissez-en un avec « Configurer » sur la "
        "page de l’intégration"
    ),
    "why_entity_not_found": "le capteur sélectionné n’existe pas",
    "why_entity_removed": (
        "le capteur sélectionné a été supprimé ; choisissez-en un autre avec "
        "« Configurer »"
    ),
    "why_entity_disabled": (
        "le capteur sélectionné est désactivé ; activez-le ou choisissez-en un autre "
        "avec « Configurer »"
    ),
    "why_entity_replaced": (
        "le capteur sélectionné a été remplacé par une autre entité ; confirmez-la ou "
        "changez-la avec « Configurer »"
    ),
    "why_unavailable": "le capteur est indisponible",
    "why_unknown": "le capteur n’a pas encore de valeur",
    "why_no_data": "SkyLuma ne les a pas fournies",
    "why_value_not_reported": "SkyLuma n’indique aucune valeur",
    "why_period_not_covered": "la prévision ne couvre pas l’heure actuelle",
    "why_not_numeric": "la valeur n’est pas un nombre",
    "why_unsupported_unit": "l’unité n’est pas prise en charge",
    "why_out_of_range": "la valeur n’est pas plausible",
    "why_future_timestamp": "la valeur est datée dans le futur",
    "why_too_old": "la dernière valeur est trop ancienne",
    "moisture_less": (
        " L’air extérieur contient moins d’humidité que l’air intérieur ({outdoor} "
        "contre {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " L’air extérieur ne contient pas moins d’humidité que l’air intérieur "
        "({outdoor} contre {indoor} g/m³)."
    ),
    "pm25_not_measured": " Les PM2.5 intérieures ne sont pas mesurées.",
    "humidity_not_checked": " L’humidité intérieure n’a pas été vérifiée : {problems}.",
    "room_not_checked": (
        " Impossible de vérifier si la pièce est nettement plus fraîche que l’air "
        "chaud du dehors : {problem}."
    ),
    "drier_but_cold": (
        " L’humidité intérieure est élevée et l’air extérieur contient moins "
        "d’humidité, mais il fait plus froid dehors que votre minimum."
    ),
    "brief_ventilate": "PM2.5 intérieures élevées · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 intérieures faibles · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 extérieures · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 extérieures élevées · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Trop froid dehors · {temperature}",
    "brief_room_unchecked": "Intérieur : PM2.5 {indoor} μg/m³ · Temp. inconnue",
    "brief_too_hot_for_pm25": "PM2.5 intérieures {indoor} μg/m³ · Chaud dehors",
    "brief_outdoor_temperature_too_high": "Trop chaud dehors · {temperature}",
    "brief_ventilate_humidity": "Humidité intérieure élevée · {humidity} %",
    "brief_continuing": "Humidité intérieure encore élevée · {humidity} %",
    "brief_outdoor_air_more_humid": "Air plus humide dehors que dedans",
    "brief_outdoor_air_not_drier": "Air intérieur humide · Dehors guère plus sec",
    "brief_humidity_acceptable": "Humidité intérieure non élevée · {humidity} %",
    "brief_humidity_not_checked": "PM2.5 intérieures faibles · Humidité non vérifiée",
    "brief_both": "PM2.5 extérieures élevées · Trop froid",
    "brief_more": "{problem} · Autres problèmes : {count}",
    "brief_missing": "Pas de données pour {name}",
    "brief_stale": "Données obsolètes pour {name}",
    "brief_invalid": "Données non valides pour {name}",
    "brief_not_configured": "Pas de capteur pour {name}",
    "brief_entity_not_found": "Capteur introuvable pour {name}",
    "brief_entity_removed": "Capteur supprimé pour {name}",
    "brief_entity_disabled": "Capteur désactivé pour {name}",
    "brief_entity_replaced": "Capteur remplacé pour {name}",
    "brief_name_outdoor_temperature": "la température extérieure",
    "brief_name_indoor_temperature": "la température intérieure",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo ne les a pas fournies",
    "why_value_not_reported": "Open-Meteo n’indique aucune valeur",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Aucune prévision météo n’est disponible ; on ne peut donc pas juger si le "
        "linge peut sécher dehors."
    ),
    "start_favourable": (
        "Conditions favorables pour étendre le linge dehors maintenant : les {hours} "
        "prochaines heures satisfont à tous les critères."
    ),
    "start_favourable_unchecked": (
        "Conditions favorables pour étendre le linge dehors maintenant, pour autant "
        "qu’on ait pu le vérifier : aucune des vérifications faites pour les {hours} "
        "prochaines heures ne s’y oppose."
    ),
    "start_less_favourable": (
        "Conditions moins favorables pour étendre le linge dehors maintenant : "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Conditions défavorables pour étendre le linge dehors maintenant : {reasons}."
    ),
    "start_unknown": (
        "Pas assez de données pour juger si le linge peut être étendu dehors "
        "maintenant : {reasons}."
    ),
    "current_differs": (
        "Prise seule, cette heure est {level}, mais le linge a besoin de {hours} "
        "heures convenables d’affilée."
    ),
    "best": "Meilleur créneau de la prévision : {window}, {level}.",
    "best_because": "Meilleur créneau de la prévision : {window}, {level} ({reasons}).",
    "first_favourable": "Premier créneau favorable : {window}.",
    "earlier": "Plus tôt : {window}, {level}.",
    "earlier_because": "Plus tôt : {window}, {level} ({reasons}).",
    "none": (
        "Aucun créneau d’au moins {hours} heures entre {start} et {end} ne convient "
        "dans la prévision, qui s’arrête {day} à {time}."
    ),
    "none_uncertain": (
        "Aucun créneau d’au moins {hours} heures entre {start} et {end} n’a été "
        "trouvé, mais la prévision, qui s’arrête {day} à {time}, ne contient pas assez "
        "de données pour l’exclure."
    ),
    "limits": "Principaux obstacles : {reasons}.",
    "not_checked": "Non vérifié : {checks}.",
    "later": "{reason}, à partir de {time}",
    "next_reason": " ; ",
    "and": " et ",
    "now_until": "de maintenant à {time} (à étendre au plus tard à {last})",
    "now_until_day": "de maintenant jusqu’à {day} à {time}",
    "range": "{day} de {start} à {end}",
    "today": "aujourd’hui",
    "tomorrow": "demain",
    "weekdays": "lundi,mardi,mercredi,jeudi,vendredi,samedi,dimanche",
    "level_favourable": "favorable",
    "level_less_favourable": "moins favorable",
    "level_unfavourable": "défavorable",
    "level_unknown": "non évaluée",
    "condition": "{condition} en prévision",
    "freezing_air": "air à {value}, le linge gèlerait",
    "cold_air": "air à {value}, le linge sèche lentement",
    "too_wet": "le linge risque d’être mouillé ({detail})",
    "rain_chance": "{chance} % de probabilité de précipitations",
    "rain_amount": "jusqu’à {amount} d’eau par heure",
    "rain_trace": "moins de {amount} d’eau par heure",
    "less_than": "<{amount}",
    "wind": "vent de {value}",
    "calm": "peu de vent ({value})",
    "gusts": "rafales de {value}",
    "humidity": "humidité de {value} %",
    "near_dew": "air à seulement {value} du point de rosée",
    "low_sun": "peu d’ensoleillement ({value} W/m²)",
    "dark": "obscurité",
    "outside_suggested_hours": "hors de la plage de {start} à {end}",
    "missing": "données manquantes ({name})",
    "missing_forecast": (
        "la prévision ne couvre pas la totalité des {hours} prochaines heures"
    ),
    "name_temperature": "température",
    "name_precipitation": "précipitations",
    "name_wind": "vent",
    "name_humidity": "humidité",
    "check_condition": "le type de temps",
    "check_gusts": "les rafales",
    "check_dew_point": "le point de rosée",
    "check_solar_radiation": "l’ensoleillement",
    "check_daylight": "la lumière du jour",
    "type_thunderstorm": "orage",
    "type_thunderstorm_hail": "orage avec grêle",
    "type_freezing_rain": "pluie verglaçante",
    "type_freezing_drizzle": "bruine verglaçante",
    "type_snow": "neige",
    "type_snow_showers": "averses de neige",
    "type_sleet": "pluie et neige mêlées",
    "type_tornado": "tornade",
    "type_ash": "cendres volcaniques",
    "type_squall": "bourrasques",
    "type_smoke": "fumée",
    "type_dust": "poussière ou sable",
    "brief": "{reason} · {detail}",
    "brief_dry": "Temps sec",
    "brief_good": "Favorable",
    "brief_hours": "{verdict} pendant {hours} h",
    "brief_unchecked": "{verdict} · {check}",
    "brief_unchecked_several": "{verdict} · {count} points non vérifiés",
    "brief_check_condition": "type de temps inconnu",
    "brief_check_gusts": "rafales inconnues",
    "brief_check_dew_point": "point de rosée inconnu",
    "brief_check_solar_radiation": "ensoleillement inconnu",
    "brief_check_daylight": "lumière du jour inconnue",
    "brief_no_forecast": "Pas de prévision actuelle",
    "brief_missing": "Pas de données : {name}",
    "brief_missing_several": "Prévision incomplète",
    "brief_name_precipitation": "pluie",
    "brief_thunderstorm": "Orage",
    "brief_rain": "Pluie",
    "brief_rain_risk": "Risque de pluie",
    "brief_freezing_air": "Gel",
    "brief_cold_air": "Air frais",
    "brief_wind": "Vent fort",
    "brief_calm": "Peu de vent",
    "brief_gusts": "Fortes rafales",
    "brief_too_humid": "Trop humide",
    "brief_humidity": "Humide",
    "brief_near_dew": "Rosée possible",
    "brief_low_sun": "Peu de soleil",
    "brief_dark": "Il fait nuit",
    "brief_dark_later": "Obscurité",
    "brief_too_early": "Trop tôt",
    "brief_too_late": "Trop tard aujourd’hui",
    "brief_none": "Aucun créneau convenable prévu",
    "brief_none_uncertain": "Aucun créneau trouvé · Prévision incomplète",
    "brief_this_hour": "{reason} cette heure-ci",
    "brief_at": "{reason} à {time}",
    "brief_start_by": "À étendre au plus tard à {time}",
    "brief_better_from": "Mieux dès {time}",
    "brief_better_at": "Mieux à {time}",
    "brief_better_day": "Mieux {day} à {time}",
    "brief_good_from": "Favorable dès {time}",
    "brief_good_at": "Favorable à {time}",
    "brief_good_day": "{day} à {time}",
    "brief_ok_from": "Correct dès {time}",
    "brief_ok_at": "Correct à {time}",
    "brief_ok_day": "Correct {day} à {time}",
    "day_start_between": "À étendre entre {first} et {last}",
    "day_start_by": "À étendre au plus tard à {last}",
    "day_start_at": "À étendre à {last}",
    "day_dry": "Temps sec",
    "day_hardly_wet": "Faible risque de pluie",
    "day_not_ideal": "Pas idéal : {reasons}",
    "day_unchecked": "{checks}",
    "day_range": "{start}–{end}",
    "day_until": "Jusqu’à {end}",
    "day_two": "{first} et {second}",
    "day_until_two": "{first}, puis {second}",
    "air_quality": "qualité de l’air {category} ({scale})",
    "scale_european": "indice européen",
    "scale_us": "indice américain",
    "category_poor": "mauvaise",
    "category_very-poor": "très mauvaise",
    "category_extremely-poor": "extrêmement mauvaise",
    "category_unhealthy": "mauvaise pour la santé",
    "category_very-unhealthy": "très mauvaise pour la santé",
    "category_hazardous": "dangereuse",
    "check_air_quality": "la qualité de l’air",
    "brief_check_air_quality": "qualité de l’air inconnue",
    "brief_air_quality": "Mauvaise qualité de l’air",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Aucune prévision météo n’est disponible ; on ne peut donc pas juger si la "
        "météo se prête à la moto."
    ),
    "start_favourable": (
        "Météo favorable à la moto maintenant : la prochaine heure satisfait à tous "
        "les critères."
    ),
    "start_favourable_unchecked": (
        "Météo favorable à la moto maintenant, pour autant qu’on ait pu le vérifier : "
        "aucune des vérifications faites pour la prochaine heure ne s’y oppose."
    ),
    "start_less_favourable": "Météo moins favorable à la moto maintenant : {reasons}.",
    "start_unfavourable": "Météo défavorable à la moto maintenant : {reasons}.",
    "start_unknown": (
        "Pas assez de données pour juger si la météo se prête à la moto maintenant : "
        "{reasons}."
    ),
    "current_differs": (
        "Prise seule, cette heure est {level}, mais une sortie d’une heure se prolonge "
        "dans la suivante."
    ),
    "wind_and_gusts": "Vent prévu jusqu’à {wind}, rafales jusqu’à {gusts}.",
    "wind_only": "Vent prévu jusqu’à {wind}.",
    "gusts_unknown": "Les rafales sont inconnues et peuvent être plus fortes.",
    "none": (
        "Aucun créneau d’au moins une heure entre {start} et {end} ne convient dans la "
        "prévision, qui s’arrête {day} à {time}."
    ),
    "none_uncertain": (
        "Aucun créneau d’au moins une heure entre {start} et {end} n’a été trouvé, "
        "mais la prévision, qui s’arrête {day} à {time}, ne contient pas assez de "
        "données pour l’exclure."
    ),
    "latest_start": "Départ au plus tard pour une heure de météo favorable : {time}.",
    "too_wet": "{detail}",
    "frostbite": "ressenti de {value}, risque élevé de gelures",
    "heat": "ressenti de {value}, chaud pour rouler à moto",
    "cold_air": "air à {value}, froid pour rouler à moto",
    "near_freezing": "température proche du point de gel ou en dessous ({value})",
    "ice_possible": (
        "verglas possible, l’air étant à {value} avec des précipitations prévues "
        "maintenant ou dans les trois heures précédentes"
    ),
    "rain_uncertain": "temps de pluie prévu, mais presque sans précipitations",
    "wind_gusts_unknown": (
        "vent de {value} avec des rafales inconnues, qui peuvent être plus fortes"
    ),
    "recent_rain": "précipitations prévues pour les heures précédentes",
    "visibility": "visibilité de {value}",
    "missing_forecast": "la prévision ne couvre pas la totalité de la prochaine heure",
    "check_visibility": "la visibilité",
    "check_recent_rain": "les précipitations des heures précédentes",
    "type_fog": "brouillard",
    "type_mist": "brume",
    "brief_good": "Faible risque de pluie",
    "brief_wind": "Vent fort",
    "brief_wind_gusts_unknown": "Rafales inconnues",
    "brief_wind_up_to": "Vent {wind}",
    "brief_wind_only": "Vent {wind}, rafales inconnues",
    "brief_gusts_up_to": "Rafales {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Amélioration dès {time}",
    "brief_improves_at": "Amélioration à {time}",
    "brief_improves_day": "Amélioration {day} à {time}",
    "brief_check_visibility": "visibilité inconnue",
    "brief_check_recent_rain": "pluie récente non vérifiée",
    "brief_frostbite": "Froid extrême",
    "brief_heat": "Chaud",
    "brief_cold_air": "Froid",
    "brief_near_freezing": "Proche du gel",
    "brief_ice_possible": "Verglas possible",
    "brief_rain_uncertain": "Pluie incertaine",
    "brief_below_freezing": "Gel",
    "brief_recent_rain": "Pluie récente",
    "brief_visibility": "Mauvaise visibilité",
    "day_gusts": "Rafales jusqu’à {gusts}",
    "day_wind_only": "Vent jusqu’à {wind}, rafales inconnues",
    "now_until": "de maintenant à {time} (départ au plus tard à {last})",
    "day_time": "{day} à {time}",
    "brief_start_by": "Départ au plus tard : {time}",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Aucune prévision météo n’est disponible ; on ne peut donc pas juger si les "
        "conditions extérieures sont favorables à l’aération."
    ),
    "start_favourable": (
        "Cette heure-ci, les conditions extérieures sont favorables à l’aération."
    ),
    "start_favourable_unchecked": (
        "Cette heure-ci, les conditions extérieures sont favorables à l’aération, "
        "pour autant qu’on ait pu le vérifier."
    ),
    "start_less_favourable": (
        "Cette heure-ci, les conditions extérieures sont moins favorables à "
        "l’aération : {reasons}."
    ),
    "start_unfavourable": (
        "Cette heure-ci, les conditions extérieures sont défavorables à l’aération : "
        "{reasons}."
    ),
    "start_unknown": (
        "Pas assez de données pour juger les conditions extérieures de cette heure : "
        "{reasons}."
    ),
    "best": "Meilleures conditions extérieures de la prévision : {window}.",
    "earlier": "Créneau favorable plus tôt : {window}.",
    "now_until": "de maintenant à {time}",
    "none": (
        "Aucun créneau favorable entre {start} et {end} dans la prévision, qui "
        "s’arrête {day} à {time}."
    ),
    "none_uncertain": (
        "Aucun créneau favorable entre {start} et {end} n’a été trouvé, mais la "
        "prévision, qui s’arrête {day} à {time}, ne contient pas assez de données pour "
        "l’exclure."
    ),
    "none_later": (
        "Aucun autre créneau favorable plus tard entre {start} et {end} dans la "
        "prévision, qui s’arrête {day} à {time}."
    ),
    "none_later_uncertain": (
        "Aucun autre créneau favorable plus tard entre {start} et {end} n’a été "
        "trouvé, mais la prévision, qui s’arrête {day} à {time}, ne contient pas assez "
        "de données pour l’exclure."
    ),
    "missing_forecast": "la prévision ne la couvre pas",
    "outdoors_only": (
        "Cela concerne uniquement l’air extérieur et ne dit pas si vos pièces ont "
        "besoin d’être aérées."
    ),
    "pm25": "PM2.5 extérieures à {value}",
    "cold_air": "{value} dehors, sous votre minimum de {minimum}",
    "minimum_raised": "{minimum}, relevé à partir de {configured} selon vos avis",
    "heat": "{value} dehors, il fait chaud",
    "name_pm25": "PM2.5 extérieures",
    "check_precipitation": "les précipitations",
    "brief_good_air": "Bon air extérieur",
    "brief_good": "Bon air extérieur",
    "brief_dry": "Bon air extérieur",
    "brief_until": "Jusqu’à {time}",
    "brief_until_day": "Jusqu’à {day} à {time}",
    "brief_throughout": "Toute la période prévue",
    "brief_good_day": "Favorable {day} à {time}",
    "brief_pm25": "PM2.5 extérieures {value}",
    "brief_cold_air": "{value}, sous le minimum de {minimum}",
    "brief_heat": "Chaud, {value}",
    "brief_check_precipitation": "pluie non vérifiée",
    "day_until": "jusqu’à {end}",
    "day_favourable": "Favorable {times}",
    "day_less_favourable": "Moins favorable {times}",
}

CREDITS: Catalogue = {
    "adapted": ", avec adaptation par SkyLuma",
    "open_meteo": "Données météo fournies par Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Données météo fournies par OpenWeather, via SkyLuma",
    "other": "Données météo fournies via SkyLuma",
    "uv": "Indice UV de CAMS via Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Prévision de qualité de l’air de CAMS via Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Prévision de qualité de l’air, d’UV et de pollen de CAMS via Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Les niveaux de pollen sont calculés par SkyLuma à partir de la moyenne "
        "journalière de la prévision, avec les classes de MeteoSwiss : il s’agit d’une "
        "estimation de modèle, pas d’une mesure ni d’une alerte officielle."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Lieu",
)

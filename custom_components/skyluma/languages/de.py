"""SkyLuma in German."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Kurz lüften, denn {indoor}, {outdoor} und {temperature}.",
    "do_not_ventilate": "Lüften ist wegen {causes} nicht ratsam – {facts}.",
    "no_action_needed": "Lüften ist nicht nötig, denn {indoor}.",
    "no_recommendation": (
        "Keine Empfehlung – {indoor}, aber für draußen werden {value} μg/m³ PM2.5 "
        "vorhergesagt. Das liegt zwischen dem Grenzwert für saubere Luft ({clean}) "
        "und dem Grenzwert für belastete Luft ({polluted})."
    ),
    "ventilate_humidity": (
        "Kurz lüften, denn {humidity}, {moisture}, {outdoor} und {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Lüften ist wegen der feuchten Außenluft nicht ratsam – {humidity} und "
        "{moisture}."
    ),
    "outdoor_air_not_drier": (
        "Keine Empfehlung – {humidity}, aber Lüften würde sie kaum senken, denn "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Keine Empfehlung – {indoor}, aber beim Lüften käme Hitze herein, denn "
        "{heat}.{moderate} Verringere möglichst die Quelle und nutze eine "
        "Dunstabzugshaube oder einen Luftreiniger, falls vorhanden."
    ),
    "too_hot_for_humidity": (
        "Lüften ist wegen der Hitze draußen nicht ratsam – {heat}. {humidity}."
    ),
    "hotter_than_room": (
        "{outside} und liegt damit über der Raumtemperatur von {room} {unit}"
    ),
    "hotter_than_last": (
        "{outside}, und bei der letzten Meldung lag die Raumtemperatur bei "
        "{room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (Grenzwert: ab {limit}), und die aktuelle Raumtemperatur ist "
        "nicht bekannt"
    ),
    "outside_estimate": "die Außentemperatur wird auf {value} {unit} geschätzt",
    "outside_forecast": "die Außentemperatur wird mit {value} {unit} vorhergesagt",
    "and_moderate": (
        " Der für draußen vorhergesagte PM2.5-Wert von {value} μg/m³ liegt über dem "
        "Grenzwert für saubere Luft ({clean})."
    ),
    "insufficient_data": "Zu wenig Daten für eine Empfehlung: {problems}.",
    "and": " und ",
    "next_problem": "; ",
    "indoor_pm25": "PM2.5 liegt innen bei {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "für draußen werden {value} μg/m³ PM2.5 vorhergesagt ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "die Außentemperatur wird auf {value} {unit} geschätzt ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "die Außentemperatur wird mit {value} {unit} vorhergesagt ({comparison} "
        "{limit})"
    ),
    "indoor_humidity": (
        "die Luftfeuchtigkeit innen liegt bei {value} % ({comparison} {limit})"
    ),
    "indoor_humidity_continuing": (
        "die Luftfeuchtigkeit innen liegt bei {value} % (die Empfehlung begann bei "
        "{limit} und endet unter {end})"
    ),
    "drier": (
        "die Außenluft enthält {value} g/m³ weniger Feuchtigkeit ({comparison} {limit})"
    ),
    "more_humid": (
        "die Außenluft enthält {value} g/m³ mehr Feuchtigkeit ({comparison} {limit})"
    ),
    "hardly_drier": (
        "die Außenluft enthält nur {value} g/m³ weniger Feuchtigkeit ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "die Außenluft enthält etwa gleich viel Feuchtigkeit",
    "not_drier": "die Außenluft enthält nicht weniger Feuchtigkeit",
    "limit_raised": "{limit}, von {configured} durch dein Feedback angehoben",
    "at_or_above": "Grenzwert: ab",
    "at_or_below": "Grenzwert: höchstens",
    "below": "unter dem Grenzwert von",
    "at_least": "Grenzwert: mindestens",
    "cause_outdoor_pm25_high": "der Luftverschmutzung draußen",
    "cause_outdoor_temperature_too_low": "der niedrigen Außentemperatur",
    "name_indoor_pm25": "PM2.5 innen",
    "name_indoor_temperature": "Innentemperatur",
    "name_indoor_humidity": "Luftfeuchtigkeit innen",
    "name_outdoor_humidity": "Luftfeuchtigkeit außen",
    "name_outdoor_pm25": "PM2.5 außen",
    "name_outdoor_temperature": "Außentemperatur",
    "unusable": "{name} {status}",
    "unusable_because": "{name} {status} ({why})",
    "status_missing": "fehlt",
    "status_stale": "ist veraltet",
    "status_invalid": "ist ungültig",
    "why_not_configured": (
        "kein Sensor ausgewählt; wähle einen unter „Konfigurieren“ auf der Seite "
        "der Integration"
    ),
    "why_entity_not_found": "der ausgewählte Sensor existiert nicht",
    "why_entity_removed": (
        "der ausgewählte Sensor wurde entfernt; wähle unter „Konfigurieren“ einen "
        "anderen"
    ),
    "why_entity_disabled": (
        "der ausgewählte Sensor ist deaktiviert; aktiviere ihn oder wähle unter "
        "„Konfigurieren“ einen anderen"
    ),
    "why_entity_replaced": (
        "der ausgewählte Sensor wurde durch eine andere Entität ersetzt; bestätige "
        "oder ändere sie unter „Konfigurieren“"
    ),
    "why_unavailable": "der Sensor ist nicht verfügbar",
    "why_unknown": "der Sensor hat noch keinen Wert",
    "why_no_data": "von SkyLuma nicht geliefert",
    "why_value_not_reported": "SkyLuma meldet keinen Wert",
    "why_period_not_covered": ("die Vorhersage deckt den aktuellen Zeitpunkt nicht ab"),
    "why_not_numeric": "der Wert ist keine Zahl",
    "why_unsupported_unit": "die Einheit wird nicht unterstützt",
    "why_out_of_range": "der Wert ist unplausibel",
    "why_future_timestamp": "der Zeitpunkt liegt in der Zukunft",
    "why_too_old": "der letzte Wert ist zu alt",
    "moisture_less": (
        " Die Außenluft enthält weniger Feuchtigkeit als die Innenluft ({outdoor} "
        "gegenüber {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Die Außenluft enthält nicht weniger Feuchtigkeit als die Innenluft "
        "({outdoor} gegenüber {indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 wird innen nicht gemessen.",
    "humidity_not_checked": (
        " Die Luftfeuchtigkeit innen wurde nicht geprüft: {problems}."
    ),
    "room_not_checked": (
        " Ob der Raum deutlich kühler ist als die Hitze draußen, ließ sich nicht "
        "prüfen: {problem}."
    ),
    "drier_but_cold": (
        " Die Luftfeuchtigkeit innen ist hoch und die Außenluft enthält weniger "
        "Feuchtigkeit, aber draußen ist es kälter als dein Minimum."
    ),
    "brief_ventilate": "PM2.5 innen hoch · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 innen niedrig · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 außen · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 außen hoch · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Draußen zu kalt · {temperature}",
    "brief_room_unchecked": "Innen: PM2.5 {indoor} μg/m³ · Temp. unbekannt",
    "brief_too_hot_for_pm25": "PM2.5 innen {indoor} μg/m³ · Draußen heiß",
    "brief_outdoor_temperature_too_high": "Draußen zu heiß · {temperature}",
    "brief_ventilate_humidity": "Luftfeuchtigkeit innen hoch · {humidity} %",
    "brief_continuing": "Luftfeuchtigkeit innen noch erhöht · {humidity} %",
    "brief_outdoor_air_more_humid": "Draußen feuchter als drinnen",
    "brief_outdoor_air_not_drier": "Innen feucht · Außen nicht deutlich trockener",
    "brief_humidity_acceptable": "Luftfeuchtigkeit innen nicht hoch · {humidity} %",
    "brief_humidity_not_checked": "PM2.5 innen niedrig · Feuchte nicht geprüft",
    "brief_both": "PM2.5 außen hoch · Zu kalt",
    "brief_more": "{problem} · Dazu noch {count}",
    "brief_missing": "Keine Daten: {name}",
    "brief_stale": "Veraltete Daten: {name}",
    "brief_invalid": "Ungültige Daten: {name}",
    "brief_not_configured": "Kein Sensor: {name}",
    "brief_entity_not_found": "Sensor nicht gefunden: {name}",
    "brief_entity_removed": "Sensor entfernt: {name}",
    "brief_entity_disabled": "Sensor deaktiviert: {name}",
    "brief_entity_replaced": "Sensor ersetzt: {name}",
    "brief_name_outdoor_temperature": "Außentemperatur",
    "brief_name_indoor_temperature": "Innentemperatur",
}

DIRECT: Catalogue = {
    "why_no_data": "von Open-Meteo nicht geliefert",
    "why_value_not_reported": "Open-Meteo meldet keinen Wert",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    # The nouns a reason begins with.
    "capital_inside": (
        "Böen,Dunst,Eisbildung,Frost,Gewitter,Nebel,PM2.5,Rauch,Regen,Regenrisiko,"
        "Schnee,Schneeregen,Schneeschauer,Staub,Sturmböen,Tornado,Vulkanasche,Wind"
    ),
    "no_forecast": (
        "Es liegt keine nutzbare Wettervorhersage vor, daher lässt sich das "
        "Wäschetrocknen draußen nicht beurteilen."
    ),
    "start_favourable": (
        "Es ist jetzt günstig, Wäsche draußen aufzuhängen: In den nächsten {hours} "
        "Stunden sind alle Kriterien erfüllt."
    ),
    "start_favourable_unchecked": (
        "Soweit prüfbar, ist es jetzt günstig, Wäsche draußen aufzuhängen: Keine der "
        "Prüfungen für die nächsten {hours} Stunden spricht dagegen."
    ),
    "start_less_favourable": (
        "Es ist jetzt weniger günstig, Wäsche draußen aufzuhängen: {reasons}."
    ),
    "start_unfavourable": (
        "Es ist jetzt ungünstig, Wäsche draußen aufzuhängen: {reasons}."
    ),
    "start_unknown": (
        "Zu wenig Daten, um das Wäschetrocknen draußen jetzt zu beurteilen: {reasons}."
    ),
    "current_differs": (
        "Diese Stunde allein ist {level}, aber Wäsche braucht {hours} geeignete "
        "Stunden am Stück."
    ),
    "best": "Beste Zeit in der Vorhersage: {window}, {level}.",
    "best_because": "Beste Zeit in der Vorhersage: {window}, {level} ({reasons}).",
    "first_favourable": "Erste günstige Zeit: {window}.",
    "earlier": "Schon früher: {window}, {level}.",
    "earlier_because": "Schon früher: {window}, {level} ({reasons}).",
    "none": (
        "In der Vorhersage, die {day} um {time} Uhr endet, gibt es zwischen {start} "
        "und {end} Uhr keine geeignete Zeit von mindestens {hours} Stunden."
    ),
    "none_uncertain": (
        "Zwischen {start} und {end} Uhr wurde keine geeignete Zeit von mindestens "
        "{hours} Stunden gefunden. In der Vorhersage, die {day} um {time} Uhr endet, "
        "fehlen aber Daten, um eine solche Zeit auszuschließen."
    ),
    "limits": "Haupthindernisse: {reasons}.",
    "not_checked": "Nicht geprüft: {checks}.",
    "later": "{reason}, ab {time} Uhr",
    "next_reason": "; ",
    "and": " und ",
    "now_until": "jetzt bis {time} Uhr (bis spätestens {last} Uhr aufhängen)",
    "now_until_day": "jetzt bis {day} um {time} Uhr",
    "range": "{day} von {start} bis {end} Uhr",
    "today": "heute",
    "tomorrow": "morgen",
    "weekdays": "Montag,Dienstag,Mittwoch,Donnerstag,Freitag,Samstag,Sonntag",
    "level_favourable": "günstig",
    "level_less_favourable": "weniger günstig",
    "level_unfavourable": "ungünstig",
    "level_unknown": "nicht beurteilt",
    "condition": "{condition} vorhergesagt",
    "freezing_air": "Lufttemperatur {value}, die Wäsche würde gefrieren",
    "cold_air": "Lufttemperatur {value}, die Wäsche trocknet langsam",
    "too_wet": "zu nass ({detail})",
    "rain_chance": "{chance} % Niederschlagswahrscheinlichkeit",
    "rain_amount": "bis zu {amount} pro Stunde",
    "rain_trace": "weniger als {amount} pro Stunde",
    "less_than": "<{amount}",
    "wind": "Wind {value}",
    "calm": "wenig Wind ({value})",
    "gusts": "Böen {value}",
    "humidity": "Luftfeuchtigkeit {value} %",
    "near_dew": "Lufttemperatur nur {value} über dem Taupunkt",
    "low_sun": "wenig Sonnenschein ({value} W/m²)",
    "dark": "Dunkelheit",
    "outside_suggested_hours": "außerhalb der Zeit von {start} bis {end} Uhr",
    "missing": "Daten zu {name} fehlen",
    "missing_forecast": "unvollständige Vorhersage für die nächsten {hours} Stunden",
    "name_temperature": "Temperatur",
    "name_precipitation": "Niederschlag",
    "name_wind": "Wind",
    "name_humidity": "Luftfeuchtigkeit",
    "check_condition": "Wetterlage",
    "check_gusts": "Böen",
    "check_dew_point": "Taupunkt",
    "check_solar_radiation": "Sonnenschein",
    "check_daylight": "Tageslicht",
    "type_thunderstorm": "Gewitter",
    "type_thunderstorm_hail": "Gewitter mit Hagel",
    "type_freezing_rain": "gefrierender Regen",
    "type_freezing_drizzle": "gefrierender Nieselregen",
    "type_snow": "Schnee",
    "type_snow_showers": "Schneeschauer",
    "type_sleet": "Schneeregen",
    "type_tornado": "Tornado",
    "type_ash": "Vulkanasche",
    "type_squall": "Sturmböen",
    "type_smoke": "Rauch",
    "type_dust": "Staub oder Sand",
    "brief": "{reason} · {detail}",
    "brief_dry": "Trocken",
    "brief_good": "Gut",
    "brief_hours": "{verdict} für {hours} Stunden",
    "brief_unchecked": "{verdict}, {check} ungeprüft",
    "brief_unchecked_several": "{verdict}, {count} Angaben ungeprüft",
    "brief_check_condition": "Wetterlage",
    "brief_check_gusts": "Böen",
    "brief_check_dew_point": "Taupunkt",
    "brief_check_solar_radiation": "Sonne",
    "brief_check_daylight": "Tageslicht",
    "brief_no_forecast": "Keine aktuelle Vorhersage",
    "brief_missing": "{name}: keine Daten",
    "brief_missing_several": "Vorhersage unvollständig",
    "brief_name_precipitation": "Regen",
    "brief_thunderstorm": "Gewitter",
    "brief_rain": "Regen",
    "brief_rain_risk": "Regenrisiko",
    "brief_freezing_air": "Frost",
    "brief_cold_air": "Kühle Luft",
    "brief_wind": "Starker Wind",
    "brief_calm": "Wenig Wind",
    "brief_gusts": "Starke Böen",
    "brief_too_humid": "Zu feucht",
    "brief_humidity": "Feucht",
    "brief_near_dew": "Nahe am Taupunkt",
    "brief_low_sun": "Wenig Sonne",
    "brief_dark": "Draußen dunkel",
    "brief_dark_later": "Dunkel",
    "brief_too_early": "Zu früh",
    "brief_too_late": "Heute zu spät",
    "brief_none": "Keine geeignete Zeit in der Vorhersage",
    "brief_none_uncertain": "Nichts gefunden · Vorhersage unvollständig",
    "brief_this_hour": "{reason} diese Stunde",
    "brief_at": "{reason} um {time}",
    "brief_start_by": "Bis spätestens {time} aufhängen",
    "brief_better_from": "Besser ab {time}",
    "brief_better_at": "Besser um {time}",
    "brief_better_day": "Besser {day} {time}",
    "brief_good_from": "Günstig ab {time}",
    "brief_good_at": "Günstig um {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "OK ab {time}",
    "brief_ok_at": "OK um {time}",
    "brief_ok_day": "OK {day} {time}",
    "day_start_between": "Zwischen {first} und {last} aufhängen",
    "day_start_by": "Bis spätestens {last} aufhängen",
    "day_start_at": "Um {last} aufhängen",
    "day_dry": "Trocken",
    "day_hardly_wet": "Geringes Regenrisiko",
    "day_not_ideal": "Nicht ideal: {reasons}",
    "day_unchecked": "{checks} ungeprüft",
    "day_range": "{start}–{end}",
    "day_until": "Bis {end}",
    "day_two": "{first} und {second}",
    "day_until_two": "{first}, dann {second}",
    "air_quality": "Luftqualität {category} ({scale})",
    "scale_european": "europäischer Index",
    "scale_us": "US-Index",
    "category_poor": "schlecht",
    "category_very-poor": "sehr schlecht",
    "category_extremely-poor": "extrem schlecht",
    "category_unhealthy": "ungesund",
    "category_very-unhealthy": "sehr ungesund",
    "category_hazardous": "gefährlich",
    "check_air_quality": "Luftqualität",
    "brief_check_air_quality": "Luftqualität",
    "brief_air_quality": "Schlechte Luftqualität",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Es liegt keine nutzbare Wettervorhersage vor, daher lässt sich das Wetter "
        "zum Motorradfahren nicht beurteilen."
    ),
    "start_favourable": (
        "Das Wetter ist jetzt günstig zum Motorradfahren: In der nächsten Stunde "
        "sind alle Kriterien erfüllt."
    ),
    "start_favourable_unchecked": (
        "Soweit prüfbar, ist das Wetter jetzt günstig zum Motorradfahren: Keine der "
        "Prüfungen für die nächste Stunde spricht dagegen."
    ),
    "start_less_favourable": (
        "Das Wetter ist jetzt weniger günstig zum Motorradfahren: {reasons}."
    ),
    "start_unfavourable": (
        "Das Wetter ist jetzt ungünstig zum Motorradfahren: {reasons}."
    ),
    "start_unknown": (
        "Zu wenig Daten, um das Wetter zum Motorradfahren jetzt zu beurteilen: "
        "{reasons}."
    ),
    "current_differs": (
        "Diese Stunde allein ist {level}, aber eine einstündige Fahrt reicht in die "
        "nächste hinein."
    ),
    "wind_and_gusts": "Vorhergesagt sind Wind bis {wind} und Böen bis {gusts}.",
    "wind_only": "Vorhergesagt ist Wind bis {wind}.",
    "gusts_unknown": "Die Böen sind nicht bekannt und können stärker sein.",
    "none": (
        "In der Vorhersage, die {day} um {time} Uhr endet, gibt es zwischen {start} "
        "und {end} Uhr keine geeignete Zeit von mindestens einer Stunde."
    ),
    "none_uncertain": (
        "Zwischen {start} und {end} Uhr wurde keine geeignete Zeit von mindestens "
        "einer Stunde gefunden. In der Vorhersage, die {day} um {time} Uhr endet, "
        "fehlen aber Daten, um eine solche Zeit auszuschließen."
    ),
    "latest_start": (
        "Für eine Stunde günstiges Wetter: Abfahrt bis spätestens {time} Uhr."
    ),
    "too_wet": "{detail}",
    "frostbite": "gefühlt {value}, hohes Erfrierungsrisiko",
    "heat": "gefühlt {value}, heiß zum Motorradfahren",
    "cold_air": "Lufttemperatur {value}, kalt zum Motorradfahren",
    "near_freezing": "Lufttemperatur nahe oder unter dem Gefrierpunkt ({value})",
    "ice_possible": (
        "Eisbildung möglich (Lufttemperatur {value}, Niederschlag für jetzt oder die "
        "drei Stunden davor vorhergesagt)"
    ),
    "rain_uncertain": "Wetterlage Regen, aber kaum Niederschlag vorhergesagt",
    "wind_gusts_unknown": "Wind {value}, Böen unbekannt und möglicherweise stärker",
    "recent_rain": "Niederschlag für die Stunden davor vorhergesagt",
    "visibility": "Sicht {value}",
    "missing_forecast": "unvollständige Vorhersage für die nächste Stunde",
    "check_visibility": "Sicht",
    "check_recent_rain": "Niederschlag in den Stunden davor",
    "type_fog": "Nebel",
    "type_mist": "Dunst",
    "brief_good": "Geringes Regenrisiko",
    "brief_wind": "Starker Wind",
    "brief_wind_gusts_unknown": "Böen unbekannt",
    "brief_wind_up_to": "Wind {wind}",
    "brief_wind_only": "Wind {wind}, Böen unbekannt",
    "brief_gusts_up_to": "Böen {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Besserung ab {time}",
    "brief_improves_at": "Besserung um {time}",
    "brief_improves_day": "Besserung {day} {time}",
    "brief_check_visibility": "Sicht",
    "brief_check_recent_rain": "vorheriger Regen",
    "brief_frostbite": "Extreme Kälte",
    "brief_heat": "Heiß",
    "brief_cold_air": "Kalt",
    "brief_near_freezing": "Nahe am Gefrierpunkt",
    "brief_ice_possible": "Eisbildung möglich",
    "brief_rain_uncertain": "Regen unsicher",
    "brief_below_freezing": "Frost",
    "brief_recent_rain": "Kürzlich Regen",
    "brief_visibility": "Schlechte Sicht",
    "day_gusts": "Böen bis {gusts}",
    "day_wind_only": "Wind bis {wind}, Böen unbekannt",
    "now_until": "jetzt bis {time} Uhr (Abfahrt bis spätestens {last} Uhr)",
    "day_time": "{day} {time}",
    "brief_start_by": "Abfahrt bis spätestens {time}",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Es liegt keine nutzbare Wettervorhersage vor, daher lassen sich die "
        "Bedingungen draußen zum Lüften nicht beurteilen."
    ),
    "start_favourable": (
        "Die Bedingungen draußen sind in dieser Stunde günstig zum Lüften."
    ),
    "start_favourable_unchecked": (
        "Die Bedingungen draußen sind in dieser Stunde günstig zum Lüften, soweit "
        "sie geprüft werden konnten."
    ),
    "start_less_favourable": (
        "Die Bedingungen draußen sind in dieser Stunde weniger günstig zum Lüften: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Die Bedingungen draußen sind in dieser Stunde ungünstig zum Lüften: {reasons}."
    ),
    "start_unknown": (
        "Zu wenig Daten, um die Bedingungen draußen in dieser Stunde zu beurteilen: "
        "{reasons}."
    ),
    "best": "Beste Bedingungen draußen in der Vorhersage: {window}.",
    "earlier": "Schon vorher günstig: {window}.",
    "now_until": "jetzt bis {time} Uhr",
    "none": (
        "In der Vorhersage, die {day} um {time} Uhr endet, gibt es zwischen {start} "
        "und {end} Uhr keine günstige Zeit."
    ),
    "none_uncertain": (
        "Zwischen {start} und {end} Uhr wurde keine günstige Zeit gefunden. In der "
        "Vorhersage, die {day} um {time} Uhr endet, fehlen aber Daten, um eine "
        "solche Zeit auszuschließen."
    ),
    "none_later": (
        "In der Vorhersage, die {day} um {time} Uhr endet, gibt es zwischen {start} "
        "und {end} Uhr keine spätere günstige Zeit."
    ),
    "none_later_uncertain": (
        "Zwischen {start} und {end} Uhr wurde keine spätere günstige Zeit gefunden. "
        "In der Vorhersage, die {day} um {time} Uhr endet, fehlen aber Daten, um "
        "eine solche Zeit auszuschließen."
    ),
    "missing_forecast": "keine Vorhersage für diese Stunde",
    "outdoors_only": (
        "Das betrifft nur die Außenluft, nicht die Frage, ob deine Räume gelüftet "
        "werden müssen."
    ),
    "pm25": "PM2.5 draußen bei {value}",
    "cold_air": "draußen {value}, unter deinem Minimum von {minimum}",
    "minimum_raised": "{minimum}, von {configured} durch dein Feedback angehoben",
    "heat": "draußen {value}, heiß",
    "name_pm25": "PM2.5 außen",
    "check_precipitation": "Niederschlag",
    "brief_good_air": "Gute Außenluft",
    "brief_good": "Draußen günstig",
    "brief_dry": "Draußen günstig",
    "brief_until": "Bis {time}",
    "brief_until_day": "Bis {day} {time}",
    "brief_throughout": "Bis Vorhersageende",
    "brief_good_day": "Günstig {day} {time}",
    "brief_pm25": "PM2.5 außen {value}",
    "brief_cold_air": "{value}, unter Minimum ({minimum})",
    "brief_heat": "Heiß, {value}",
    "brief_check_precipitation": "Regen",
    "day_until": "bis {end}",
    "day_favourable": "Günstig {times}",
    "day_less_favourable": "Weniger günstig {times}",
}

CREDITS: Catalogue = {
    "adapted": ", bearbeitet von SkyLuma",
    "open_meteo": "Wetterdaten von Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Wetterdaten von OpenWeather, bereitgestellt über SkyLuma",
    "other": "Wetterdaten bereitgestellt über SkyLuma",
    "uv": "UV-Index von CAMS über Open-Meteo.com (CC BY 4.0)",
    "air_quality": ("Luftqualitätsvorhersage von CAMS über Open-Meteo.com (CC BY 4.0)"),
    "environment": (
        "Vorhersage für Luftqualität, UV und Pollen von CAMS über Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Die Pollenstufen berechnet SkyLuma aus dem Tagesmittel der Vorhersage nach "
        "den Klassen von MeteoSwiss: eine Modellschätzung, keine Messung und keine "
        "amtliche Warnung."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Standort",
)

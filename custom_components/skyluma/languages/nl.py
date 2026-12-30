"""SkyLuma in Dutch."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "ij=IJ",
    "ventilate": "Ventileer kort: {indoor}, {outdoor} en {temperature}.",
    "do_not_ventilate": "Ventileer liever niet vanwege {causes}: {facts}.",
    "no_action_needed": "Ventileren is niet nodig: {indoor}.",
    "no_recommendation": (
        "Geen advies: {indoor}, maar voor buiten wordt {value} μg/m³ PM2.5 verwacht. "
        "Dat ligt tussen de grens voor schone lucht ({clean}) en de grens voor "
        "vervuilde lucht ({polluted})."
    ),
    "ventilate_humidity": (
        "Ventileer kort: {humidity}, {moisture}, {outdoor} en {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Ventileer liever niet vanwege de vochtige buitenlucht: {humidity} en "
        "{moisture}."
    ),
    "outdoor_air_not_drier": (
        "Geen advies: {humidity}, maar ventileren zou die nauwelijks verlagen, want "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Geen advies: {indoor}, maar door te ventileren komt er warmte binnen, want "
        "{heat}.{moderate} Beperk zo mogelijk de bron en gebruik een afzuigkap of "
        "luchtreiniger als je die hebt."
    ),
    "too_hot_for_humidity": (
        "Ventileer liever niet vanwege de hitte buiten: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, hoger dan de {room} {unit} in de kamer",
    "hotter_than_last": (
        "{outside}, en bij de laatste melding was het in de kamer {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (grens: vanaf {limit}), en de huidige temperatuur in de kamer is "
        "niet bekend"
    ),
    "outside_estimate": "de geschatte buitentemperatuur is {value} {unit}",
    "outside_forecast": "de verwachte buitentemperatuur is {value} {unit}",
    "and_moderate": (
        " Voor buiten wordt {value} μg/m³ PM2.5 verwacht, boven de grens voor schone "
        "lucht ({clean})."
    ),
    "insufficient_data": "Te weinig gegevens voor een advies: {problems}.",
    "and": " en ",
    "next_problem": "; ",
    "indoor_pm25": "PM2.5 binnen is {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "voor buiten wordt {value} μg/m³ PM2.5 verwacht ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "de geschatte buitentemperatuur is {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "de verwachte buitentemperatuur is {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": (
        "de luchtvochtigheid binnen is {value}% ({comparison} {limit})"
    ),
    "indoor_humidity_continuing": (
        "de luchtvochtigheid binnen is {value}% (het advies begon bij {limit} en "
        "eindigt onder {end})"
    ),
    "drier": ("de buitenlucht bevat {value} g/m³ minder vocht ({comparison} {limit})"),
    "more_humid": (
        "de buitenlucht bevat {value} g/m³ meer vocht ({comparison} {limit})"
    ),
    "hardly_drier": (
        "de buitenlucht bevat maar {value} g/m³ minder vocht ({comparison} {limit})"
    ),
    "similar_moisture": "de buitenlucht bevat ongeveer evenveel vocht",
    "not_drier": "de buitenlucht bevat niet minder vocht",
    "limit_raised": "{limit}, door je feedback verhoogd van {configured}",
    "at_or_above": "grens: vanaf",
    "at_or_below": "grens: hoogstens",
    "below": "onder de grens van",
    "at_least": "grens: minstens",
    "cause_outdoor_pm25_high": "de luchtvervuiling buiten",
    "cause_outdoor_temperature_too_low": "de lage buitentemperatuur",
    "name_indoor_pm25": "PM2.5 binnen",
    "name_indoor_temperature": "binnentemperatuur",
    "name_indoor_humidity": "luchtvochtigheid binnen",
    "name_outdoor_humidity": "luchtvochtigheid buiten",
    "name_outdoor_pm25": "PM2.5 buiten",
    "name_outdoor_temperature": "buitentemperatuur",
    "unusable": "{name} {status}",
    "unusable_because": "{name} {status} ({why})",
    "status_missing": "ontbreekt",
    "status_stale": "is verouderd",
    "status_invalid": "is ongeldig",
    "why_not_configured": (
        "er is geen sensor gekozen; kies er een via ‘Configureer’ op de pagina van de "
        "integratie"
    ),
    "why_entity_not_found": "de gekozen sensor bestaat niet",
    "why_entity_removed": (
        "de gekozen sensor is verwijderd; kies een andere via ‘Configureer’"
    ),
    "why_entity_disabled": (
        "de gekozen sensor is uitgeschakeld; schakel hem in of kies een andere via "
        "‘Configureer’"
    ),
    "why_entity_replaced": (
        "de gekozen sensor is vervangen door een andere entiteit; bevestig of wijzig "
        "die via ‘Configureer’"
    ),
    "why_unavailable": "de sensor is niet beschikbaar",
    "why_unknown": "de sensor heeft nog geen waarde",
    "why_no_data": "niet geleverd door SkyLuma",
    "why_value_not_reported": "SkyLuma meldt geen waarde",
    "why_period_not_covered": "de verwachting dekt het huidige moment niet",
    "why_not_numeric": "de waarde is geen getal",
    "why_unsupported_unit": "de eenheid wordt niet ondersteund",
    "why_out_of_range": "de waarde is niet plausibel",
    "why_future_timestamp": "het tijdstip ligt in de toekomst",
    "why_too_old": "de laatste waarde is te oud",
    "moisture_less": (
        " De buitenlucht bevat minder vocht dan de binnenlucht ({outdoor} tegenover "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " De buitenlucht bevat niet minder vocht dan de binnenlucht ({outdoor} "
        "tegenover {indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 wordt binnen niet gemeten.",
    "humidity_not_checked": (
        " De luchtvochtigheid binnen is niet gecontroleerd: {problems}."
    ),
    "room_not_checked": (
        " Of de kamer veel koeler is dan de hitte buiten, kon niet worden "
        "gecontroleerd: {problem}."
    ),
    "drier_but_cold": (
        " De luchtvochtigheid binnen is hoog en de buitenlucht bevat minder vocht, "
        "maar buiten is het kouder dan je minimum."
    ),
    "brief_ventilate": "PM2.5 binnen hoog · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 binnen laag · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 buiten · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 buiten hoog · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Te koud buiten · {temperature}",
    "brief_room_unchecked": "Binnen: PM2.5 {indoor} μg/m³ · Temp. onbekend",
    "brief_too_hot_for_pm25": "PM2.5 binnen {indoor} μg/m³ · Heet buiten",
    "brief_outdoor_temperature_too_high": "Te heet buiten · {temperature}",
    "brief_ventilate_humidity": "Luchtvochtigheid binnen hoog · {humidity}%",
    "brief_continuing": "Luchtvochtigheid binnen nog verhoogd · {humidity}%",
    "brief_outdoor_air_more_humid": "Buiten vochtiger dan binnen",
    "brief_outdoor_air_not_drier": "Vochtig binnen · Buiten niet duidelijk droger",
    "brief_humidity_acceptable": "Luchtvochtigheid binnen niet hoog · {humidity}%",
    "brief_humidity_not_checked": "PM2.5 binnen laag · Vocht niet gecontroleerd",
    "brief_both": "PM2.5 buiten hoog · Te koud",
    "brief_more": "{problem} · En nog {count}",
    "brief_missing": "Geen gegevens: {name}",
    "brief_stale": "Oude gegevens: {name}",
    "brief_invalid": "Ongeldige gegevens: {name}",
    "brief_not_configured": "Geen sensor: {name}",
    "brief_entity_not_found": "Sensor niet gevonden: {name}",
    "brief_entity_removed": "Sensor verwijderd: {name}",
    "brief_entity_disabled": "Sensor uitgeschakeld: {name}",
    "brief_entity_replaced": "Sensor vervangen: {name}",
    "brief_name_outdoor_temperature": "buitentemperatuur",
    "brief_name_indoor_temperature": "binnentemperatuur",
}

DIRECT: Catalogue = {
    "why_no_data": "niet geleverd door Open-Meteo",
    "why_value_not_reported": "Open-Meteo meldt geen waarde",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "ij=IJ",
    "capital_inside": "",
    "no_forecast": (
        "Er is geen bruikbare weersverwachting, dus het drogen van de was buiten kan "
        "niet worden beoordeeld."
    ),
    "start_favourable": (
        "Het is nu gunstig om de was buiten te hangen: in de komende {hours} uur wordt "
        "aan alle criteria voldaan."
    ),
    "start_favourable_unchecked": (
        "Het is nu gunstig om de was buiten te hangen, voor zover dat kon worden "
        "gecontroleerd: geen van de controles voor de komende {hours} uur spreekt "
        "ertegen."
    ),
    "start_less_favourable": (
        "Het is nu minder gunstig om de was buiten te hangen: {reasons}."
    ),
    "start_unfavourable": "Het is nu ongunstig om de was buiten te hangen: {reasons}.",
    "start_unknown": (
        "Te weinig gegevens om te beoordelen of je nu de was buiten kunt hangen: "
        "{reasons}."
    ),
    "current_differs": (
        "Dit uur op zich is {level}, maar de was heeft {hours} geschikte uren achter "
        "elkaar nodig."
    ),
    "best": "Beste moment in de verwachting: {window}, {level}.",
    "best_because": "Beste moment in de verwachting: {window}, {level} ({reasons}).",
    "first_favourable": "Eerste gunstige moment: {window}.",
    "earlier": "Al eerder: {window}, {level}.",
    "earlier_because": "Al eerder: {window}, {level} ({reasons}).",
    "none": (
        "In de verwachting, die {day} om {time} eindigt, is er tussen {start} en {end} "
        "geen geschikte periode van minstens {hours} uur."
    ),
    "none_uncertain": (
        "Tussen {start} en {end} is geen geschikte periode van minstens {hours} uur "
        "gevonden. In de verwachting, die {day} om {time} eindigt, ontbreken echter "
        "gegevens om zo’n periode uit te sluiten."
    ),
    "limits": "Belangrijkste belemmeringen: {reasons}.",
    "not_checked": "Niet gecontroleerd: {checks}.",
    "later": "{reason}, vanaf {time}",
    "next_reason": "; ",
    "and": " en ",
    "now_until": "nu tot {time} (uiterlijk om {last} ophangen)",
    "now_until_day": "nu tot {day} {time}",
    "range": "{day} van {start} tot {end}",
    "today": "vandaag",
    "tomorrow": "morgen",
    "weekdays": "maandag,dinsdag,woensdag,donderdag,vrijdag,zaterdag,zondag",
    "level_favourable": "gunstig",
    "level_less_favourable": "minder gunstig",
    "level_unfavourable": "ongunstig",
    "level_unknown": "niet beoordeeld",
    "condition": "{condition} verwacht",
    "freezing_air": "luchttemperatuur {value}, de was zou bevriezen",
    "cold_air": "luchttemperatuur {value}, de was droogt langzaam",
    "too_wet": "te nat ({detail})",
    "rain_chance": "{chance}% kans op neerslag",
    "rain_amount": "tot {amount} per uur",
    "rain_trace": "minder dan {amount} per uur",
    "less_than": "<{amount}",
    "wind": "wind {value}",
    "calm": "weinig wind ({value})",
    "gusts": "windstoten {value}",
    "humidity": "luchtvochtigheid {value}%",
    "near_dew": "luchttemperatuur maar {value} boven het dauwpunt",
    "low_sun": "weinig zonneschijn ({value} W/m²)",
    "dark": "donker",
    "outside_suggested_hours": "buiten de uren van {start} tot {end}",
    "missing": "gegevens over {name} ontbreken",
    "missing_forecast": "de verwachting dekt de komende {hours} uur niet volledig",
    "name_temperature": "temperatuur",
    "name_precipitation": "neerslag",
    "name_wind": "wind",
    "name_humidity": "luchtvochtigheid",
    "check_condition": "weertype",
    "check_gusts": "windstoten",
    "check_dew_point": "dauwpunt",
    "check_solar_radiation": "zonneschijn",
    "check_daylight": "daglicht",
    "type_thunderstorm": "onweer",
    "type_thunderstorm_hail": "onweer met hagel",
    "type_freezing_rain": "ijzel",
    "type_freezing_drizzle": "aanvriezende motregen",
    "type_snow": "sneeuw",
    "type_snow_showers": "sneeuwbuien",
    "type_sleet": "natte sneeuw",
    "type_tornado": "tornado",
    "type_ash": "vulkanische as",
    "type_squall": "windvlagen",
    "type_smoke": "rook",
    "type_dust": "stof of zand",
    "brief": "{reason} · {detail}",
    "brief_dry": "Droog",
    "brief_good": "Goed",
    "brief_hours": "{verdict} gedurende {hours} uur",
    "brief_unchecked": "{verdict}, {check} onbekend",
    "brief_unchecked_several": "{verdict}, {count} waarden onbekend",
    "brief_check_condition": "weertype",
    "brief_check_gusts": "windstoten",
    "brief_check_dew_point": "dauwpunt",
    "brief_check_solar_radiation": "zon",
    "brief_check_daylight": "daglicht",
    "brief_no_forecast": "Geen actuele verwachting",
    "brief_missing": "{name}: geen gegevens",
    "brief_missing_several": "Verwachting onvolledig",
    "brief_name_precipitation": "regen",
    "brief_thunderstorm": "Onweer",
    "brief_rain": "Regen",
    "brief_rain_risk": "Kans op regen",
    "brief_freezing_air": "Vorst",
    "brief_cold_air": "Koele lucht",
    "brief_wind": "Harde wind",
    "brief_calm": "Weinig wind",
    "brief_gusts": "Zware windstoten",
    "brief_too_humid": "Te vochtig",
    "brief_humidity": "Vochtig",
    "brief_near_dew": "Dicht bij het dauwpunt",
    "brief_low_sun": "Weinig zon",
    "brief_dark": "Donker buiten",
    "brief_dark_later": "Donker",
    "brief_too_early": "Te vroeg",
    "brief_too_late": "Te laat voor vandaag",
    "brief_none": "Geen geschikt moment in de verwachting",
    "brief_none_uncertain": "Niets gevonden · Verwachting onvolledig",
    "brief_this_hour": "{reason} dit uur",
    "brief_at": "{reason} om {time}",
    "brief_start_by": "Uiterlijk {time} ophangen",
    "brief_better_from": "Beter vanaf {time}",
    "brief_better_at": "Beter om {time}",
    "brief_better_day": "Beter {day} {time}",
    "brief_good_from": "Gunstig vanaf {time}",
    "brief_good_at": "Gunstig om {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "Oké vanaf {time}",
    "brief_ok_at": "Oké om {time}",
    "brief_ok_day": "Oké {day} {time}",
    "day_start_between": "Tussen {first} en {last} ophangen",
    "day_start_by": "Uiterlijk {last} ophangen",
    "day_start_at": "Om {last} ophangen",
    "day_dry": "Droog",
    "day_hardly_wet": "Kleine kans op regen",
    "day_not_ideal": "Niet ideaal: {reasons}",
    "day_unchecked": "{checks} onbekend",
    "day_range": "{start}–{end}",
    "day_until": "Tot {end}",
    "day_two": "{first} en {second}",
    "day_until_two": "{first}, daarna {second}",
    "air_quality": "luchtkwaliteit {category} ({scale})",
    "scale_european": "Europese index",
    "scale_us": "Amerikaanse index",
    "category_poor": "slecht",
    "category_very-poor": "zeer slecht",
    "category_extremely-poor": "extreem slecht",
    "category_unhealthy": "ongezond",
    "category_very-unhealthy": "zeer ongezond",
    "category_hazardous": "gevaarlijk",
    "check_air_quality": "luchtkwaliteit",
    "brief_check_air_quality": "luchtkwaliteit",
    "brief_air_quality": "Slechte luchtkwaliteit",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Er is geen bruikbare weersverwachting, dus het weer om motor te rijden kan "
        "niet worden beoordeeld."
    ),
    "start_favourable": (
        "Het weer is nu gunstig om motor te rijden: het komende uur voldoet aan alle "
        "criteria."
    ),
    "start_favourable_unchecked": (
        "Het weer is nu gunstig om motor te rijden, voor zover dat kon worden "
        "gecontroleerd: geen van de controles voor het komende uur spreekt ertegen."
    ),
    "start_less_favourable": (
        "Het weer is nu minder gunstig om motor te rijden: {reasons}."
    ),
    "start_unfavourable": "Het weer is nu ongunstig om motor te rijden: {reasons}.",
    "start_unknown": (
        "Te weinig gegevens om te beoordelen of het weer nu gunstig is om motor te "
        "rijden: {reasons}."
    ),
    "current_differs": (
        "Dit uur op zich is {level}, maar een rit van een uur loopt door in het "
        "volgende."
    ),
    "wind_and_gusts": "Verwachte wind tot {wind}, windstoten tot {gusts}.",
    "wind_only": "Verwachte wind tot {wind}.",
    "gusts_unknown": "De windstoten zijn niet bekend en kunnen sterker zijn.",
    "none": (
        "In de verwachting, die {day} om {time} eindigt, is er tussen {start} en {end} "
        "geen geschikte periode van minstens een uur."
    ),
    "none_uncertain": (
        "Tussen {start} en {end} is geen geschikte periode van minstens een uur "
        "gevonden. In de verwachting, die {day} om {time} eindigt, ontbreken echter "
        "gegevens om zo’n periode uit te sluiten."
    ),
    "latest_start": "Voor een uur gunstig weer: vertrek uiterlijk {time}.",
    "too_wet": "{detail}",
    "frostbite": "voelt als {value}, groot risico op bevriezing",
    "heat": "voelt als {value}, heet om motor te rijden",
    "cold_air": "luchttemperatuur {value}, koud om motor te rijden",
    "near_freezing": "luchttemperatuur rond of onder het vriespunt ({value})",
    "ice_possible": (
        "ijsvorming mogelijk (luchttemperatuur {value}, neerslag verwacht voor nu of "
        "voor de drie uur ervoor)"
    ),
    "rain_uncertain": "weertype regen, maar nauwelijks neerslag verwacht",
    "wind_gusts_unknown": ("wind {value}, windstoten onbekend en mogelijk sterker"),
    "recent_rain": "neerslag verwacht voor de uren ervoor",
    "visibility": "zicht {value}",
    "missing_forecast": "de verwachting dekt het komende uur niet volledig",
    "check_visibility": "zicht",
    "check_recent_rain": "neerslag in de uren ervoor",
    "type_fog": "mist",
    "type_mist": "nevel",
    "brief_good": "Kleine kans op regen",
    "brief_wind": "Harde wind",
    "brief_wind_gusts_unknown": "Windstoten onbekend",
    "brief_wind_up_to": "Wind {wind}",
    "brief_wind_only": "Wind {wind}, stoten onbekend",
    "brief_gusts_up_to": "Windstoten {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Verbetering vanaf {time}",
    "brief_improves_at": "Verbetering om {time}",
    "brief_improves_day": "Verbetering {day} {time}",
    "brief_check_visibility": "zicht",
    "brief_check_recent_rain": "eerdere regen",
    "brief_frostbite": "Extreme kou",
    "brief_heat": "Heet",
    "brief_cold_air": "Koud",
    "brief_near_freezing": "Rond het vriespunt",
    "brief_ice_possible": "IJsvorming mogelijk",
    "brief_rain_uncertain": "Regen onzeker",
    "brief_below_freezing": "Vorst",
    "brief_recent_rain": "Eerder regen",
    "brief_visibility": "Slecht zicht",
    "day_gusts": "Windstoten tot {gusts}",
    "day_wind_only": "Wind tot {wind}, windstoten onbekend",
    "now_until": "nu tot {time} (vertrek uiterlijk om {last})",
    "day_time": "{day} {time}",
    "brief_start_by": "Vertrek uiterlijk {time}",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Er is geen bruikbare weersverwachting, dus de omstandigheden buiten om te "
        "ventileren kunnen niet worden beoordeeld."
    ),
    "start_favourable": (
        "De omstandigheden buiten zijn dit uur gunstig om te ventileren."
    ),
    "start_favourable_unchecked": (
        "De omstandigheden buiten zijn dit uur gunstig om te ventileren, voor zover "
        "ze konden worden gecontroleerd."
    ),
    "start_less_favourable": (
        "De omstandigheden buiten zijn dit uur minder gunstig om te ventileren: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "De omstandigheden buiten zijn dit uur ongunstig om te ventileren: {reasons}."
    ),
    "start_unknown": (
        "Te weinig gegevens om de omstandigheden buiten dit uur te beoordelen: "
        "{reasons}."
    ),
    "best": "Beste omstandigheden buiten in de verwachting: {window}.",
    "earlier": "Ook daarvoor gunstig: {window}.",
    "now_until": "nu tot {time}",
    "none": (
        "In de verwachting, die {day} om {time} eindigt, is er tussen {start} en "
        "{end} geen gunstig moment."
    ),
    "none_uncertain": (
        "Tussen {start} en {end} is geen gunstig moment gevonden. In de verwachting, "
        "die {day} om {time} eindigt, ontbreken echter gegevens om zo’n moment uit te "
        "sluiten."
    ),
    "none_later": (
        "In de verwachting, die {day} om {time} eindigt, is er tussen {start} en "
        "{end} geen later gunstig moment."
    ),
    "none_later_uncertain": (
        "Tussen {start} en {end} is geen later gunstig moment gevonden. In de "
        "verwachting, die {day} om {time} eindigt, ontbreken echter gegevens om zo’n "
        "moment uit te sluiten."
    ),
    "missing_forecast": "de verwachting dekt dit uur niet",
    "outdoors_only": (
        "Dit gaat alleen over de buitenlucht, niet over de vraag of je kamers "
        "geventileerd moeten worden."
    ),
    "pm25": "PM2.5 buiten {value}",
    "cold_air": "{value} buiten, onder je minimum van {minimum}",
    "minimum_raised": "{minimum}, door je feedback verhoogd van {configured}",
    "heat": "{value} buiten, heet",
    "name_pm25": "PM2.5 buiten",
    "check_precipitation": "neerslag",
    "brief_good_air": "Goede buitenlucht",
    "brief_good": "Buiten gunstig",
    "brief_dry": "Buiten gunstig",
    "brief_until": "Tot {time}",
    "brief_until_day": "Tot {day} {time}",
    "brief_throughout": "Tot einde verwachting",
    "brief_good_day": "Gunstig {day} {time}",
    "brief_pm25": "PM2.5 buiten {value}",
    "brief_cold_air": "{value}, onder minimum ({minimum})",
    "brief_heat": "Heet, {value}",
    "brief_check_precipitation": "regen",
    "day_until": "tot {end}",
    "day_favourable": "Gunstig {times}",
    "day_less_favourable": "Minder gunstig {times}",
}

CREDITS: Catalogue = {
    "adapted": ", bewerkt door SkyLuma",
    "open_meteo": "Weergegevens van Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Weergegevens van OpenWeather, geleverd via SkyLuma",
    "other": "Weergegevens geleverd via SkyLuma",
    "uv": "UV-index van CAMS via Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Luchtkwaliteitsverwachting van CAMS via Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Verwachting voor luchtkwaliteit, UV en pollen van CAMS via Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "De pollenniveaus zijn door SkyLuma bepaald uit het daggemiddelde van de "
        "verwachting met de klassen van MeteoSwiss: een modelschatting, geen meting "
        "en geen officiële waarschuwing."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Locatie",
)

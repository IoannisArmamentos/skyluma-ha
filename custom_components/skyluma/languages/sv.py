"""SkyLuma in Swedish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Vädra kort: {indoor}, {outdoor} och {temperature}.",
    "do_not_ventilate": "Undvik att vädra på grund av {causes}: {facts}.",
    "no_action_needed": "Du behöver inte vädra: {indoor}.",
    "no_recommendation": (
        "Ingen rekommendation: {indoor}, men PM2.5-halten utomhus är {value} μg/m³ "
        "enligt prognosen, mellan gränsen för ren luft ({clean}) och gränsen för "
        "förorenad luft ({polluted})."
    ),
    "ventilate_humidity": (
        "Vädra kort: {humidity}, {moisture}, {outdoor} och {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Undvik att vädra på grund av fuktig uteluft: {humidity} och {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Ingen rekommendation: {humidity}, men vädring skulle knappast sänka den, "
        "eftersom {moisture}."
    ),
    "too_hot_for_pm25": (
        "Ingen rekommendation: {indoor}, men vädring skulle släppa in värme, "
        "eftersom {heat}.{moderate} Begränsa källan om du kan och använd köksfläkt "
        "eller luftrenare om du har en."
    ),
    "too_hot_for_humidity": (
        "Undvik att vädra på grund av värmen ute: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, högre än i rummet ({room} {unit})",
    "hotter_than_last": (
        "{outside}, och rummet hade {room} {unit} vid den senaste avläsningen"
    ),
    "hot_room_unknown": (
        "{outside} (vid eller över gränsen på {limit}) och rummets aktuella "
        "temperatur är okänd"
    ),
    "outside_estimate": "utomhustemperaturen uppskattas till {value} {unit}",
    "outside_forecast": "utomhustemperaturen är {value} {unit} enligt prognosen",
    "and_moderate": (
        " PM2.5-halten utomhus är {value} μg/m³ enligt prognosen, över gränsen för "
        "ren luft ({clean})."
    ),
    "insufficient_data": "För få data för en rekommendation: {problems}.",
    "and": " och ",
    "next_problem": "; ",
    "indoor_pm25": "PM2.5-halten inomhus är {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "PM2.5-halten utomhus är {value} μg/m³ enligt prognosen ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "utomhustemperaturen uppskattas till {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "utomhustemperaturen är {value} {unit} enligt prognosen ({comparison} {limit})"
    ),
    "indoor_humidity": ("luftfuktigheten inomhus är {value} % ({comparison} {limit})"),
    "indoor_humidity_continuing": (
        "luftfuktigheten inomhus är {value} % (rekommendationen började vid {limit} "
        "och upphör under {end})"
    ),
    "drier": "uteluften innehåller {value} g/m³ mindre fukt ({comparison} {limit})",
    "more_humid": "uteluften innehåller {value} g/m³ mer fukt ({comparison} {limit})",
    "hardly_drier": (
        "uteluften bara innehåller {value} g/m³ mindre fukt ({comparison} {limit})"
    ),
    "similar_moisture": "uteluften innehåller ungefär lika mycket fukt",
    "not_drier": "uteluften innehåller minst lika mycket fukt",
    "limit_raised": "{limit}, höjd från {configured} utifrån din feedback",
    "at_or_above": "vid eller över gränsen på",
    "at_or_below": "vid eller under gränsen på",
    "below": "under gränsen på",
    "at_least": "gräns: minst",
    "cause_outdoor_pm25_high": "luftföroreningar utomhus",
    "cause_outdoor_temperature_too_low": "den låga utomhustemperaturen",
    "name_indoor_pm25": "PM2.5 inomhus",
    "name_indoor_temperature": "inomhustemperatur",
    "name_indoor_humidity": "luftfuktighet inomhus",
    "name_outdoor_humidity": "luftfuktighet utomhus",
    "name_outdoor_pm25": "PM2.5 utomhus",
    "name_outdoor_temperature": "utomhustemperatur",
    "unusable": "{status} för {name}",
    "unusable_because": "{status} för {name} ({why})",
    "status_missing": "värden saknas",
    "status_stale": "inaktuella värden",
    "status_invalid": "ogiltiga värden",
    "why_not_configured": (
        "ingen sensor är vald; välj en under ”Konfigurera” på integrationens sida"
    ),
    "why_entity_not_found": "den valda sensorn finns inte",
    "why_entity_removed": (
        "den valda sensorn har tagits bort; välj en annan under ”Konfigurera”"
    ),
    "why_entity_disabled": (
        "den valda sensorn är inaktiverad; aktivera den eller välj en annan under "
        "”Konfigurera”"
    ),
    "why_entity_replaced": (
        "den valda sensorn har ersatts av en annan entitet; bekräfta eller ändra "
        "den under ”Konfigurera”"
    ),
    "why_unavailable": "sensorn är otillgänglig",
    "why_unknown": "sensorn har inget värde ännu",
    "why_no_data": "SkyLuma har inte levererat några",
    "why_value_not_reported": "SkyLuma anger inget värde",
    "why_period_not_covered": "prognosen täcker inte den aktuella tiden",
    "why_not_numeric": "värdet är inte ett tal",
    "why_unsupported_unit": "måttenheten stöds inte",
    "why_out_of_range": "värdet är orimligt",
    "why_future_timestamp": "värdets tidpunkt ligger i framtiden",
    "why_too_old": "det senaste värdet är för gammalt",
    "moisture_less": (
        " Uteluften innehåller mindre fukt än inomhusluften ({outdoor} mot {indoor} "
        "g/m³)."
    ),
    "moisture_no_less": (
        " Uteluften innehåller minst lika mycket fukt som inomhusluften ({outdoor} "
        "mot {indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 mäts inte inomhus.",
    "humidity_not_checked": (
        " Luftfuktigheten inomhus har inte kontrollerats: {problems}."
    ),
    "room_not_checked": (
        " Det gick inte att kontrollera om rummet är mycket svalare än uteluften: "
        "{problem}."
    ),
    "drier_but_cold": (
        " Luftfuktigheten inomhus är hög och uteluften innehåller mindre fukt, men "
        "det är kallare ute än din nedre temperaturgräns."
    ),
    "brief_ventilate": "Hög PM2.5-halt inne · {indoor} μg/m³",
    "brief_no_action_needed": "Låg PM2.5-halt inne · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5-halt ute · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Hög PM2.5-halt ute · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "För kallt ute · {temperature}",
    "brief_room_unchecked": "Inne: PM2.5 {indoor} μg/m³ · Temperatur okänd",
    "brief_too_hot_for_pm25": "PM2.5 inne {indoor} μg/m³ · Hett ute",
    "brief_outdoor_temperature_too_high": "För varmt ute · {temperature}",
    "brief_ventilate_humidity": "Hög luftfuktighet inne · {humidity} %",
    "brief_continuing": "Fortsatt förhöjd luftfuktighet inne · {humidity} %",
    "brief_outdoor_air_more_humid": "Fuktigare ute än inne",
    "brief_outdoor_air_not_drier": "Hög luftfuktighet inne · Ute inte klart torrare",
    "brief_humidity_acceptable": "Luftfuktigheten inne är inte hög · {humidity} %",
    "brief_humidity_not_checked": "Låg PM2.5-halt inne · Luftfuktighet okänd",
    "brief_both": "Hög PM2.5-halt ute · För kallt",
    "brief_more": "{problem} · {count} till",
    "brief_missing": "Värden saknas för {name}",
    "brief_stale": "Gamla värden för {name}",
    "brief_invalid": "Ogiltiga värden för {name}",
    "brief_not_configured": "Ingen sensor för {name}",
    "brief_entity_not_found": "Hittar inte sensorn för {name}",
    "brief_entity_removed": "Borttagen sensor för {name}",
    "brief_entity_disabled": "Inaktiverad sensor för {name}",
    "brief_entity_replaced": "Ersatt sensor för {name}",
    "brief_name_outdoor_temperature": "utetemperatur",
    "brief_name_indoor_temperature": "innetemperatur",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo har inte levererat några",
    "why_value_not_reported": "Open-Meteo anger inget värde",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Det finns ingen aktuell väderprognos, så det går inte att bedöma om vädret "
        "passar för att torka tvätt utomhus."
    ),
    "start_favourable": (
        "Gynnsamt att hänga ut tvätt nu: alla villkor är uppfyllda de närmaste "
        "{hours} timmarna."
    ),
    "start_favourable_unchecked": (
        "Gynnsamt att hänga ut tvätt nu, så långt det har gått att kontrollera: "
        "inget av det som kontrollerats för de närmaste {hours} timmarna talar emot "
        "det."
    ),
    "start_less_favourable": "Mindre gynnsamt att hänga ut tvätt nu: {reasons}.",
    "start_unfavourable": "Ogynnsamt att hänga ut tvätt nu: {reasons}.",
    "start_unknown": (
        "För få data för att bedöma om det är gynnsamt att hänga ut tvätt nu: "
        "{reasons}."
    ),
    "current_differs": (
        "Den här timmen är i sig {level}, men tvätten behöver {hours} lämpliga timmar "
        "i följd."
    ),
    "best": "Bästa tiden i prognosen: {window}, {level}.",
    "best_because": "Bästa tiden i prognosen: {window}, {level} ({reasons}).",
    "first_favourable": "Första gynnsamma tiden: {window}.",
    "earlier": "Tidigare möjlighet: {window}, {level}.",
    "earlier_because": "Tidigare möjlighet: {window}, {level} ({reasons}).",
    "none": (
        "Det finns ingen lämplig tid på minst {hours} timmar mellan {start} och "
        "{end} i prognosen, som slutar {day} kl. {time}."
    ),
    "none_uncertain": (
        "Ingen lämplig tid på minst {hours} timmar mellan {start} och {end} "
        "hittades, men prognosen, som slutar {day} kl. {time}, har för få data för "
        "att utesluta att det finns en."
    ),
    "limits": "Främsta begränsningar: {reasons}.",
    "not_checked": "Ej kontrollerat: {checks}.",
    "later": "{reason}, från kl. {time}",
    "next_reason": "; ",
    "and": " och ",
    "now_until": "nu till kl. {time} (häng ut senast {last})",
    "now_until_day": "nu till {day} kl. {time}",
    "range": "{day} kl. {start}–{end}",
    "today": "i dag",
    "tomorrow": "i morgon",
    "weekdays": "måndag,tisdag,onsdag,torsdag,fredag,lördag,söndag",
    "level_favourable": "gynnsam",
    "level_less_favourable": "mindre gynnsam",
    "level_unfavourable": "ogynnsam",
    "level_unknown": "inte bedömd",
    "condition": "{condition} i prognosen",
    "freezing_air": "lufttemperatur {value}, tvätten skulle frysa",
    "cold_air": "lufttemperatur {value}, tvätten torkar långsamt",
    "too_wet": "för blött ({detail})",
    "rain_chance": "{chance} % sannolikhet för nederbörd",
    "rain_amount": "upp till {amount} per timme",
    "rain_trace": "mindre än {amount} per timme",
    "less_than": "<{amount}",
    "wind": "vind {value}",
    "calm": "svag vind ({value})",
    "gusts": "byar {value}",
    "humidity": "luftfuktighet {value} %",
    "near_dew": "luften är inom {value} från daggpunkten",
    "low_sun": "lite solsken ({value} W/m²)",
    "dark": "mörkt ute",
    "outside_suggested_hours": "utanför tiden {start}–{end}",
    "missing": "data saknas för {name}",
    "missing_forecast": "prognosen täcker inte alla de närmaste {hours} timmarna",
    "name_temperature": "temperatur",
    "name_precipitation": "nederbörd",
    "name_wind": "vind",
    "name_humidity": "luftfuktighet",
    "check_condition": "vädertyp",
    "check_gusts": "vindbyar",
    "check_dew_point": "daggpunkt",
    "check_solar_radiation": "solsken",
    "check_daylight": "dagsljus",
    "type_thunderstorm": "åska",
    "type_thunderstorm_hail": "åska med hagel",
    "type_freezing_rain": "underkylt regn",
    "type_freezing_drizzle": "underkylt duggregn",
    "type_snow": "snö",
    "type_snow_showers": "snöbyar",
    "type_sleet": "snöblandat regn",
    "type_tornado": "tromb",
    "type_ash": "vulkanaska",
    "type_squall": "kraftiga vindbyar",
    "type_smoke": "rök",
    "type_dust": "damm eller sand",
    "brief": "{reason} · {detail}",
    "brief_dry": "Uppehåll",
    "brief_good": "Bra",
    "brief_hours": "{verdict} i {hours} timmar",
    "brief_unchecked": "{verdict}, {check}",
    "brief_unchecked_several": "{verdict}, {count} okända värden",
    "brief_check_condition": "vädertyp okänd",
    "brief_check_gusts": "byar okända",
    "brief_check_dew_point": "daggpunkt okänd",
    "brief_check_solar_radiation": "solsken okänt",
    "brief_check_daylight": "dagsljus okänt",
    "brief_no_forecast": "Ingen aktuell prognos",
    "brief_missing": "Data saknas för {name}",
    "brief_missing_several": "Ofullständig prognos",
    "brief_name_precipitation": "regn",
    "brief_thunderstorm": "Åska",
    "brief_rain": "Regn",
    "brief_rain_risk": "Regnrisk",
    "brief_freezing_air": "Frost",
    "brief_cold_air": "Kyligt",
    "brief_wind": "Kraftig vind",
    "brief_calm": "Svag vind",
    "brief_gusts": "Kraftiga byar",
    "brief_too_humid": "För fuktigt",
    "brief_humidity": "Fuktigt",
    "brief_near_dew": "Fuktig luft",
    "brief_low_sun": "Lite sol",
    "brief_dark": "Mörkt ute",
    "brief_dark_later": "Mörkt",
    "brief_too_early": "För tidigt",
    "brief_too_late": "För sent i dag",
    "brief_none": "Ingen lämplig tid i prognosen",
    "brief_none_uncertain": "Ingen tid hittades · Ofullständig prognos",
    "brief_this_hour": "{reason} den här timmen",
    "brief_at": "{reason} kl. {time}",
    "brief_start_by": "Häng ut senast {time}",
    "brief_better_from": "Bättre från {time}",
    "brief_better_at": "Bättre kl. {time}",
    "brief_better_day": "Bättre {day} {time}",
    "brief_good_from": "Bra från {time}",
    "brief_good_at": "Bra kl. {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "OK från {time}",
    "brief_ok_at": "OK kl. {time}",
    "brief_ok_day": "OK {day} {time}",
    "day_start_between": "Häng ut mellan {first} och {last}",
    "day_start_by": "Häng ut senast {last}",
    "day_start_at": "Häng ut kl. {last}",
    "day_dry": "Uppehåll",
    "day_hardly_wet": "Liten regnrisk",
    "day_not_ideal": "Inte idealiskt: {reasons}",
    "day_unchecked": "{checks}",
    "day_range": "{start}–{end}",
    "day_until": "Till {end}",
    "day_two": "{first} och {second}",
    "day_until_two": "{first}, sedan {second}",
    "air_quality": "{category} luftkvalitet ({scale})",
    "scale_european": "europeiskt index",
    "scale_us": "amerikanskt index",
    "category_poor": "dålig",
    "category_very-poor": "mycket dålig",
    "category_extremely-poor": "extremt dålig",
    "category_unhealthy": "ohälsosam",
    "category_very-unhealthy": "mycket ohälsosam",
    "category_hazardous": "farlig",
    "check_air_quality": "luftkvalitet",
    "brief_check_air_quality": "luftkvalitet okänd",
    "brief_air_quality": "Dålig luftkvalitet",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Det finns ingen aktuell väderprognos, så det går inte att bedöma vädret för "
        "motorcykelkörning."
    ),
    "start_favourable": (
        "Gynnsamt väder för motorcykelkörning nu: alla villkor är uppfyllda den "
        "närmaste timmen."
    ),
    "start_favourable_unchecked": (
        "Gynnsamt väder för motorcykelkörning nu, så långt det har gått att "
        "kontrollera: inget av det som kontrollerats för den närmaste timmen talar "
        "emot det."
    ),
    "start_less_favourable": (
        "Mindre gynnsamt väder för motorcykelkörning nu: {reasons}."
    ),
    "start_unfavourable": "Ogynnsamt väder för motorcykelkörning nu: {reasons}.",
    "start_unknown": (
        "För få data för att bedöma vädret för motorcykelkörning nu: {reasons}."
    ),
    "current_differs": (
        "Den här timmen är i sig {level}, men en tur på en timme sträcker sig in i "
        "nästa."
    ),
    "wind_and_gusts": (
        "Prognosen visar vind upp till {wind} och byar upp till {gusts}."
    ),
    "wind_only": "Prognosen visar vind upp till {wind}.",
    "gusts_unknown": "Byarna är okända och kan vara kraftigare.",
    "none": (
        "Det finns ingen lämplig tid på minst en timme mellan {start} och {end} i "
        "prognosen, som slutar {day} kl. {time}."
    ),
    "none_uncertain": (
        "Ingen lämplig tid på minst en timme mellan {start} och {end} hittades, men "
        "prognosen, som slutar {day} kl. {time}, har för få data för att utesluta "
        "att det finns en."
    ),
    "latest_start": "Starta senast {time} för att få en timme med gynnsamt väder.",
    "now_until": "nu till kl. {time} (starta senast {last})",
    "day_time": "{day} {time}",
    "brief_start_by": "Starta senast {time}",
    "too_wet": "{detail}",
    "frostbite": "känns som {value}, hög risk för köldskador",
    "heat": "känns som {value}, hett för motorcykelkörning",
    "cold_air": "lufttemperatur {value}, kallt för motorcykelkörning",
    "near_freezing": "lufttemperatur nära eller under fryspunkten ({value})",
    "ice_possible": (
        "risk för is: lufttemperatur {value} och nederbörd i prognosen nu eller "
        "under de tre timmarna innan"
    ),
    "rain_uncertain": "vädertypen är regn, men prognosen visar knappt någon nederbörd",
    "wind_gusts_unknown": "vind {value} med okända byar, som kan vara kraftigare",
    "recent_rain": "nederbörd i prognosen för timmarna innan",
    "visibility": "sikt {value}",
    "missing_forecast": "prognosen täcker inte hela den närmaste timmen",
    "check_visibility": "sikt",
    "check_recent_rain": "nederbörd timmarna innan",
    "type_fog": "dimma",
    "type_mist": "lätt dimma",
    "brief_good": "Liten regnrisk",
    "brief_wind": "Kraftig vind",
    "brief_wind_gusts_unknown": "Byar okända",
    "brief_wind_up_to": "Vind {wind}",
    "brief_wind_only": "Vind {wind}, byar okända",
    "brief_gusts_up_to": "Byar {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Förbättras från {time}",
    "brief_improves_at": "Förbättras kl. {time}",
    "brief_improves_day": "Förbättras {day} {time}",
    "brief_check_visibility": "sikt okänd",
    "brief_check_recent_rain": "tidigare regn okänt",
    "brief_frostbite": "Extrem kyla",
    "brief_heat": "Hett",
    "brief_cold_air": "Kallt",
    "brief_near_freezing": "Nära fryspunkten",
    "brief_ice_possible": "Risk för is",
    "brief_rain_uncertain": "Osäkert om regn",
    "brief_below_freezing": "Frost",
    "brief_recent_rain": "Regn nyligen",
    "brief_visibility": "Dålig sikt",
    "day_gusts": "Byar upp till {gusts}",
    "day_wind_only": "Vind upp till {wind}, byar okända",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Det finns ingen aktuell väderprognos, så det går inte att bedöma "
        "förhållandena utomhus för vädring."
    ),
    "start_favourable": (
        "Förhållandena utomhus är gynnsamma för vädring den här timmen."
    ),
    "start_favourable_unchecked": (
        "Förhållandena utomhus är gynnsamma för vädring den här timmen, så långt det "
        "har gått att kontrollera."
    ),
    "start_less_favourable": (
        "Förhållandena utomhus är mindre gynnsamma för vädring den här timmen: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Förhållandena utomhus är ogynnsamma för vädring den här timmen: {reasons}."
    ),
    "start_unknown": (
        "För få data för att bedöma förhållandena utomhus den här timmen: {reasons}."
    ),
    "best": "Bästa förhållandena utomhus i prognosen: {window}.",
    "earlier": "Gynnsamt dessförinnan: {window}.",
    "now_until": "nu till kl. {time}",
    "none": (
        "Det finns ingen gynnsam tid mellan {start} och {end} i prognosen, som "
        "slutar {day} kl. {time}."
    ),
    "none_uncertain": (
        "Ingen gynnsam tid mellan {start} och {end} hittades, men prognosen, som "
        "slutar {day} kl. {time}, har för få data för att utesluta att det finns en."
    ),
    "none_later": (
        "Det finns ingen senare gynnsam tid mellan {start} och {end} i prognosen, "
        "som slutar {day} kl. {time}."
    ),
    "none_later_uncertain": (
        "Ingen senare gynnsam tid mellan {start} och {end} hittades, men prognosen, "
        "som slutar {day} kl. {time}, har för få data för att utesluta att det "
        "finns en."
    ),
    "missing_forecast": "prognosen täcker inte timmen",
    "outdoors_only": (
        "Det här gäller bara uteluften och säger inte om dina rum behöver vädras."
    ),
    "pm25": "PM2.5-halt utomhus på {value}",
    "cold_air": "{value} ute, under din nedre temperaturgräns på {minimum}",
    "minimum_raised": "{minimum}, höjd från {configured} utifrån din feedback",
    "heat": "{value} ute, hett",
    "name_pm25": "PM2.5 utomhus",
    "check_precipitation": "nederbörd",
    "brief_good_air": "Bra uteluft",
    "brief_good": "Bra uteluft",
    "brief_dry": "Bra uteluft",
    "brief_until": "Till {time}",
    "brief_until_day": "Till {day} {time}",
    "brief_throughout": "Under hela prognosen",
    "brief_good_day": "Bra {day} {time}",
    "brief_pm25": "PM2.5-halt ute {value}",
    "brief_cold_air": "{value}, under gränsen på {minimum}",
    "brief_heat": "Hett, {value}",
    "brief_check_precipitation": "regn okänt",
    "day_until": "till {end}",
    "day_favourable": "Gynnsamt {times}",
    "day_less_favourable": "Mindre gynnsamt {times}",
}

CREDITS: Catalogue = {
    "adapted": ", med bearbetning av SkyLuma",
    "open_meteo": "Väderdata från Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Väderdata från OpenWeather, via SkyLuma",
    "other": "Väderdata via SkyLuma",
    "uv": "UV-index från CAMS via Open-Meteo.com (CC BY 4.0)",
    "air_quality": "Luftkvalitetsprognos från CAMS via Open-Meteo.com (CC BY 4.0)",
    "environment": (
        "Prognos för luftkvalitet, UV och pollen från CAMS via Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Pollennivåerna är SkyLumas egna, beräknade från prognosens dygnsmedelvärde "
        "med MeteoSwiss klasser: en modelluppskattning, inte en mätning och inte en "
        "officiell varning."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Plats",
)

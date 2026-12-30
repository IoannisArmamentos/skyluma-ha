"""SkyLuma in Norwegian Bokmål."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Luft ut en kort stund: {indoor}, {outdoor}, og {temperature}.",
    "do_not_ventilate": "Unngå lufting på grunn av {causes}: {facts}.",
    "no_action_needed": "Du trenger ikke å lufte: {indoor}.",
    "no_recommendation": (
        "Ingen anbefaling: {indoor}, men prognosen for PM2.5 ute er {value} μg/m³, "
        "mellom grensen for ren luft ({clean}) og grensen for forurenset luft "
        "({polluted})."
    ),
    "ventilate_humidity": (
        "Luft ut en kort stund: {humidity}, {moisture}, {outdoor}, og {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Unngå lufting fordi uteluften er fuktig: {humidity}, og {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Ingen anbefaling: {humidity}, men lufting ville knapt senke den, fordi "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Ingen anbefaling: {indoor}, men lufting ville slippe inn varme, fordi "
        "{heat}.{moderate} Begrens kilden til partiklene om du kan, og bruk "
        "kjøkkenvifte eller luftrenser hvis du har det."
    ),
    "too_hot_for_humidity": (
        "Unngå lufting på grunn av varmen ute: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, høyere enn i rommet ({room} {unit})",
    "hotter_than_last": "{outside}, og siste måling i rommet var {room} {unit}",
    "hot_room_unknown": (
        "{outside} (grense: minst {limit}), og den nåværende romtemperaturen er ukjent"
    ),
    "outside_estimate": "utetemperaturen er anslått til {value} {unit}",
    "outside_forecast": "prognosen for utetemperaturen er {value} {unit}",
    "and_moderate": (
        " Prognosen for PM2.5 ute er {value} μg/m³, over grensen for ren luft "
        "({clean})."
    ),
    "insufficient_data": "Ikke nok data til en anbefaling: {problems}.",
    "and": " og ",
    "next_problem": "; ",
    "indoor_pm25": "PM2.5 inne er {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": ("prognosen for PM2.5 ute er {value} μg/m³ ({comparison} {limit})"),
    "outdoor_temperature_estimate": (
        "utetemperaturen er anslått til {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "prognosen for utetemperaturen er {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "luftfuktigheten inne er {value} % ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "luftfuktigheten inne er {value} % (anbefalingen startet ved {limit} og "
        "avsluttes under {end})"
    ),
    "drier": "uteluften inneholder {value} g/m³ mindre fukt ({comparison} {limit})",
    "more_humid": "uteluften inneholder {value} g/m³ mer fukt ({comparison} {limit})",
    "hardly_drier": (
        "uteluften inneholder bare {value} g/m³ mindre fukt ({comparison} {limit})"
    ),
    "similar_moisture": "uteluften inneholder omtrent like mye fukt",
    "not_drier": "uteluften inneholder minst like mye fukt",
    "limit_raised": "{limit}, hevet fra {configured} etter tilbakemeldingene dine",
    "at_or_above": "grense: minst",
    "at_or_below": "grense: høyst",
    "below": "under grensen på",
    "at_least": "grense: minst",
    "cause_outdoor_pm25_high": "luftforurensningen ute",
    "cause_outdoor_temperature_too_low": "den lave utetemperaturen",
    "name_indoor_pm25": "PM2.5 inne",
    "name_indoor_temperature": "innetemperaturen",
    "name_indoor_humidity": "luftfuktigheten inne",
    "name_outdoor_humidity": "luftfuktigheten ute",
    "name_outdoor_pm25": "PM2.5 ute",
    "name_outdoor_temperature": "utetemperaturen",
    "unusable": "{name} {status}",
    "unusable_because": "{name} {status} ({why})",
    "status_missing": "mangler",
    "status_stale": "er utdatert",
    "status_invalid": "er ugyldig",
    "why_not_configured": (
        "ingen sensor er valgt; velg en under «Konfigurer» på integrasjonssiden"
    ),
    "why_entity_not_found": "den valgte sensoren finnes ikke",
    "why_entity_removed": (
        "den valgte sensoren er fjernet; velg en annen under «Konfigurer»"
    ),
    "why_entity_disabled": (
        "den valgte sensoren er deaktivert; aktiver den eller velg en annen under "
        "«Konfigurer»"
    ),
    "why_entity_replaced": (
        "den valgte sensoren er erstattet av en annen entitet; bekreft eller endre "
        "den under «Konfigurer»"
    ),
    "why_unavailable": "sensoren er utilgjengelig",
    "why_unknown": "sensoren har ingen verdi ennå",
    "why_no_data": "SkyLuma har ikke levert data",
    "why_value_not_reported": "SkyLuma oppgir ingen verdi",
    "why_period_not_covered": "prognosen dekker ikke tidspunktet nå",
    "why_not_numeric": "verdien er ikke et tall",
    "why_unsupported_unit": "måleenheten støttes ikke",
    "why_out_of_range": "verdien er usannsynlig",
    "why_future_timestamp": "tidspunktet for verdien ligger i framtiden",
    "why_too_old": "den siste verdien er for gammel",
    "moisture_less": (
        " Uteluften inneholder mindre fukt enn inneluften ({outdoor} mot "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Uteluften inneholder minst like mye fukt som inneluften ({outdoor} mot "
        "{indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 inne blir ikke målt.",
    "humidity_not_checked": " Luftfuktigheten inne ble ikke sjekket: {problems}.",
    "room_not_checked": (
        " Det kunne ikke sjekkes om det er mye kjøligere i rommet enn i varmen ute: "
        "{problem}."
    ),
    "drier_but_cold": (
        " Luftfuktigheten inne er høy, og uteluften inneholder mindre fukt, men det "
        "er kaldere ute enn minimumstemperaturen din."
    ),
    "brief_ventilate": "Høy PM2.5 inne · {indoor} μg/m³",
    "brief_no_action_needed": "Lav PM2.5 inne · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 ute · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Høy PM2.5 ute · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "For kaldt ute · {temperature}",
    "brief_room_unchecked": "PM2.5 inne {indoor} μg/m³ · Ukjent temperatur",
    "brief_too_hot_for_pm25": "PM2.5 inne {indoor} μg/m³ · Varmt ute",
    "brief_outdoor_temperature_too_high": "For varmt ute · {temperature}",
    "brief_ventilate_humidity": "Høy luftfuktighet inne · {humidity} %",
    "brief_continuing": "Fortsatt forhøyet fuktighet inne · {humidity} %",
    "brief_outdoor_air_more_humid": "Fuktigere ute enn inne",
    "brief_outdoor_air_not_drier": "Høy fuktighet inne · Ikke klart tørrere ute",
    "brief_humidity_acceptable": "Luftfuktigheten inne er ikke høy · {humidity} %",
    "brief_humidity_not_checked": "Lav PM2.5 inne · Fuktighet ikke sjekket",
    "brief_both": "Høy PM2.5 ute · For kaldt",
    "brief_more": "{problem} · {count} til",
    "brief_missing": "Ingen data for {name}",
    "brief_stale": "Utdaterte data for {name}",
    "brief_invalid": "Ugyldige data for {name}",
    "brief_not_configured": "Ingen sensor for {name}",
    "brief_entity_not_found": "Fant ikke sensoren for {name}",
    "brief_entity_removed": "Sensoren for {name} er fjernet",
    "brief_entity_disabled": "Sensoren for {name} er deaktivert",
    "brief_entity_replaced": "Sensoren for {name} er erstattet",
    "brief_name_outdoor_temperature": "utetemperaturen",
    "brief_name_indoor_temperature": "innetemperaturen",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo har ikke levert data",
    "why_value_not_reported": "Open-Meteo oppgir ingen verdi",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": ("Ingen værprognose er i bruk, så klestørk ute kan ikke vurderes."),
    "start_favourable": (
        "Gunstig å henge ut klær nå: alle sjekkene for de neste {hours} timene er i "
        "orden."
    ),
    "start_favourable_unchecked": (
        "Gunstig å henge ut klær nå, så langt det kunne sjekkes: ingen av sjekkene "
        "som ble gjort for de neste {hours} timene, taler imot."
    ),
    "start_less_favourable": "Mindre gunstig å henge ut klær nå: {reasons}.",
    "start_unfavourable": "Ugunstig å henge ut klær nå: {reasons}.",
    "start_unknown": (
        "Ikke nok data til å vurdere om det er gunstig å henge ut klær nå: {reasons}."
    ),
    "current_differs": (
        "Denne timen alene er {level}, men klærne trenger {hours} egnede timer på rad."
    ),
    "best": "Beste tid i prognosen: {window}, {level}.",
    "best_because": "Beste tid i prognosen: {window}, {level} ({reasons}).",
    "first_favourable": "Første gunstige tid: {window}.",
    "earlier": "Før det: {window}, {level}.",
    "earlier_because": "Før det: {window}, {level} ({reasons}).",
    "none": (
        "Prognosen, som slutter {day} kl. {time}, har ingen egnet tid på minst "
        "{hours} timer mellom kl. {start} og {end}."
    ),
    "none_uncertain": (
        "Fant ingen egnet tid på minst {hours} timer mellom kl. {start} og {end}, men "
        "prognosen, som slutter {day} kl. {time}, har ikke nok data til å utelukke at "
        "det finnes en."
    ),
    "limits": "Viktigste begrensninger: {reasons}.",
    "not_checked": "Ikke sjekket: {checks}.",
    "later": "{reason}, fra kl. {time}",
    "next_reason": "; ",
    "and": " og ",
    "now_until": "fra nå til kl. {time} (heng ut senest kl. {last})",
    "now_until_day": "fra nå til {day} kl. {time}",
    "range": "{day} kl. {start}–{end}",
    "today": "i dag",
    "tomorrow": "i morgen",
    "weekdays": "mandag,tirsdag,onsdag,torsdag,fredag,lørdag,søndag",
    "level_favourable": "gunstig",
    "level_less_favourable": "mindre gunstig",
    "level_unfavourable": "ugunstig",
    "level_unknown": "ikke vurdert",
    "condition": "{condition} i prognosen",
    "freezing_air": "lufttemperatur {value}, klærne ville fryse",
    "cold_air": "lufttemperatur {value}, klær tørker sakte",
    "too_wet": "for vått ({detail})",
    "rain_chance": "{chance} % sannsynlighet for nedbør",
    "rain_amount": "opptil {amount} per time",
    "rain_trace": "under {amount} per time",
    "less_than": "<{amount}",
    "wind": "vind {value}",
    "calm": "lite vind ({value})",
    "gusts": "vindkast {value}",
    "humidity": "luftfuktighet {value} %",
    "near_dew": "høyst {value} mellom lufttemperatur og duggpunkt",
    "low_sun": "lite solskinn ({value} W/m²)",
    "dark": "mørkt ute",
    "outside_suggested_hours": "utenfor tidsrommet kl. {start}–{end}",
    "missing": "mangler data for {name}",
    "missing_forecast": "prognosen dekker ikke alle de neste {hours} timene",
    "name_temperature": "temperatur",
    "name_precipitation": "nedbør",
    "name_wind": "vind",
    "name_humidity": "luftfuktighet",
    "check_condition": "værtype",
    "check_gusts": "vindkast",
    "check_dew_point": "duggpunkt",
    "check_solar_radiation": "solskinn",
    "check_daylight": "dagslys",
    "type_thunderstorm": "torden",
    "type_thunderstorm_hail": "torden med hagl",
    "type_freezing_rain": "underkjølt regn",
    "type_freezing_drizzle": "underkjølt yr",
    "type_snow": "snø",
    "type_snow_showers": "snøbyger",
    "type_sleet": "sludd",
    "type_tornado": "tornado",
    "type_ash": "vulkansk aske",
    "type_squall": "kraftige vindkast",
    "type_smoke": "røyk",
    "type_dust": "støv eller sand",
    "brief": "{reason} · {detail}",
    "brief_dry": "Opphold",
    "brief_good": "Gode forhold",
    "brief_hours": "{verdict} i {hours} timer",
    "brief_unchecked": "{verdict}, {check} ikke sjekket",
    "brief_unchecked_several": "{verdict}, {count} ikke sjekket",
    "brief_check_condition": "værtype",
    "brief_check_gusts": "vindkast",
    "brief_check_dew_point": "duggpunkt",
    "brief_check_solar_radiation": "sol",
    "brief_check_daylight": "dagslys",
    "brief_no_forecast": "Ingen oppdatert prognose",
    "brief_missing": "mangler data for {name}",
    "brief_missing_several": "Ufullstendig prognose",
    "brief_name_precipitation": "regn",
    "brief_thunderstorm": "Torden",
    "brief_rain": "Regn",
    "brief_rain_risk": "Fare for regn",
    "brief_freezing_air": "Frost",
    "brief_cold_air": "Kjølig",
    "brief_wind": "Sterk vind",
    "brief_calm": "Lite vind",
    "brief_gusts": "Sterke vindkast",
    "brief_too_humid": "For fuktig",
    "brief_humidity": "Fuktig",
    "brief_near_dew": "Nær duggpunktet",
    "brief_low_sun": "Lite sol",
    "brief_dark": "Mørkt ute",
    "brief_dark_later": "Mørkt",
    "brief_too_early": "For tidlig",
    "brief_too_late": "For sent i dag",
    "brief_none": "Ingen egnet tid i prognosen",
    "brief_none_uncertain": "Fant ingen tid · Ufullstendig prognose",
    "brief_this_hour": "{reason} denne timen",
    "brief_at": "{reason} kl. {time}",
    "brief_start_by": "Heng ut senest {time}",
    "brief_better_from": "Bedre fra {time}",
    "brief_better_at": "Bedre kl. {time}",
    "brief_better_day": "Bedre {day} {time}",
    "brief_good_from": "Bra fra {time}",
    "brief_good_at": "Bra kl. {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "OK fra {time}",
    "brief_ok_at": "OK kl. {time}",
    "brief_ok_day": "OK {day} {time}",
    "day_start_between": "Heng ut mellom {first} og {last}",
    "day_start_by": "Heng ut senest {last}",
    "day_start_at": "Heng ut kl. {last}",
    "day_dry": "Opphold",
    "day_hardly_wet": "Liten fare for regn",
    "day_not_ideal": "Ikke ideelt: {reasons}",
    "day_unchecked": "{checks} ikke sjekket",
    "day_range": "{start}–{end}",
    "day_until": "Til {end}",
    "day_two": "{first} og {second}",
    "day_until_two": "{first}, så {second}",
    "air_quality": "{category} luftkvalitet ({scale})",
    "scale_european": "europeisk indeks",
    "scale_us": "amerikansk indeks",
    "category_poor": "dårlig",
    "category_very-poor": "svært dårlig",
    "category_extremely-poor": "ekstremt dårlig",
    "category_unhealthy": "usunn",
    "category_very-unhealthy": "svært usunn",
    "category_hazardous": "farlig",
    "check_air_quality": "luftkvalitet",
    "brief_check_air_quality": "luftkvalitet",
    "brief_air_quality": "Dårlig luftkvalitet",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Ingen værprognose er i bruk, så været for motorsykkelkjøring kan ikke "
        "vurderes."
    ),
    "start_favourable": (
        "Gunstig vær for motorsykkelkjøring nå: alle sjekkene for den neste timen er "
        "i orden."
    ),
    "start_favourable_unchecked": (
        "Gunstig vær for motorsykkelkjøring nå, så langt det kunne sjekkes: ingen av "
        "sjekkene som ble gjort for den neste timen, taler imot."
    ),
    "start_less_favourable": (
        "Mindre gunstig vær for motorsykkelkjøring nå: {reasons}."
    ),
    "start_unfavourable": "Ugunstig vær for motorsykkelkjøring nå: {reasons}.",
    "start_unknown": (
        "Ikke nok data til å vurdere været for motorsykkelkjøring nå: {reasons}."
    ),
    "current_differs": (
        "Denne timen alene er {level}, men en tur på en time strekker seg inn i den "
        "neste."
    ),
    "wind_and_gusts": "Ventet vind opptil {wind}, med vindkast opptil {gusts}.",
    "wind_only": "Ventet vind opptil {wind}.",
    "gusts_unknown": "Vindkastene er ukjente og kan være sterkere.",
    "none": (
        "Prognosen, som slutter {day} kl. {time}, har ingen egnet tid på minst én "
        "time mellom kl. {start} og {end}."
    ),
    "none_uncertain": (
        "Fant ingen egnet tid på minst én time mellom kl. {start} og {end}, men "
        "prognosen, som slutter {day} kl. {time}, har ikke nok data til å utelukke at "
        "det finnes en."
    ),
    "now_until": "fra nå til kl. {time} (start senest kl. {last})",
    "latest_start": "Start senest {time} for å få en time med gunstig vær.",
    "too_wet": "{detail}",
    "frostbite": "føles som {value}, høy risiko for frostskader",
    "heat": "føles som {value}, varmt for motorsykkelkjøring",
    "cold_air": "lufttemperatur {value}, kaldt for motorsykkelkjøring",
    "near_freezing": "lufttemperatur nær eller under frysepunktet ({value})",
    "ice_possible": (
        "fare for is: lufttemperatur {value} og nedbør i prognosen for nå eller de "
        "tre foregående timene"
    ),
    "rain_uncertain": "værtypen er regn, men det er knapt ventet nedbør",
    "wind_gusts_unknown": "vind {value} med ukjente vindkast, som kan være sterkere",
    "recent_rain": "nedbør i prognosen for timene før",
    "visibility": "sikt {value}",
    "missing_forecast": "prognosen dekker ikke hele den neste timen",
    "check_visibility": "sikt",
    "check_recent_rain": "nedbør i timene før",
    "type_fog": "tåke",
    "type_mist": "tåkedis",
    "brief_good": "Liten fare for regn",
    "brief_wind": "Sterk vind",
    "brief_wind_gusts_unknown": "Ukjente vindkast",
    "brief_wind_up_to": "Vind {wind}",
    "brief_wind_only": "Vind {wind}, ukjente vindkast",
    "brief_gusts_up_to": "Vindkast {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "day_time": "{day} {time}",
    "brief_start_by": "Start senest {time}",
    "brief_improves_from": "Bedring fra {time}",
    "brief_improves_at": "Bedring kl. {time}",
    "brief_improves_day": "Bedring {day} {time}",
    "brief_check_visibility": "sikt",
    "brief_check_recent_rain": "nylig regn",
    "brief_frostbite": "Ekstrem kulde",
    "brief_heat": "Varmt",
    "brief_cold_air": "Kaldt",
    "brief_near_freezing": "Nær frysepunktet",
    "brief_ice_possible": "Fare for is",
    "brief_rain_uncertain": "Usikkert om regn",
    "brief_below_freezing": "Frost",
    "brief_recent_rain": "Nylig regn",
    "brief_visibility": "Dårlig sikt",
    "day_gusts": "Vindkast opptil {gusts}",
    "day_wind_only": "Vind opptil {wind}, ukjente vindkast",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Ingen værprognose er i bruk, så forholdene ute for lufting kan ikke vurderes."
    ),
    "start_favourable": "Forholdene ute er gunstige for lufting denne timen.",
    "start_favourable_unchecked": (
        "Forholdene ute er gunstige for lufting denne timen, så langt de kunne sjekkes."
    ),
    "start_less_favourable": (
        "Forholdene ute er mindre gunstige for lufting denne timen: {reasons}."
    ),
    "start_unfavourable": (
        "Forholdene ute er ugunstige for lufting denne timen: {reasons}."
    ),
    "start_unknown": (
        "Ikke nok data til å vurdere forholdene ute denne timen: {reasons}."
    ),
    "best": "Beste forhold ute i prognosen: {window}.",
    "earlier": "Gunstig før det: {window}.",
    "now_until": "fra nå til kl. {time}",
    "none": (
        "Prognosen, som slutter {day} kl. {time}, har ingen gunstig tid mellom "
        "kl. {start} og {end}."
    ),
    "none_uncertain": (
        "Fant ingen gunstig tid mellom kl. {start} og {end}, men prognosen, som "
        "slutter {day} kl. {time}, har ikke nok data til å utelukke at det finnes en."
    ),
    "none_later": (
        "Prognosen, som slutter {day} kl. {time}, har ingen senere gunstig tid mellom "
        "kl. {start} og {end}."
    ),
    "none_later_uncertain": (
        "Fant ingen senere gunstig tid mellom kl. {start} og {end}, men prognosen, "
        "som slutter {day} kl. {time}, har ikke nok data til å utelukke at det finnes "
        "en."
    ),
    "missing_forecast": "prognosen dekker den ikke",
    "outdoors_only": (
        "Dette gjelder bare uteluften, ikke om rommene dine trenger lufting."
    ),
    "pm25": "PM2.5 ute på {value}",
    "cold_air": "{value} ute, under minimumstemperaturen din på {minimum}",
    "minimum_raised": (
        "{minimum}, hevet fra {configured} etter tilbakemeldingene dine"
    ),
    "heat": "varmt ute, {value}",
    "name_pm25": "PM2.5 ute",
    "check_precipitation": "nedbør",
    "brief_good_air": "God uteluft",
    "brief_good": "God uteluft",
    "brief_dry": "God uteluft",
    "brief_until": "Til {time}",
    "brief_until_day": "Til {day} {time}",
    "brief_throughout": "Gjennom hele prognosen",
    "brief_good_day": "Bra {day} {time}",
    "brief_pm25": "PM2.5 ute {value}",
    "brief_cold_air": "{value}, under minimum på {minimum}",
    "brief_heat": "Varmt, {value}",
    "brief_check_precipitation": "regn",
    "day_until": "til {end}",
    "day_favourable": "Gunstig {times}",
    "day_less_favourable": "Mindre gunstig {times}",
}

CREDITS: Catalogue = {
    "adapted": ", tilpasset av SkyLuma",
    "open_meteo": "Værdata fra Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Værdata fra OpenWeather, levert gjennom SkyLuma",
    "other": "Værdata levert gjennom SkyLuma",
    "uv": "UV-indeks fra CAMS via Open-Meteo.com (CC BY 4.0)",
    "air_quality": "Luftkvalitetsprognose fra CAMS via Open-Meteo.com (CC BY 4.0)",
    "environment": (
        "Prognose for luftkvalitet, UV og pollen fra CAMS via Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Pollennivåene er SkyLumas egne, ut fra prognosens døgngjennomsnitt og "
        "klassene til MeteoSwiss: et modellanslag, ikke en måling og ikke et "
        "offisielt varsel."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Sted",
)

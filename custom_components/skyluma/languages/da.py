"""SkyLuma in Danish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Luft kort ud: {indoor}, {outdoor}, og {temperature}.",
    "do_not_ventilate": (
        "Undgå at lufte ud, fordi {causes}. Vurderingen bygger på, at {facts}."
    ),
    "no_action_needed": "Du behøver ikke at lufte ud, da {indoor}.",
    "no_recommendation": (
        "Ingen anbefaling: {indoor}, men PM2.5-niveauet udendørs er {value} μg/m³ "
        "ifølge prognosen, mellem grænsen for ren luft ({clean}) og grænsen for "
        "forurenet luft ({polluted})."
    ),
    "ventilate_humidity": (
        "Luft kort ud: {humidity}, {moisture}, {outdoor}, og {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Undgå at lufte ud på grund af fugtig udeluft: {humidity}, og {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Ingen anbefaling: {humidity}, men udluftning ville næppe sænke den, fordi "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Ingen anbefaling: {indoor}, men udluftning ville lukke varme ind: "
        "{heat}.{moderate} Begræns kilden, hvis du kan, og brug emhætte eller "
        "luftrenser, hvis du har en."
    ),
    "too_hot_for_humidity": (
        "Undgå at lufte ud på grund af varmen udenfor: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, højere end i rummet ({room} {unit})",
    "hotter_than_last": (
        "{outside}, og rummet var på {room} {unit} ved den seneste måling"
    ),
    "hot_room_unknown": (
        "{outside} (ved eller over grænsen på {limit}), og rummets aktuelle "
        "temperatur er ukendt"
    ),
    "outside_estimate": "udetemperaturen anslås til {value} {unit}",
    "outside_forecast": "udetemperaturen er {value} {unit} ifølge prognosen",
    "and_moderate": (
        " PM2.5-niveauet udendørs er {value} μg/m³ ifølge prognosen, over grænsen "
        "for ren luft ({clean})."
    ),
    "insufficient_data": "Ikke nok data til en anbefaling: {problems}.",
    "and": " og ",
    "next_problem": "; ",
    "indoor_pm25": "PM2.5-niveauet indendørs er {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "PM2.5-niveauet udendørs er {value} μg/m³ ifølge prognosen ({comparison} "
        "{limit})"
    ),
    "outdoor_temperature_estimate": (
        "udetemperaturen anslås til {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "udetemperaturen er {value} {unit} ifølge prognosen ({comparison} {limit})"
    ),
    "indoor_humidity": (
        "luftfugtigheden indendørs er {value} % ({comparison} {limit})"
    ),
    "indoor_humidity_continuing": (
        "luftfugtigheden indendørs er {value} % (anbefalingen begyndte ved {limit} "
        "og ophører under {end})"
    ),
    "drier": "udeluften indeholder {value} g/m³ mindre fugt ({comparison} {limit})",
    "more_humid": (
        "udeluften indeholder {value} g/m³ mere fugt ({comparison} {limit})"
    ),
    "hardly_drier": (
        "udeluften kun indeholder {value} g/m³ mindre fugt ({comparison} {limit})"
    ),
    "similar_moisture": "udeluften indeholder omtrent lige så meget fugt",
    "not_drier": "udeluften indeholder mindst lige så meget fugt",
    "limit_raised": "{limit}, hævet fra {configured} ud fra din feedback",
    "at_or_above": "ved eller over grænsen på",
    "at_or_below": "ved eller under grænsen på",
    "below": "under grænsen på",
    "at_least": "grænse: mindst",
    "cause_outdoor_pm25_high": "udeluften er forurenet",
    "cause_outdoor_temperature_too_low": "det er for koldt udenfor",
    "name_indoor_pm25": "PM2.5 indendørs",
    "name_indoor_temperature": "indetemperatur",
    "name_indoor_humidity": "luftfugtighed indendørs",
    "name_outdoor_humidity": "luftfugtighed udendørs",
    "name_outdoor_pm25": "PM2.5 udendørs",
    "name_outdoor_temperature": "udetemperatur",
    "unusable": "{status} for {name}",
    "unusable_because": "{status} for {name} ({why})",
    "status_missing": "manglende værdier",
    "status_stale": "forældede værdier",
    "status_invalid": "ugyldige værdier",
    "why_not_configured": (
        "der er ikke valgt nogen sensor; vælg en under “Konfigurér” på "
        "integrationens side"
    ),
    "why_entity_not_found": "den valgte sensor findes ikke",
    "why_entity_removed": (
        "den valgte sensor er blevet fjernet; vælg en anden under “Konfigurér”"
    ),
    "why_entity_disabled": (
        "den valgte sensor er deaktiveret; aktivér den, eller vælg en anden under "
        "“Konfigurér”"
    ),
    "why_entity_replaced": (
        "den valgte sensor er blevet erstattet af en anden entitet; bekræft eller "
        "skift den under “Konfigurér”"
    ),
    "why_unavailable": "sensoren er utilgængelig",
    "why_unknown": "sensoren har ingen værdi endnu",
    "why_no_data": "SkyLuma har ikke leveret nogen",
    "why_value_not_reported": "SkyLuma oplyser ingen værdi",
    "why_period_not_covered": "prognosen dækker ikke det aktuelle tidspunkt",
    "why_not_numeric": "værdien er ikke et tal",
    "why_unsupported_unit": "måleenheden understøttes ikke",
    "why_out_of_range": "værdien er urealistisk",
    "why_future_timestamp": "værdiens tidspunkt ligger i fremtiden",
    "why_too_old": "den seneste værdi er for gammel",
    "moisture_less": (
        " Udeluften indeholder mindre fugt end indeluften ({outdoor} mod {indoor} "
        "g/m³)."
    ),
    "moisture_no_less": (
        " Udeluften indeholder mindst lige så meget fugt som indeluften ({outdoor} "
        "mod {indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 måles ikke indendørs.",
    "humidity_not_checked": (
        " Luftfugtigheden indendørs er ikke kontrolleret: {problems}."
    ),
    "room_not_checked": (
        " Det kunne ikke kontrolleres, om rummet er meget køligere end udeluften: "
        "{problem}."
    ),
    "drier_but_cold": (
        " Luftfugtigheden indendørs er høj, og udeluften indeholder mindre fugt, men "
        "det er koldere udenfor end din nedre temperaturgrænse."
    ),
    "brief_ventilate": "Højt PM2.5-niveau inde · {indoor} μg/m³",
    "brief_no_action_needed": "Lavt PM2.5-niveau inde · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5-niveau ude · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Højt PM2.5-niveau ude · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "For koldt ude · {temperature}",
    "brief_room_unchecked": "Inde: PM2.5 {indoor} μg/m³ · Temperatur ukendt",
    "brief_too_hot_for_pm25": "PM2.5 inde {indoor} μg/m³ · Meget varmt ude",
    "brief_outdoor_temperature_too_high": "For varmt ude · {temperature}",
    "brief_ventilate_humidity": "Høj luftfugtighed inde · {humidity} %",
    "brief_continuing": "Stadig forhøjet luftfugtighed inde · {humidity} %",
    "brief_outdoor_air_more_humid": "Fugtigere ude end inde",
    "brief_outdoor_air_not_drier": "Høj luftfugtighed inde · Ude ikke klart tørrere",
    "brief_humidity_acceptable": "Luftfugtigheden inde er ikke høj · {humidity} %",
    "brief_humidity_not_checked": "Lavt PM2.5-niveau inde · Luftfugtighed ukendt",
    "brief_both": "Højt PM2.5-niveau ude · For koldt",
    "brief_more": "{problem} · {count} til",
    "brief_missing": "Ingen værdier for {name}",
    "brief_stale": "Gamle værdier for {name}",
    "brief_invalid": "Ugyldige værdier for {name}",
    "brief_not_configured": "Ingen sensor for {name}",
    "brief_entity_not_found": "Kan ikke finde sensoren for {name}",
    "brief_entity_removed": "Fjernet sensor for {name}",
    "brief_entity_disabled": "Deaktiveret sensor for {name}",
    "brief_entity_replaced": "Erstattet sensor for {name}",
    "brief_name_outdoor_temperature": "udetemperatur",
    "brief_name_indoor_temperature": "indetemperatur",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo har ikke leveret nogen",
    "why_value_not_reported": "Open-Meteo oplyser ingen værdi",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Der er ingen aktuel vejrprognose, så det kan ikke vurderes, om vejret egner "
        "sig til at tørre vasketøj udendørs."
    ),
    "start_favourable": (
        "Gunstigt at hænge vasketøj ud nu: alle betingelser er opfyldt i de næste "
        "{hours} timer."
    ),
    "start_favourable_unchecked": (
        "Gunstigt at hænge vasketøj ud nu, så vidt det kunne kontrolleres: intet af "
        "det, der er kontrolleret for de næste {hours} timer, taler imod."
    ),
    "start_less_favourable": "Mindre gunstigt at hænge vasketøj ud nu: {reasons}.",
    "start_unfavourable": "Ugunstigt at hænge vasketøj ud nu: {reasons}.",
    "start_unknown": (
        "Ikke nok data til at vurdere, om det er gunstigt at hænge vasketøj ud nu: "
        "{reasons}."
    ),
    "current_differs": (
        "Denne time er i sig selv {level}, men vasketøjet kræver {hours} egnede timer "
        "i træk."
    ),
    "best": "Bedste tid i prognosen: {window}, {level}.",
    "best_because": "Bedste tid i prognosen: {window}, {level} ({reasons}).",
    "first_favourable": "Første gunstige tid: {window}.",
    "earlier": "Tidligere mulighed: {window}, {level}.",
    "earlier_because": "Tidligere mulighed: {window}, {level} ({reasons}).",
    "none": (
        "Der er ingen egnet tid på mindst {hours} timer mellem {start} og {end} i "
        "prognosen, som slutter {day} kl. {time}."
    ),
    "none_uncertain": (
        "Der blev ikke fundet nogen egnet tid på mindst {hours} timer mellem {start} "
        "og {end}, men prognosen, som slutter {day} kl. {time}, har ikke data nok til "
        "at udelukke, at der er en."
    ),
    "limits": "Vigtigste begrænsninger: {reasons}.",
    "not_checked": "Ikke kontrolleret: {checks}.",
    "later": "{reason}, fra kl. {time}",
    "next_reason": "; ",
    "and": " og ",
    "now_until": "nu til kl. {time} (hæng ud senest {last})",
    "now_until_day": "nu til {day} kl. {time}",
    "range": "{day} kl. {start}–{end}",
    "today": "i dag",
    "tomorrow": "i morgen",
    "weekdays": "mandag,tirsdag,onsdag,torsdag,fredag,lørdag,søndag",
    "level_favourable": "gunstig",
    "level_less_favourable": "mindre gunstig",
    "level_unfavourable": "ugunstig",
    "level_unknown": "ikke vurderet",
    "condition": "{condition} i prognosen",
    "freezing_air": "lufttemperatur {value}, vasketøj ville fryse",
    "cold_air": "lufttemperatur {value}, vasketøj tørrer langsomt",
    "too_wet": "for vådt ({detail})",
    "rain_chance": "{chance} % sandsynlighed for nedbør",
    "rain_amount": "op til {amount} pr. time",
    "rain_trace": "under {amount} pr. time",
    "less_than": "<{amount}",
    "wind": "vind {value}",
    "calm": "svag vind ({value})",
    "gusts": "vindstød {value}",
    "humidity": "luftfugtighed {value} %",
    "near_dew": "luften er inden for {value} af dugpunktet",
    "low_sun": "lidt solskin ({value} W/m²)",
    "dark": "mørkt udenfor",
    "outside_suggested_hours": "uden for tidsrummet {start}–{end}",
    "missing": "data mangler for {name}",
    "missing_forecast": "prognosen dækker ikke alle de næste {hours} timer",
    "name_temperature": "temperatur",
    "name_precipitation": "nedbør",
    "name_wind": "vind",
    "name_humidity": "luftfugtighed",
    "check_condition": "vejrtype",
    "check_gusts": "vindstød",
    "check_dew_point": "dugpunkt",
    "check_solar_radiation": "solskin",
    "check_daylight": "dagslys",
    "type_thunderstorm": "torden",
    "type_thunderstorm_hail": "torden med hagl",
    "type_freezing_rain": "isslag",
    "type_freezing_drizzle": "isslag med støvregn",
    "type_snow": "sne",
    "type_snow_showers": "snebyger",
    "type_sleet": "slud",
    "type_tornado": "skypumpe",
    "type_ash": "vulkansk aske",
    "type_squall": "vindbyger",
    "type_smoke": "røg",
    "type_dust": "støv eller sand",
    "brief": "{reason} · {detail}",
    "brief_dry": "Tørvejr",
    "brief_good": "Godt",
    "brief_hours": "{verdict} i {hours} timer",
    "brief_unchecked": "{verdict}, {check}",
    "brief_unchecked_several": "{verdict}, {count} ukendte værdier",
    "brief_check_condition": "vejrtype ukendt",
    "brief_check_gusts": "vindstød ukendte",
    "brief_check_dew_point": "dugpunkt ukendt",
    "brief_check_solar_radiation": "solskin ukendt",
    "brief_check_daylight": "dagslys ukendt",
    "brief_no_forecast": "Ingen aktuel prognose",
    "brief_missing": "Data mangler for {name}",
    "brief_missing_several": "Ufuldstændig prognose",
    "brief_name_precipitation": "regn",
    "brief_thunderstorm": "Torden",
    "brief_rain": "Regn",
    "brief_rain_risk": "Risiko for regn",
    "brief_freezing_air": "Frost",
    "brief_cold_air": "Køligt",
    "brief_wind": "Kraftig vind",
    "brief_calm": "Svag vind",
    "brief_gusts": "Kraftige vindstød",
    "brief_too_humid": "For fugtigt",
    "brief_humidity": "Fugtigt",
    "brief_near_dew": "Fugtig luft",
    "brief_low_sun": "Lidt sol",
    "brief_dark": "Mørkt udenfor",
    "brief_dark_later": "Mørkt",
    "brief_too_early": "For tidligt",
    "brief_too_late": "For sent i dag",
    "brief_none": "Ingen egnet tid i prognosen",
    "brief_none_uncertain": "Ingen tid fundet · Ufuldstændig prognose",
    "brief_this_hour": "{reason} i denne time",
    "brief_at": "{reason} kl. {time}",
    "brief_start_by": "Hæng ud senest {time}",
    "brief_better_from": "Bedre fra {time}",
    "brief_better_at": "Bedre kl. {time}",
    "brief_better_day": "Bedre {day} {time}",
    "brief_good_from": "Godt fra {time}",
    "brief_good_at": "Godt kl. {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "OK fra {time}",
    "brief_ok_at": "OK kl. {time}",
    "brief_ok_day": "OK {day} {time}",
    "day_start_between": "Hæng ud mellem {first} og {last}",
    "day_start_by": "Hæng ud senest {last}",
    "day_start_at": "Hæng ud kl. {last}",
    "day_dry": "Tørvejr",
    "day_hardly_wet": "Lille risiko for regn",
    "day_not_ideal": "Ikke ideelt: {reasons}",
    "day_unchecked": "{checks}",
    "day_range": "{start}–{end}",
    "day_until": "Indtil {end}",
    "day_two": "{first} og {second}",
    "day_until_two": "{first}, derefter {second}",
    "air_quality": "{category} luftkvalitet ({scale})",
    "scale_european": "europæisk indeks",
    "scale_us": "amerikansk indeks",
    "category_poor": "dårlig",
    "category_very-poor": "meget dårlig",
    "category_extremely-poor": "ekstremt dårlig",
    "category_unhealthy": "usund",
    "category_very-unhealthy": "meget usund",
    "category_hazardous": "farlig",
    "check_air_quality": "luftkvalitet",
    "brief_check_air_quality": "luftkvalitet ukendt",
    "brief_air_quality": "Dårlig luftkvalitet",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Der er ingen aktuel vejrprognose, så vejret til motorcykelkørsel kan ikke "
        "vurderes."
    ),
    "start_favourable": (
        "Gunstigt vejr til motorcykelkørsel nu: alle betingelser er opfyldt i den "
        "næste time."
    ),
    "start_favourable_unchecked": (
        "Gunstigt vejr til motorcykelkørsel nu, så vidt det kunne kontrolleres: intet "
        "af det, der er kontrolleret for den næste time, taler imod."
    ),
    "start_less_favourable": (
        "Mindre gunstigt vejr til motorcykelkørsel nu: {reasons}."
    ),
    "start_unfavourable": "Ugunstigt vejr til motorcykelkørsel nu: {reasons}.",
    "start_unknown": (
        "Ikke nok data til at vurdere vejret til motorcykelkørsel nu: {reasons}."
    ),
    "current_differs": (
        "Denne time er i sig selv {level}, men en tur på en time rækker ind i den "
        "næste."
    ),
    "wind_and_gusts": (
        "Prognosen viser vind op til {wind} og vindstød op til {gusts}."
    ),
    "wind_only": "Prognosen viser vind op til {wind}.",
    "gusts_unknown": "Vindstødene er ukendte og kan være kraftigere.",
    "none": (
        "Der er ingen egnet tid på mindst en time mellem {start} og {end} i "
        "prognosen, som slutter {day} kl. {time}."
    ),
    "none_uncertain": (
        "Der blev ikke fundet nogen egnet tid på mindst en time mellem {start} "
        "og {end}, men prognosen, som slutter {day} kl. {time}, har ikke data nok til "
        "at udelukke, at der er en."
    ),
    "latest_start": "Start senest {time} for at få en time med gunstigt vejr.",
    "now_until": "nu til kl. {time} (start senest {last})",
    "day_time": "{day} {time}",
    "brief_start_by": "Start senest {time}",
    "too_wet": "{detail}",
    "frostbite": "føles som {value}, høj risiko for forfrysninger",
    "heat": "føles som {value}, meget varmt til motorcykelkørsel",
    "cold_air": "lufttemperatur {value}, koldt til motorcykelkørsel",
    "near_freezing": "lufttemperatur tæt på eller under frysepunktet ({value})",
    "ice_possible": (
        "risiko for is: lufttemperatur {value} og nedbør i prognosen nu eller i de "
        "tre timer før"
    ),
    "rain_uncertain": "vejrtypen er regn, men prognosen viser næsten ingen nedbør",
    "wind_gusts_unknown": (
        "vind {value} med ukendte vindstød, som kan være kraftigere"
    ),
    "recent_rain": "nedbør i prognosen for timerne før",
    "visibility": "sigtbarhed {value}",
    "missing_forecast": "prognosen dækker ikke hele den næste time",
    "check_visibility": "sigtbarhed",
    "check_recent_rain": "nedbør i timerne før",
    "type_fog": "tåge",
    "type_mist": "let tåge",
    "brief_good": "Lille risiko for regn",
    "brief_wind": "Kraftig vind",
    "brief_wind_gusts_unknown": "Vindstød ukendte",
    "brief_wind_up_to": "Vind {wind}",
    "brief_wind_only": "Vind {wind}, vindstød ukendte",
    "brief_gusts_up_to": "Vindstød {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Bedring fra {time}",
    "brief_improves_at": "Bedring kl. {time}",
    "brief_improves_day": "Bedring {day} {time}",
    "brief_check_visibility": "sigtbarhed ukendt",
    "brief_check_recent_rain": "tidligere regn ukendt",
    "brief_frostbite": "Ekstrem kulde",
    "brief_heat": "Meget varmt",
    "brief_cold_air": "Koldt",
    "brief_near_freezing": "Tæt på frysepunktet",
    "brief_ice_possible": "Risiko for is",
    "brief_rain_uncertain": "Måske regn",
    "brief_below_freezing": "Frost",
    "brief_recent_rain": "Regn for nylig",
    "brief_visibility": "Dårlig sigtbarhed",
    "day_gusts": "Vindstød op til {gusts}",
    "day_wind_only": "Vind op til {wind}, vindstød ukendte",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Der er ingen aktuel vejrprognose, så forholdene udendørs kan ikke vurderes "
        "med henblik på udluftning."
    ),
    "start_favourable": (
        "Forholdene udendørs er gunstige for udluftning i denne time."
    ),
    "start_favourable_unchecked": (
        "Forholdene udendørs er gunstige for udluftning i denne time, så vidt det "
        "kunne kontrolleres."
    ),
    "start_less_favourable": (
        "Forholdene udendørs er mindre gunstige for udluftning i denne time: {reasons}."
    ),
    "start_unfavourable": (
        "Forholdene udendørs er ugunstige for udluftning i denne time: {reasons}."
    ),
    "start_unknown": (
        "Ikke nok data til at vurdere forholdene udendørs i denne time: {reasons}."
    ),
    "best": "Bedste forhold udendørs i prognosen: {window}.",
    "earlier": "Gunstigt inden da: {window}.",
    "now_until": "nu til kl. {time}",
    "none": (
        "Der er ingen gunstig tid mellem {start} og {end} i prognosen, som slutter "
        "{day} kl. {time}."
    ),
    "none_uncertain": (
        "Der blev ikke fundet nogen gunstig tid mellem {start} og {end}, men "
        "prognosen, som slutter {day} kl. {time}, har ikke data nok til at udelukke, "
        "at der er en."
    ),
    "none_later": (
        "Der er ingen senere gunstig tid mellem {start} og {end} i prognosen, som "
        "slutter {day} kl. {time}."
    ),
    "none_later_uncertain": (
        "Der blev ikke fundet nogen senere gunstig tid mellem {start} og {end}, men "
        "prognosen, som slutter {day} kl. {time}, har ikke data nok til at udelukke, "
        "at der er en."
    ),
    "missing_forecast": "prognosen dækker ikke timen",
    "outdoors_only": (
        "Dette gælder kun udeluften og siger ikke, om dine rum trænger til udluftning."
    ),
    "pm25": "PM2.5-niveau udendørs på {value}",
    "cold_air": "{value} udenfor, under din nedre temperaturgrænse på {minimum}",
    "minimum_raised": "{minimum}, hævet fra {configured} ud fra din feedback",
    "heat": "{value} udenfor, meget varmt",
    "name_pm25": "PM2.5 udendørs",
    "check_precipitation": "nedbør",
    "brief_good_air": "God udeluft",
    "brief_good": "God udeluft",
    "brief_dry": "God udeluft",
    "brief_until": "Indtil {time}",
    "brief_until_day": "Indtil {day} {time}",
    "brief_throughout": "I hele prognosen",
    "brief_good_day": "Godt {day} {time}",
    "brief_pm25": "PM2.5-niveau ude {value}",
    "brief_cold_air": "{value}, under grænsen på {minimum}",
    "brief_heat": "Meget varmt, {value}",
    "brief_check_precipitation": "regn ukendt",
    "day_until": "indtil {end}",
    "day_favourable": "Gunstigt {times}",
    "day_less_favourable": "Mindre gunstigt {times}",
}

CREDITS: Catalogue = {
    "adapted": ", med bearbejdning af SkyLuma",
    "open_meteo": "Vejrdata fra Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Vejrdata fra OpenWeather, via SkyLuma",
    "other": "Vejrdata via SkyLuma",
    "uv": "UV-indeks fra CAMS via Open-Meteo.com (CC BY 4.0)",
    "air_quality": "Luftkvalitetsprognose fra CAMS via Open-Meteo.com (CC BY 4.0)",
    "environment": (
        "Prognose for luftkvalitet, UV og pollen fra CAMS via Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Pollenniveauerne er SkyLumas egne, beregnet ud fra prognosens "
        "døgngennemsnit med MeteoSwiss’ klasser: et modelskøn, ikke en måling og "
        "ikke et officielt varsel."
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

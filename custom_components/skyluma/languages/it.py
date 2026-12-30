"""SkyLuma in Italian."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Arieggia brevemente: {indoor}, {outdoor} e {temperature}.",
    "do_not_ventilate": "Evita di arieggiare a causa {causes}: {facts}.",
    "no_action_needed": "Non serve arieggiare: {indoor}.",
    "no_recommendation": (
        "Nessun consiglio: {indoor}, ma il PM2.5 esterno è previsto a {value} μg/m³, "
        "tra la soglia di aria pulita ({clean}) e la soglia di aria inquinata "
        "({polluted})."
    ),
    "ventilate_humidity": (
        "Arieggia brevemente: {humidity}, {moisture}, {outdoor} e {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Evita di arieggiare perché l’aria esterna è umida: {humidity} e {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Nessun consiglio: {humidity}, ma arieggiare la ridurrebbe ben poco, perché "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Nessun consiglio: {indoor}, ma arieggiando entrerebbe il caldo, perché "
        "{heat}.{moderate} Se puoi, riduci la fonte di inquinamento e usa una cappa "
        "aspirante o un purificatore d’aria, se ne hai uno."
    ),
    "too_hot_for_humidity": (
        "Evita di arieggiare a causa del caldo fuori: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, più alta che nella stanza ({room} {unit})",
    "hotter_than_last": (
        "{outside}, e all’ultima rilevazione la stanza era a {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (soglia raggiunta o superata: {limit}) e la temperatura attuale "
        "della stanza non è nota"
    ),
    "outside_estimate": "la temperatura esterna è stimata a {value} {unit}",
    "outside_forecast": "la temperatura esterna è prevista a {value} {unit}",
    "and_moderate": (
        " Il PM2.5 esterno è previsto a {value} μg/m³, sopra la soglia di aria pulita "
        "({clean})."
    ),
    "insufficient_data": "Dati insufficienti per un consiglio: {problems}.",
    "and": " e ",
    "next_problem": "; ",
    "indoor_pm25": "il PM2.5 interno è a {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "il PM2.5 esterno è previsto a {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "la temperatura esterna è stimata a {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "la temperatura esterna è prevista a {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "l’umidità interna è pari a {value}% ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "l’umidità interna è pari a {value}% (il consiglio è iniziato a {limit} e "
        "termina sotto {end})"
    ),
    "drier": (
        "l’aria esterna contiene {value} g/m³ di umidità in meno ({comparison} {limit})"
    ),
    "more_humid": (
        "l’aria esterna contiene {value} g/m³ di umidità in più ({comparison} {limit})"
    ),
    "hardly_drier": (
        "l’aria esterna contiene solo {value} g/m³ di umidità in meno ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "l’aria esterna contiene più o meno la stessa umidità",
    "not_drier": "l’aria esterna non contiene meno umidità",
    "limit_raised": "{limit}, alzata da {configured} in base al tuo feedback",
    "at_or_above": "soglia raggiunta o superata:",
    "at_or_below": "soglia massima:",
    "below": "sotto la soglia di",
    "at_least": "soglia minima:",
    "cause_outdoor_pm25_high": "dell’inquinamento dell’aria esterna",
    "cause_outdoor_temperature_too_low": "del freddo fuori",
    "name_indoor_pm25": "il PM2.5 interno",
    "name_indoor_temperature": "la temperatura interna",
    "name_indoor_humidity": "l’umidità interna",
    "name_outdoor_humidity": "l’umidità esterna",
    "name_outdoor_pm25": "il PM2.5 esterno",
    "name_outdoor_temperature": "la temperatura esterna",
    "unusable": "{status} per {name}",
    "unusable_because": "{status} per {name} ({why})",
    "status_missing": "dati mancanti",
    "status_stale": "dati obsoleti",
    "status_invalid": "dati non validi",
    "why_not_configured": (
        "nessun sensore selezionato; scegline uno con «Configura» nella pagina "
        "dell’integrazione"
    ),
    "why_entity_not_found": "il sensore selezionato non esiste",
    "why_entity_removed": (
        "il sensore selezionato è stato rimosso; scegline un altro con «Configura»"
    ),
    "why_entity_disabled": (
        "il sensore selezionato è disabilitato; abilitalo o scegline un altro con "
        "«Configura»"
    ),
    "why_entity_replaced": (
        "il sensore selezionato è stato sostituito da un’altra entità; confermala o "
        "cambiala con «Configura»"
    ),
    "why_unavailable": "il sensore non è disponibile",
    "why_unknown": "il sensore non ha ancora un valore",
    "why_no_data": "SkyLuma non li ha forniti",
    "why_value_not_reported": "SkyLuma non indica alcun valore",
    "why_period_not_covered": "la previsione non copre il momento attuale",
    "why_not_numeric": "il valore non è un numero",
    "why_unsupported_unit": "l’unità non è supportata",
    "why_out_of_range": "il valore non è plausibile",
    "why_future_timestamp": "il valore ha un orario futuro",
    "why_too_old": "l’ultimo valore è troppo vecchio",
    "moisture_less": (
        " L’aria esterna contiene meno umidità di quella interna ({outdoor} contro "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " L’aria esterna non contiene meno umidità di quella interna ({outdoor} contro "
        "{indoor} g/m³)."
    ),
    "pm25_not_measured": " Il PM2.5 interno non viene misurato.",
    "humidity_not_checked": " L’umidità interna non è stata verificata: {problems}.",
    "room_not_checked": (
        " Non è stato possibile verificare se la stanza è molto più fresca dell’aria "
        "calda fuori: {problem}."
    ),
    "drier_but_cold": (
        " L’umidità interna è alta e l’aria esterna contiene meno umidità, ma fuori fa "
        "più freddo del tuo minimo."
    ),
    "brief_ventilate": "PM2.5 interno alto · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 interno basso · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 esterno · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 esterno alto · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Troppo freddo fuori · {temperature}",
    "brief_room_unchecked": "Interno: PM2.5 {indoor} μg/m³ · Temp. non nota",
    "brief_too_hot_for_pm25": "PM2.5 interno {indoor} μg/m³ · Caldo fuori",
    "brief_outdoor_temperature_too_high": "Troppo caldo fuori · {temperature}",
    "brief_ventilate_humidity": "Umidità interna alta · {humidity}%",
    "brief_continuing": "Umidità interna ancora alta · {humidity}%",
    "brief_outdoor_air_more_humid": "Più umido fuori che dentro",
    "brief_outdoor_air_not_drier": "Interno umido · Fuori non molto più secco",
    "brief_humidity_acceptable": "Umidità interna non alta · {humidity}%",
    "brief_humidity_not_checked": "PM2.5 interno basso · Umidità non verificata",
    "brief_both": "PM2.5 esterno alto · Troppo freddo",
    "brief_more": "{problem} · Altri problemi: {count}",
    "brief_missing": "Nessun dato per {name}",
    "brief_stale": "Dati obsoleti per {name}",
    "brief_invalid": "Dati non validi per {name}",
    "brief_not_configured": "Nessun sensore per {name}",
    "brief_entity_not_found": "Sensore non trovato per {name}",
    "brief_entity_removed": "Sensore rimosso per {name}",
    "brief_entity_disabled": "Sensore disabilitato per {name}",
    "brief_entity_replaced": "Sensore sostituito per {name}",
    "brief_name_outdoor_temperature": "la temperatura esterna",
    "brief_name_indoor_temperature": "la temperatura interna",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo non li ha forniti",
    "why_value_not_reported": "Open-Meteo non indica alcun valore",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Nessuna previsione meteo disponibile, quindi non si può valutare se stendere "
        "il bucato fuori."
    ),
    "start_favourable": (
        "Condizioni favorevoli per stendere il bucato fuori adesso: le prossime "
        "{hours} ore superano tutte le verifiche."
    ),
    "start_favourable_unchecked": (
        "Condizioni favorevoli per stendere il bucato fuori adesso, per quanto è stato "
        "possibile verificare: nessuna delle verifiche fatte per le prossime {hours} "
        "ore indica il contrario."
    ),
    "start_less_favourable": (
        "Condizioni meno favorevoli per stendere il bucato fuori adesso: {reasons}."
    ),
    "start_unfavourable": (
        "Condizioni sfavorevoli per stendere il bucato fuori adesso: {reasons}."
    ),
    "start_unknown": (
        "Dati insufficienti per valutare se stendere il bucato fuori adesso: {reasons}."
    ),
    "current_differs": (
        "Presa da sola, quest’ora è {level}, ma al bucato servono {hours} ore adatte "
        "di fila."
    ),
    "best": "Fascia oraria migliore nella previsione: {window}, {level}.",
    "best_because": (
        "Fascia oraria migliore nella previsione: {window}, {level} ({reasons})."
    ),
    "first_favourable": "Prima fascia favorevole: {window}.",
    "earlier": "Già prima: {window}, {level}.",
    "earlier_because": "Già prima: {window}, {level} ({reasons}).",
    "none": (
        "Nessuna fascia di almeno {hours} ore tra le {start} e le {end} è adatta nella "
        "previsione, che termina {day} alle {time}."
    ),
    "none_uncertain": (
        "Non è stata trovata nessuna fascia adatta di almeno {hours} ore tra le "
        "{start} e le {end}, ma la previsione, che termina {day} alle {time}, non ha "
        "dati sufficienti per escluderla."
    ),
    "limits": "Ostacoli principali: {reasons}.",
    "not_checked": "Non verificato: {checks}.",
    "later": "{reason}, dalle {time}",
    "next_reason": "; ",
    "and": " e ",
    "now_until": "da ora fino alle {time} (stendi entro le {last})",
    "now_until_day": "da ora fino a {day} alle {time}",
    "range": "{day} dalle {start} alle {end}",
    "today": "oggi",
    "tomorrow": "domani",
    "weekdays": "lunedì,martedì,mercoledì,giovedì,venerdì,sabato,domenica",
    "level_favourable": "favorevole",
    "level_less_favourable": "meno favorevole",
    "level_unfavourable": "sfavorevole",
    "level_unknown": "non valutata",
    "condition": "{condition} in previsione",
    "freezing_air": "aria a {value}, il bucato gelerebbe",
    "cold_air": "aria a {value}, il bucato asciuga lentamente",
    "too_wet": "il bucato rischia di bagnarsi ({detail})",
    "rain_chance": "{chance}% di probabilità di precipitazioni",
    "rain_amount": "fino a {amount} d’acqua all’ora",
    "rain_trace": "meno di {amount} d’acqua all’ora",
    "less_than": "<{amount}",
    "wind": "vento di {value}",
    "calm": "poco vento ({value})",
    "gusts": "raffiche di {value}",
    "humidity": "umidità {value}%",
    "near_dew": "aria a soli {value} dal punto di rugiada",
    "low_sun": "poco soleggiamento ({value} W/m²)",
    "dark": "buio",
    "outside_suggested_hours": "fuori dalla fascia {start}–{end}",
    "missing": "dati mancanti ({name})",
    "missing_forecast": "la previsione non copre tutte le prossime {hours} ore",
    "name_temperature": "temperatura",
    "name_precipitation": "precipitazioni",
    "name_wind": "vento",
    "name_humidity": "umidità",
    "check_condition": "tipo di tempo",
    "check_gusts": "raffiche",
    "check_dew_point": "punto di rugiada",
    "check_solar_radiation": "soleggiamento",
    "check_daylight": "luce del giorno",
    "type_thunderstorm": "temporale",
    "type_thunderstorm_hail": "temporale con grandine",
    "type_freezing_rain": "pioggia gelata",
    "type_freezing_drizzle": "pioviggine gelata",
    "type_snow": "neve",
    "type_snow_showers": "rovesci di neve",
    "type_sleet": "nevischio",
    "type_tornado": "tornado",
    "type_ash": "cenere vulcanica",
    "type_squall": "colpi di vento",
    "type_smoke": "fumo",
    "type_dust": "polvere o sabbia",
    "brief": "{reason} · {detail}",
    "brief_dry": "Tempo asciutto",
    "brief_good": "Favorevole",
    "brief_hours": "{verdict} per {hours} h",
    "brief_unchecked": "{verdict} · {check}",
    "brief_unchecked_several": "{verdict} · {count} verifiche mancanti",
    "brief_check_condition": "tipo di tempo non noto",
    "brief_check_gusts": "raffiche non note",
    "brief_check_dew_point": "punto di rugiada non noto",
    "brief_check_solar_radiation": "soleggiamento non noto",
    "brief_check_daylight": "luce del giorno non nota",
    "brief_no_forecast": "Nessuna previsione attuale",
    "brief_missing": "Dati mancanti: {name}",
    "brief_missing_several": "Previsione incompleta",
    "brief_name_precipitation": "pioggia",
    "brief_thunderstorm": "Temporale",
    "brief_rain": "Pioggia",
    "brief_rain_risk": "Rischio di pioggia",
    "brief_freezing_air": "Gelo",
    "brief_cold_air": "Aria fresca",
    "brief_wind": "Vento forte",
    "brief_calm": "Poco vento",
    "brief_gusts": "Raffiche forti",
    "brief_too_humid": "Troppo umido",
    "brief_humidity": "Umido",
    "brief_near_dew": "Possibile rugiada",
    "brief_low_sun": "Poco sole",
    "brief_dark": "Buio fuori",
    "brief_dark_later": "Buio",
    "brief_too_early": "Troppo presto",
    "brief_too_late": "Troppo tardi per oggi",
    "brief_none": "Nessuna fascia adatta in previsione",
    "brief_none_uncertain": "Nessuna fascia trovata · Previsione incompleta",
    "brief_this_hour": "{reason} in quest’ora",
    "brief_at": "{reason} alle {time}",
    "brief_start_by": "Stendi entro le {time}",
    "brief_better_from": "Meglio dalle {time}",
    "brief_better_at": "Meglio alle {time}",
    "brief_better_day": "Meglio {day} alle {time}",
    "brief_good_from": "Favorevole dalle {time}",
    "brief_good_at": "Favorevole alle {time}",
    "brief_good_day": "{day} alle {time}",
    "brief_ok_from": "Accettabile dalle {time}",
    "brief_ok_at": "Accettabile alle {time}",
    "brief_ok_day": "Accettabile {day} alle {time}",
    "day_start_between": "Stendi tra le {first} e le {last}",
    "day_start_by": "Stendi entro le {last}",
    "day_start_at": "Stendi alle {last}",
    "day_dry": "Tempo asciutto",
    "day_hardly_wet": "Basso rischio di pioggia",
    "day_not_ideal": "Non ideale: {reasons}",
    "day_unchecked": "{checks}",
    "day_range": "{start}–{end}",
    "day_until": "Fino alle {end}",
    "day_two": "{first} e {second}",
    "day_until_two": "{first}, poi {second}",
    "air_quality": "qualità dell’aria {category} ({scale})",
    "scale_european": "indice europeo",
    "scale_us": "indice statunitense",
    "category_poor": "scadente",
    "category_very-poor": "molto scadente",
    "category_extremely-poor": "estremamente scadente",
    "category_unhealthy": "non salutare",
    "category_very-unhealthy": "molto insalubre",
    "category_hazardous": "pericolosa",
    "check_air_quality": "qualità dell’aria",
    "brief_check_air_quality": "qualità dell’aria non nota",
    "brief_air_quality": "Qualità dell’aria scadente",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Nessuna previsione meteo disponibile, quindi non si può valutare se il meteo "
        "è adatto alla moto."
    ),
    "start_favourable": (
        "Meteo favorevole per andare in moto adesso: la prossima ora supera tutte le "
        "verifiche."
    ),
    "start_favourable_unchecked": (
        "Meteo favorevole per andare in moto adesso, per quanto è stato possibile "
        "verificare: nessuna delle verifiche fatte per la prossima ora indica il "
        "contrario."
    ),
    "start_less_favourable": (
        "Meteo meno favorevole per andare in moto adesso: {reasons}."
    ),
    "start_unfavourable": "Meteo sfavorevole per andare in moto adesso: {reasons}.",
    "start_unknown": (
        "Dati insufficienti per valutare se il meteo è adatto alla moto adesso: "
        "{reasons}."
    ),
    "current_differs": (
        "Presa da sola, quest’ora è {level}, ma un giro di un’ora prosegue in quella "
        "successiva."
    ),
    "wind_and_gusts": "Vento previsto fino a {wind}, raffiche fino a {gusts}.",
    "wind_only": "Vento previsto fino a {wind}.",
    "gusts_unknown": "Le raffiche non sono note e possono essere più forti.",
    "none": (
        "Nessuna fascia di almeno un’ora tra le {start} e le {end} è adatta nella "
        "previsione, che termina {day} alle {time}."
    ),
    "none_uncertain": (
        "Non è stata trovata nessuna fascia adatta di almeno un’ora tra le {start} e "
        "le {end}, ma la previsione, che termina {day} alle {time}, non ha dati "
        "sufficienti per escluderla."
    ),
    "latest_start": "Ultimo orario di partenza per un’ora di meteo favorevole: {time}.",
    "too_wet": "{detail}",
    "frostbite": "temperatura percepita di {value}, alto rischio di congelamento",
    "heat": "temperatura percepita di {value}, caldo per andare in moto",
    "cold_air": "aria a {value}, freddo per andare in moto",
    "near_freezing": (
        "temperatura vicina al punto di congelamento o inferiore ({value})"
    ),
    "ice_possible": (
        "possibile ghiaccio, con aria a {value} e precipitazioni previste adesso o "
        "nelle tre ore precedenti"
    ),
    "rain_uncertain": "tempo piovoso previsto, ma quasi senza precipitazioni",
    "wind_gusts_unknown": (
        "vento di {value} con raffiche non note, che possono essere più forti"
    ),
    "recent_rain": "precipitazioni previste per le ore precedenti",
    "visibility": "visibilità di {value}",
    "missing_forecast": "la previsione non copre tutta la prossima ora",
    "check_visibility": "visibilità",
    "check_recent_rain": "precipitazioni nelle ore precedenti",
    "type_fog": "nebbia",
    "type_mist": "foschia",
    "brief_good": "Basso rischio di pioggia",
    "brief_wind": "Vento forte",
    "brief_wind_gusts_unknown": "Raffiche non note",
    "brief_wind_up_to": "Vento {wind}",
    "brief_wind_only": "Vento {wind}, raffiche non note",
    "brief_gusts_up_to": "Raffiche {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    # Without an article, because a day can stand before the time.
    "day_time": "{day} alle {time}",
    "brief_start_by": "Partenza al più tardi: {time}",
    "brief_improves_from": "Migliora dalle {time}",
    "brief_improves_at": "Migliora alle {time}",
    "brief_improves_day": "Migliora {day} alle {time}",
    "brief_check_visibility": "visibilità non nota",
    "brief_check_recent_rain": "pioggia recente non verificata",
    "brief_frostbite": "Freddo estremo",
    "brief_heat": "Caldo",
    "brief_cold_air": "Freddo",
    "brief_near_freezing": "Vicino al gelo",
    "brief_ice_possible": "Possibile ghiaccio",
    "brief_rain_uncertain": "Pioggia incerta",
    "brief_below_freezing": "Gelo",
    "brief_recent_rain": "Pioggia recente",
    "brief_visibility": "Visibilità scarsa",
    "day_gusts": "Raffiche fino a {gusts}",
    "day_wind_only": "Vento fino a {wind}, raffiche non note",
    "now_until": "da ora fino alle {time} (partenza entro le {last})",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Nessuna previsione meteo disponibile, quindi non si possono valutare le "
        "condizioni esterne per arieggiare."
    ),
    "start_favourable": (
        "In quest’ora le condizioni esterne sono favorevoli per arieggiare."
    ),
    "start_favourable_unchecked": (
        "In quest’ora le condizioni esterne sono favorevoli per arieggiare, per quanto "
        "è stato possibile verificare."
    ),
    "start_less_favourable": (
        "In quest’ora le condizioni esterne sono meno favorevoli per arieggiare: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "In quest’ora le condizioni esterne sono sfavorevoli per arieggiare: {reasons}."
    ),
    "start_unknown": (
        "Dati insufficienti per valutare le condizioni esterne di quest’ora: {reasons}."
    ),
    "best": "Migliori condizioni esterne nella previsione: {window}.",
    "earlier": "Fascia favorevole già prima: {window}.",
    "now_until": "da ora fino alle {time}",
    "none": (
        "Nessuna fascia favorevole tra le {start} e le {end} nella previsione, che "
        "termina {day} alle {time}."
    ),
    "none_uncertain": (
        "Non è stata trovata nessuna fascia favorevole tra le {start} e le {end}, ma "
        "la previsione, che termina {day} alle {time}, non ha dati sufficienti per "
        "escluderla."
    ),
    "none_later": (
        "Nessun’altra fascia favorevole più tardi tra le {start} e le {end} nella "
        "previsione, che termina {day} alle {time}."
    ),
    "none_later_uncertain": (
        "Non è stata trovata nessun’altra fascia favorevole più tardi tra le {start} e "
        "le {end}, ma la previsione, che termina {day} alle {time}, non ha dati "
        "sufficienti per escluderla."
    ),
    "missing_forecast": "la previsione non la copre",
    "outdoors_only": (
        "Questo riguarda solo l’aria esterna e non dice se le tue stanze hanno bisogno "
        "di essere arieggiate."
    ),
    "pm25": "PM2.5 esterno a {value}",
    "cold_air": "{value} fuori, sotto il tuo minimo di {minimum}",
    "minimum_raised": "{minimum}, alzato da {configured} in base al tuo feedback",
    "heat": "{value} fuori, fa caldo",
    "name_pm25": "PM2.5 esterno",
    "check_precipitation": "precipitazioni",
    "brief_good_air": "Aria esterna buona",
    "brief_good": "Aria esterna buona",
    "brief_dry": "Aria esterna buona",
    "brief_until": "Fino alle {time}",
    "brief_until_day": "Fino a {day} alle {time}",
    "brief_throughout": "Per tutta la previsione",
    "brief_good_day": "Favorevole {day} alle {time}",
    "brief_pm25": "PM2.5 esterno {value}",
    "brief_cold_air": "{value}, sotto il minimo di {minimum}",
    "brief_heat": "Caldo, {value}",
    "brief_check_precipitation": "pioggia non verificata",
    "day_until": "fino alle {end}",
    "day_favourable": "Favorevole {times}",
    "day_less_favourable": "Meno favorevole {times}",
}

CREDITS: Catalogue = {
    "adapted": ", con adattamento di SkyLuma",
    "open_meteo": "Dati meteo forniti da Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Dati meteo forniti da OpenWeather, tramite SkyLuma",
    "other": "Dati meteo forniti tramite SkyLuma",
    "uv": "Indice UV di CAMS tramite Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Previsione della qualità dell’aria di CAMS tramite Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Previsione di qualità dell’aria, UV e pollini di CAMS tramite Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "I livelli dei pollini sono calcolati da SkyLuma a partire dalla media "
        "giornaliera della previsione, con le classi di MeteoSwiss: sono una stima di "
        "modello, non una misurazione né un’allerta ufficiale."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Luogo",
)

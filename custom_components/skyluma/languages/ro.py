"""SkyLuma in Romanian."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Aerisește scurt: {indoor}, {outdoor} și {temperature}.",
    "do_not_ventilate": "Evită aerisirea, pentru că {causes}: {facts}.",
    "no_action_needed": "Nu este nevoie de aerisire: {indoor}.",
    "no_recommendation": (
        "Nicio recomandare: {indoor}, dar nivelul de PM2.5 din exterior este prognozat "
        "la {value} μg/m³, între limita pentru aer curat ({clean}) și limita pentru "
        "aer poluat ({polluted})."
    ),
    "ventilate_humidity": (
        "Aerisește scurt: {humidity}, {moisture}, {outdoor} și {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Evită aerisirea, pentru că aerul de afară este umed: {humidity} și {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Nicio recomandare: {humidity}, dar aerisirea ar reduce-o prea puțin, pentru "
        "că {moisture}."
    ),
    "too_hot_for_pm25": (
        "Nicio recomandare: {indoor}, dar prin aerisire ar intra căldură, pentru că "
        "{heat}.{moderate} Dacă poți, redu sursa particulelor și folosește o hotă sau "
        "un purificator de aer, dacă ai."
    ),
    "too_hot_for_humidity": (
        "Evită aerisirea din cauza căldurii de afară: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, mai ridicată decât în cameră ({room} {unit})",
    "hotter_than_last": (
        "{outside}, iar la ultima raportare în cameră erau {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (la sau peste limita de {limit}), iar temperatura actuală din "
        "cameră nu este cunoscută"
    ),
    "outside_estimate": "temperatura exterioară este estimată la {value} {unit}",
    "outside_forecast": "temperatura exterioară este prognozată la {value} {unit}",
    "and_moderate": (
        " Nivelul de PM2.5 din exterior este prognozat la {value} μg/m³, peste limita "
        "pentru aer curat ({clean})."
    ),
    "insufficient_data": "Date insuficiente pentru o recomandare: {problems}.",
    "and": " și ",
    "next_problem": "; ",
    "indoor_pm25": (
        "nivelul de PM2.5 din interior este de {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_pm25": (
        "nivelul de PM2.5 din exterior este prognozat la {value} μg/m³ ({comparison} "
        "{limit})"
    ),
    "outdoor_temperature_estimate": (
        "temperatura exterioară este estimată la {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "temperatura exterioară este prognozată la {value} {unit} ({comparison} "
        "{limit})"
    ),
    "indoor_humidity": "umiditatea interioară este de {value}% ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "umiditatea interioară este de {value}% (recomandarea a început la {limit} și "
        "se încheie sub {end})"
    ),
    "drier": (
        "aerul exterior conține cu {value} g/m³ mai puțină umiditate ({comparison} "
        "{limit})"
    ),
    "more_humid": (
        "aerul exterior conține cu {value} g/m³ mai multă umiditate ({comparison} "
        "{limit})"
    ),
    "hardly_drier": (
        "aerul exterior conține cu numai {value} g/m³ mai puțină umiditate "
        "({comparison} {limit})"
    ),
    "similar_moisture": "aerul exterior conține cam aceeași umiditate",
    "not_drier": "aerul exterior nu conține mai puțină umiditate",
    "limit_raised": "{limit}, mărită de la {configured} pe baza evaluărilor tale",
    "at_or_above": "la sau peste limita de",
    "at_or_below": "la sau sub limita de",
    "below": "sub limita de",
    "at_least": "la sau peste limita de",
    "cause_outdoor_pm25_high": "aerul exterior este poluat",
    "cause_outdoor_temperature_too_low": "afară este prea frig",
    "name_indoor_pm25": "PM2.5 din interior",
    "name_indoor_temperature": "temperatura interioară",
    "name_indoor_humidity": "umiditatea interioară",
    "name_outdoor_humidity": "umiditatea exterioară",
    "name_outdoor_pm25": "PM2.5 din exterior",
    "name_outdoor_temperature": "temperatura exterioară",
    "unusable": "{status} despre {name}",
    "unusable_because": "{status} despre {name} ({why})",
    "status_missing": "lipsesc date",
    "status_stale": "există numai date vechi",
    "status_invalid": "s-au primit date nevalide",
    "why_not_configured": (
        "nu este selectat niciun senzor; alege unul din „Configurare”, pe pagina "
        "integrării"
    ),
    "why_entity_not_found": "senzorul selectat nu există",
    "why_entity_removed": (
        "senzorul selectat a fost eliminat; selectează altul din „Configurare”"
    ),
    "why_entity_disabled": (
        "senzorul selectat este dezactivat; activează-l sau selectează altul din "
        "„Configurare”"
    ),
    "why_entity_replaced": (
        "senzorul selectat a fost înlocuit de altă entitate; confirm-o sau schimb-o "
        "din „Configurare”"
    ),
    "why_unavailable": "senzorul este indisponibil",
    "why_unknown": "senzorul nu are încă nicio valoare",
    "why_no_data": "SkyLuma nu le-a furnizat",
    "why_value_not_reported": "SkyLuma nu raportează nicio valoare",
    "why_period_not_covered": "prognoza nu acoperă momentul actual",
    "why_not_numeric": "valoarea nu este un număr",
    "why_unsupported_unit": "unitatea de măsură nu este acceptată",
    "why_out_of_range": "valoarea nu este plauzibilă",
    "why_future_timestamp": "ora valorii este în viitor",
    "why_too_old": "ultima valoare este prea veche",
    "moisture_less": (
        " Aerul exterior conține mai puțină umiditate decât cel interior ({outdoor} "
        "față de {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Aerul exterior nu conține mai puțină umiditate decât cel interior ({outdoor} "
        "față de {indoor} g/m³)."
    ),
    "pm25_not_measured": " Nivelul de PM2.5 din interior nu este măsurat.",
    "humidity_not_checked": " Umiditatea interioară nu a fost verificată: {problems}.",
    "room_not_checked": (
        " Nu s-a putut verifica dacă în cameră este mult mai răcoare decât afară, unde "
        "este foarte cald: {problem}."
    ),
    "drier_but_cold": (
        " Umiditatea interioară este ridicată, iar aerul exterior conține mai puțină "
        "umiditate, dar afară este mai frig decât minimul tău."
    ),
    "brief_ventilate": "PM2.5 ridicat în interior · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 scăzut în interior · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 în exterior · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 ridicat în exterior · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Prea frig afară · {temperature}",
    "brief_room_unchecked": "Interior: PM2.5 {indoor} μg/m³ · Temp. necunoscută",
    "brief_too_hot_for_pm25": "PM2.5 în interior {indoor} μg/m³ · Foarte cald afară",
    "brief_outdoor_temperature_too_high": "Prea cald afară · {temperature}",
    "brief_ventilate_humidity": "Umiditate interioară ridicată · {humidity}%",
    "brief_continuing": "Umiditate interioară încă crescută · {humidity}%",
    "brief_outdoor_air_more_humid": "Mai umed afară decât în interior",
    "brief_outdoor_air_not_drier": "Umiditate mare · Afară nu e clar mai uscat",
    "brief_humidity_acceptable": "Umiditatea interioară nu e mare · {humidity}%",
    "brief_humidity_not_checked": "PM2.5 scăzut în interior · Umiditate neverificată",
    "brief_both": "PM2.5 ridicat în exterior · Prea frig",
    "brief_more": "{problem} · încă {count}",
    "brief_missing": "Lipsesc date despre {name}",
    "brief_stale": "Date vechi despre {name}",
    "brief_invalid": "Date nevalide despre {name}",
    "brief_not_configured": "Niciun senzor pentru {name}",
    "brief_entity_not_found": "Senzor negăsit pentru {name}",
    "brief_entity_removed": "Senzor eliminat pentru {name}",
    "brief_entity_disabled": "Senzor dezactivat pentru {name}",
    "brief_entity_replaced": "Senzor înlocuit pentru {name}",
    "brief_name_outdoor_temperature": "temperatura exterioară",
    "brief_name_indoor_temperature": "temperatura interioară",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo nu le-a furnizat",
    "why_value_not_reported": "Open-Meteo nu raportează nicio valoare",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Nu există o prognoză meteo utilizabilă, așa că uscarea rufelor afară nu poate "
        "fi evaluată."
    ),
    "start_favourable": (
        "Acum este un moment favorabil pentru a întinde rufele afară: următoarele "
        "{hours} ore trec toate verificările."
    ),
    "start_favourable_unchecked": (
        "Din câte s-a putut verifica, acum este un moment favorabil pentru a întinde "
        "rufele afară: niciuna dintre verificările făcute pentru următoarele {hours} "
        "ore nu indică o problemă."
    ),
    "start_less_favourable": (
        "Acum este un moment mai puțin favorabil pentru a întinde rufele afară: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Acum este un moment nefavorabil pentru a întinde rufele afară: {reasons}."
    ),
    "start_unknown": (
        "Date insuficiente pentru a evalua dacă acum este un moment bun pentru a "
        "întinde rufele afară: {reasons}."
    ),
    "current_differs": (
        "Luată separat, ora aceasta are {level}, dar rufele au nevoie de {hours} ore "
        "potrivite la rând."
    ),
    "best": "Cel mai bun interval din prognoză: {window}, cu {level}.",
    "best_because": (
        "Cel mai bun interval din prognoză: {window}, cu {level} ({reasons})."
    ),
    "first_favourable": "Primul interval favorabil: {window}.",
    "earlier": "Mai devreme: {window}, cu {level}.",
    "earlier_because": "Mai devreme: {window}, cu {level} ({reasons}).",
    "none": (
        "În prognoză, care se termină {day} la {time}, nu există niciun interval "
        "potrivit de cel puțin {hours} ore între {start} și {end}."
    ),
    "none_uncertain": (
        "Nu s-a găsit niciun interval potrivit de cel puțin {hours} ore între {start} "
        "și {end}, dar prognoza, care se termină {day} la {time}, nu are datele "
        "necesare pentru a exclude unul."
    ),
    "limits": "Principalele limitări: {reasons}.",
    "not_checked": "Lipsesc date despre {checks}.",
    "later": "{reason}, de la {time}",
    "next_reason": "; ",
    "and": " și ",
    "now_until": "de acum până la {time} (întinde rufele cel târziu la {last})",
    "now_until_day": "de acum până {day} la {time}",
    "range": "{day}, {start}–{end}",
    "today": "astăzi",
    "tomorrow": "mâine",
    "weekdays": "luni,marți,miercuri,joi,vineri,sâmbătă,duminică",
    "level_favourable": "condiții favorabile",
    "level_less_favourable": "condiții mai puțin favorabile",
    "level_unfavourable": "condiții nefavorabile",
    "level_unknown": "condiții neevaluate",
    "condition": "{condition} în prognoză",
    "freezing_air": "aer la {value}, rufele ar îngheța",
    "cold_air": "aer la {value}, rufele se usucă încet",
    "too_wet": "risc să se ude rufele ({detail})",
    "rain_chance": "probabilitate de precipitații de {chance}%",
    "rain_amount": "până la {amount} pe oră",
    "rain_trace": "sub {amount} pe oră",
    "less_than": "<{amount}",
    "wind": "vânt {value}",
    "calm": "vânt slab ({value})",
    "gusts": "rafale {value}",
    "humidity": "umiditate {value}%",
    "near_dew": "aerul este la numai {value} de punctul de rouă",
    "low_sun": "puțin soare ({value} W/m²)",
    "dark": "întuneric afară",
    "outside_suggested_hours": "în afara intervalului {start}–{end}",
    "missing": "lipsesc date despre {name}",
    "missing_forecast": "prognoza nu acoperă în întregime următoarele {hours} ore",
    "name_temperature": "temperatură",
    "name_precipitation": "precipitații",
    "name_wind": "vânt",
    "name_humidity": "umiditate",
    "check_condition": "tipul de vreme",
    "check_gusts": "rafale",
    "check_dew_point": "punctul de rouă",
    "check_solar_radiation": "strălucirea soarelui",
    "check_daylight": "lumina zilei",
    "type_thunderstorm": "oraje",
    "type_thunderstorm_hail": "oraje cu grindină",
    "type_freezing_rain": "ploaie înghețată",
    "type_freezing_drizzle": "burniță înghețată",
    "type_snow": "ninsoare",
    "type_snow_showers": "averse de ninsoare",
    "type_sleet": "lapoviță",
    "type_tornado": "tornadă",
    "type_ash": "cenușă vulcanică",
    "type_squall": "vijelie",
    "type_smoke": "fum",
    "type_dust": "praf sau nisip",
    "brief": "{reason} · {detail}",
    "brief_dry": "Vreme uscată",
    "brief_good": "Vreme bună",
    "brief_hours": "{verdict} {hours} ore",
    "brief_unchecked": "{verdict} · Fără date: {check}",
    "brief_unchecked_several": "{verdict} · {count} verificări lipsă",
    "brief_check_condition": "tip de vreme",
    "brief_check_gusts": "rafale",
    "brief_check_dew_point": "punct de rouă",
    "brief_check_solar_radiation": "soare",
    "brief_check_daylight": "lumina zilei",
    "brief_no_forecast": "Nicio prognoză actuală",
    "brief_missing": "date lipsă: {name}",
    "brief_missing_several": "Prognoză incompletă",
    "brief_name_precipitation": "ploaie",
    "brief_thunderstorm": "Oraje",
    "brief_rain": "Ploaie",
    "brief_rain_risk": "Risc de ploaie",
    "brief_freezing_air": "Îngheț",
    "brief_cold_air": "Aer rece",
    "brief_wind": "Vânt puternic",
    "brief_calm": "Vânt slab",
    "brief_gusts": "Rafale puternice",
    "brief_too_humid": "Prea umed",
    "brief_humidity": "Umiditate mare",
    "brief_near_dew": "Aer umed",
    "brief_low_sun": "Puțin soare",
    "brief_dark": "Întuneric afară",
    "brief_dark_later": "Întuneric",
    "brief_too_early": "Prea devreme",
    "brief_too_late": "Prea târziu astăzi",
    "brief_none": "Niciun interval potrivit în prognoză",
    "brief_none_uncertain": "Niciun interval găsit · Prognoză incompletă",
    "brief_this_hour": "{reason} în această oră",
    "brief_at": "{reason} la {time}",
    "brief_start_by": "Întinde-le cel târziu la {time}",
    "brief_better_from": "Mai bine de la {time}",
    "brief_better_at": "Mai bine la {time}",
    "brief_better_day": "Mai bine {day} la {time}",
    "brief_good_from": "Favorabil de la {time}",
    "brief_good_at": "Favorabil la {time}",
    "brief_good_day": "{day} la {time}",
    "brief_ok_from": "Acceptabil de la {time}",
    "brief_ok_at": "Acceptabil la {time}",
    "brief_ok_day": "Acceptabil {day} la {time}",
    "day_start_between": "Întinde-le între {first} și {last}",
    "day_start_by": "Întinde-le cel târziu la {last}",
    "day_start_at": "Întinde-le la {last}",
    "day_dry": "Vreme uscată",
    "day_hardly_wet": "Risc mic de ploaie",
    "day_not_ideal": "Nu e ideal: {reasons}",
    "day_unchecked": "{checks}: fără date",
    "day_range": "{start}–{end}",
    "day_until": "Până la {end}",
    "day_two": "{first} și {second}",
    "day_until_two": "{first}, apoi {second}",
    "air_quality": "aer de calitate {category} ({scale})",
    "scale_european": "indicele european",
    "scale_us": "indicele american",
    "category_poor": "rea",
    "category_very-poor": "foarte rea",
    "category_extremely-poor": "extrem de rea",
    "category_unhealthy": "nesănătoasă",
    "category_very-unhealthy": "foarte nesănătoasă",
    "category_hazardous": "periculoasă",
    "check_air_quality": "calitatea aerului",
    "brief_check_air_quality": "calitatea aerului",
    "brief_air_quality": "Aer de calitate rea",
}

MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Nu există o prognoză meteo utilizabilă, așa că vremea pentru mersul cu "
        "motocicleta nu poate fi evaluată."
    ),
    "start_favourable": (
        "Vreme favorabilă acum pentru mersul cu motocicleta: ora următoare trece toate "
        "verificările."
    ),
    "start_favourable_unchecked": (
        "Din câte s-a putut verifica, vremea este favorabilă acum pentru mersul cu "
        "motocicleta: niciuna dintre verificările făcute pentru ora următoare nu "
        "indică o problemă."
    ),
    "start_less_favourable": (
        "Vreme mai puțin favorabilă acum pentru mersul cu motocicleta: {reasons}."
    ),
    "start_unfavourable": (
        "Vreme nefavorabilă acum pentru mersul cu motocicleta: {reasons}."
    ),
    "start_unknown": (
        "Date insuficiente pentru a evalua vremea de acum pentru mersul cu "
        "motocicleta: {reasons}."
    ),
    "current_differs": (
        "Luată separat, ora aceasta are {level}, dar o tură de o oră continuă și în "
        "ora următoare."
    ),
    "wind_and_gusts": "Vânt prognozat până la {wind}, rafale până la {gusts}.",
    "wind_only": "Vânt prognozat până la {wind}.",
    "gusts_unknown": "Rafalele nu sunt cunoscute și pot fi mai puternice.",
    "now_until": "de acum până la {time} (pleacă cel târziu la {last})",
    "none": (
        "În prognoză, care se termină {day} la {time}, nu există niciun interval "
        "potrivit de cel puțin o oră între {start} și {end}."
    ),
    "none_uncertain": (
        "Nu s-a găsit niciun interval potrivit de cel puțin o oră între {start} și "
        "{end}, dar prognoza, care se termină {day} la {time}, nu are datele necesare "
        "pentru a exclude unul."
    ),
    "latest_start": "Ora limită de plecare pentru o oră de vreme favorabilă: {time}.",
    "too_wet": "{detail}",
    "frostbite": "se resimt {value}, risc ridicat de degerături",
    "heat": "se resimt {value}, foarte cald pentru mersul cu motocicleta",
    "cold_air": "aer la {value}, frig pentru mersul cu motocicleta",
    "near_freezing": "aer aproape de punctul de îngheț sau sub acesta ({value})",
    "ice_possible": (
        "gheață posibilă, cu aer la {value} și precipitații prognozate acum sau în "
        "cele trei ore dinainte"
    ),
    "rain_uncertain": "prognoza indică ploaie, dar cantitatea este aproape nulă",
    "wind_gusts_unknown": (
        "vânt {value}, cu rafale necunoscute, care pot fi mai puternice"
    ),
    "recent_rain": "precipitații prognozate pentru orele dinainte",
    "visibility": "vizibilitate {value}",
    "missing_forecast": "prognoza nu acoperă în întregime ora următoare",
    "check_visibility": "vizibilitate",
    "check_recent_rain": "precipitațiile din orele dinainte",
    "type_fog": "ceață",
    "type_mist": "aer cețos",
    "brief_good": "Risc mic de ploaie",
    "brief_wind": "Vânt puternic",
    "brief_wind_gusts_unknown": "Rafale necunoscute",
    "brief_wind_up_to": "Vânt {wind}",
    "brief_wind_only": "Vânt {wind}, rafale necunoscute",
    "brief_gusts_up_to": "Rafale {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    # A day can stand before the time.
    "day_time": "{day} la {time}",
    "brief_start_by": "Plecare cel târziu: {time}",
    "brief_improves_from": "Se ameliorează de la {time}",
    "brief_improves_at": "Se ameliorează la {time}",
    "brief_improves_day": "Se ameliorează {day} la {time}",
    "brief_check_visibility": "vizibilitate",
    "brief_check_recent_rain": "ploaie recentă",
    "brief_frostbite": "Frig extrem",
    "brief_heat": "Foarte cald",
    "brief_cold_air": "Frig",
    "brief_near_freezing": "Aproape de îngheț",
    "brief_ice_possible": "Gheață posibilă",
    "brief_rain_uncertain": "Ploaie incertă",
    "brief_below_freezing": "Îngheț",
    "brief_recent_rain": "Ploaie recentă",
    "brief_visibility": "Vizibilitate slabă",
    "day_gusts": "Rafale până la {gusts}",
    "day_wind_only": "Vânt până la {wind}, rafale necunoscute",
}

VENTILATION: Catalogue = {
    "no_forecast": (
        "Nu există o prognoză meteo utilizabilă, așa că nu pot fi evaluate condițiile "
        "de afară pentru aerisire."
    ),
    "start_favourable": (
        "Condițiile de afară sunt favorabile pentru aerisire în această oră."
    ),
    "start_favourable_unchecked": (
        "Din câte s-a putut verifica, condițiile de afară sunt favorabile pentru "
        "aerisire în această oră."
    ),
    "start_less_favourable": (
        "Condițiile de afară sunt mai puțin favorabile pentru aerisire în această oră: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Condițiile de afară sunt nefavorabile pentru aerisire în această oră: "
        "{reasons}."
    ),
    "start_unknown": (
        "Date insuficiente pentru a evalua condițiile de afară în această oră: "
        "{reasons}."
    ),
    "best": "Cele mai bune condiții de afară din prognoză: {window}.",
    "earlier": "Favorabil și mai devreme: {window}.",
    "now_until": "de acum până la {time}",
    "none": (
        "În prognoză, care se termină {day} la {time}, nu există niciun interval "
        "favorabil între {start} și {end}."
    ),
    "none_uncertain": (
        "Nu s-a găsit niciun interval favorabil între {start} și {end}, dar prognoza, "
        "care se termină {day} la {time}, nu are datele necesare pentru a exclude unul."
    ),
    "none_later": (
        "În prognoză, care se termină {day} la {time}, nu mai există niciun alt "
        "interval favorabil mai târziu între {start} și {end}."
    ),
    "none_later_uncertain": (
        "Nu s-a găsit niciun alt interval favorabil mai târziu între {start} și {end}, "
        "dar prognoza, care se termină {day} la {time}, nu are datele necesare pentru "
        "a exclude unul."
    ),
    "missing_forecast": "prognoza nu o acoperă",
    "outdoors_only": (
        "Evaluarea privește numai aerul de afară, nu și dacă încăperile tale au nevoie "
        "de aerisire."
    ),
    "pm25": "PM2.5 de {value} în exterior",
    "cold_air": "{value} afară, sub minimul tău de {minimum}",
    "minimum_raised": "{minimum}, mărit de la {configured} pe baza evaluărilor tale",
    "heat": "{value} afară, foarte cald",
    "name_pm25": "PM2.5 din exterior",
    "check_precipitation": "precipitații",
    "brief_good_air": "Aer bun afară",
    "brief_good": "Aer bun afară",
    "brief_dry": "Aer bun afară",
    "brief_until": "Până la {time}",
    "brief_until_day": "Până {day} la {time}",
    "brief_throughout": "Pe toată durata prognozei",
    "brief_good_day": "Favorabil {day} la {time}",
    "brief_pm25": "PM2.5 în exterior {value}",
    "brief_cold_air": "{value}, sub minimul de {minimum}",
    "brief_heat": "Foarte cald, {value}",
    "brief_check_precipitation": "ploaie",
    "day_until": "până la {end}",
    "day_favourable": "Favorabil {times}",
    "day_less_favourable": "Mai puțin favorabil {times}",
}

CREDITS: Catalogue = {
    "adapted": ", cu prelucrare de către SkyLuma",
    "open_meteo": "Date meteo de la Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Date meteo de la OpenWeather, furnizate prin SkyLuma",
    "other": "Date meteo furnizate prin SkyLuma",
    "uv": "Indice UV de la CAMS prin Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Prognoza calității aerului de la CAMS prin Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Prognoza calității aerului, a indicelui UV și a polenului de la CAMS prin "
        "Open-Meteo.com (CC BY 4.0)"
    ),
    "pollen_levels": (
        "Nivelurile de polen sunt stabilite de SkyLuma din media zilnică a prognozei, "
        "cu clasele MeteoSwiss: sunt o estimare a unui model, nu o măsurătoare și nici "
        "o avertizare oficială."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Locație",
)

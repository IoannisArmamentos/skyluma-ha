"""SkyLuma in Finnish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Tuuleta hetki: {indoor}, {outdoor} ja {temperature}.",
    "do_not_ventilate": "Vältä tuulettamista, koska {causes}: {facts}.",
    "no_action_needed": "Tuuletusta ei tarvita: {indoor}.",
    "no_recommendation": (
        "Ei suositusta: {indoor}, mutta ulkoilman PM2.5-ennuste on {value} μg/m³, "
        "puhtaan ilman rajan ({clean}) ja saastuneen ilman rajan ({polluted}) välissä."
    ),
    "ventilate_humidity": (
        "Tuuleta hetki: {humidity}, {moisture}, {outdoor} ja {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Vältä tuulettamista, koska ulkoilma on kosteaa: {humidity}, ja {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Ei suositusta: {humidity}, mutta tuuletus tuskin alentaisi sitä, koska "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Ei suositusta: {indoor}, mutta tuuletus päästäisi kuumuutta sisään, koska "
        "{heat}.{moderate} Rajoita hiukkasten lähdettä, jos voit, ja käytä "
        "liesituuletinta tai ilmanpuhdistinta, jos sinulla on sellainen."
    ),
    "too_hot_for_humidity": (
        "Vältä tuulettamista ulkoilman kuumuuden vuoksi: {heat}. {humidity}."
    ),
    "hotter_than_room": ("{outside}, korkeampi kuin huoneen lämpötila ({room} {unit})"),
    "hotter_than_last": "{outside}, ja huoneen viimeisin mittaus oli {room} {unit}",
    "hot_room_unknown": (
        "{outside} (raja: vähintään {limit}), eikä huoneen nykyinen lämpötila ole "
        "tiedossa"
    ),
    "outside_estimate": "ulkolämpötilan arvio on {value} {unit}",
    "outside_forecast": "ulkolämpötilan ennuste on {value} {unit}",
    "and_moderate": (
        " Ulkoilman PM2.5-ennuste on {value} μg/m³, yli puhtaan ilman rajan ({clean})."
    ),
    "insufficient_data": "Tiedot eivät riitä suositukseen: {problems}.",
    "and": " ja ",
    "next_problem": "; ",
    "indoor_pm25": "sisäilman PM2.5 on {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": "ulkoilman PM2.5-ennuste on {value} μg/m³ ({comparison} {limit})",
    "outdoor_temperature_estimate": (
        "ulkolämpötilan arvio on {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "ulkolämpötilan ennuste on {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "sisäilman kosteus on {value} % ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "sisäilman kosteus on {value} % (suositus alkoi arvossa {limit} ja päättyy, "
        "kun arvo on alle {end})"
    ),
    "drier": "ulkoilmassa on {value} g/m³ vähemmän kosteutta ({comparison} {limit})",
    "more_humid": (
        "ulkoilmassa on {value} g/m³ enemmän kosteutta ({comparison} {limit})"
    ),
    "hardly_drier": (
        "ulkoilmassa on vain {value} g/m³ vähemmän kosteutta ({comparison} {limit})"
    ),
    "similar_moisture": "ulkoilmassa on suunnilleen yhtä paljon kosteutta",
    "not_drier": "ulkoilmassa on vähintään yhtä paljon kosteutta",
    "limit_raised": "{limit}, nostettu arvosta {configured} palautteesi perusteella",
    "at_or_above": "raja: vähintään",
    "at_or_below": "raja: enintään",
    "below": "alle rajan",
    "at_least": "raja: vähintään",
    # Clauses, because they follow the Finnish word for "because".
    "cause_outdoor_pm25_high": "ulkoilma on saastunutta",
    "cause_outdoor_temperature_too_low": "ulkolämpötila on matala",
    "name_indoor_pm25": "sisäilman PM2.5",
    "name_indoor_temperature": "sisälämpötila",
    "name_indoor_humidity": "sisäilman kosteus",
    "name_outdoor_humidity": "ulkoilman kosteus",
    "name_outdoor_pm25": "ulkoilman PM2.5",
    "name_outdoor_temperature": "ulkolämpötila",
    "unusable": "{name} {status}",
    "unusable_because": "{name} {status} ({why})",
    "status_missing": "puuttuu",
    "status_stale": "on vanhentunut",
    "status_invalid": "on virheellinen",
    "why_not_configured": (
        "anturia ei ole valittu; valitse sellainen integraation sivulta kohdasta "
        "”Määrittele”"
    ),
    "why_entity_not_found": "valittua anturia ei ole olemassa",
    "why_entity_removed": (
        "valittu anturi on poistettu; valitse toinen kohdasta ”Määrittele”"
    ),
    "why_entity_disabled": (
        "valittu anturi on poistettu käytöstä; ota se käyttöön tai valitse toinen "
        "kohdasta ”Määrittele”"
    ),
    "why_entity_replaced": (
        "valitun anturin tilalla on toinen entiteetti; vahvista tai vaihda se "
        "kohdasta ”Määrittele”"
    ),
    "why_unavailable": "anturi ei ole saatavilla",
    "why_unknown": "anturilla ei ole vielä arvoa",
    "why_no_data": "SkyLuma ei ole toimittanut tietoja",
    "why_value_not_reported": "SkyLuma ei ilmoita arvoa",
    "why_period_not_covered": "ennuste ei kata nykyhetkeä",
    "why_not_numeric": "arvo ei ole luku",
    "why_unsupported_unit": "yksikköä ei tueta",
    "why_out_of_range": "arvo on epäuskottava",
    "why_future_timestamp": "arvon ajankohta on tulevaisuudessa",
    "why_too_old": "viimeisin arvo on liian vanha",
    "moisture_less": (
        " Ulkoilmassa on vähemmän kosteutta kuin sisäilmassa (ulkona {outdoor}, "
        "sisällä {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Ulkoilmassa on vähintään yhtä paljon kosteutta kuin sisäilmassa (ulkona "
        "{outdoor}, sisällä {indoor} g/m³)."
    ),
    "pm25_not_measured": " Sisäilman PM2.5-pitoisuutta ei mitata.",
    "humidity_not_checked": " Sisäilman kosteutta ei tarkistettu: {problems}.",
    "room_not_checked": (
        " Ei voitu tarkistaa, onko huoneessa paljon viileämpää kuin kuumassa "
        "ulkoilmassa: {problem}."
    ),
    "drier_but_cold": (
        " Sisäilman kosteus on korkea, ja ulkoilmassa on vähemmän kosteutta, mutta "
        "ulkona on kylmempää kuin vähimmäislämpötilasi."
    ),
    "brief_ventilate": "Korkea PM2.5 sisällä · {indoor} μg/m³",
    "brief_no_action_needed": "Matala PM2.5 sisällä · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 ulkona · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Korkea PM2.5 ulkona · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Ulkona liian kylmää · {temperature}",
    "brief_room_unchecked": "PM2.5 sisällä {indoor} μg/m³ · Lämpötila tuntematon",
    "brief_too_hot_for_pm25": "PM2.5 sisällä {indoor} μg/m³ · Ulkona kuumaa",
    "brief_outdoor_temperature_too_high": "Ulkona liian kuumaa · {temperature}",
    "brief_ventilate_humidity": "Korkea kosteus sisällä · {humidity} %",
    "brief_continuing": "Kosteus sisällä yhä koholla · {humidity} %",
    "brief_outdoor_air_more_humid": "Ulkona kosteampaa kuin sisällä",
    "brief_outdoor_air_not_drier": "Sisällä kosteaa · Ulkona ei selvästi kuivempaa",
    "brief_humidity_acceptable": "Kosteus sisällä ei ole korkea · {humidity} %",
    "brief_humidity_not_checked": "Matala PM2.5 sisällä · Kosteus tarkistamatta",
    "brief_both": "Korkea PM2.5 ulkona · Liian kylmää",
    "brief_more": "{problem} · {count} lisää",
    "brief_missing": "{name}: ei tietoja",
    "brief_stale": "{name}: vanhat tiedot",
    "brief_invalid": "{name}: virheelliset tiedot",
    "brief_not_configured": "{name}: ei anturia",
    "brief_entity_not_found": "{name}: anturia ei löydy",
    "brief_entity_removed": "{name}: anturi poistettu",
    "brief_entity_disabled": "{name}: anturi pois käytöstä",
    "brief_entity_replaced": "{name}: anturi vaihtunut",
    "brief_name_outdoor_temperature": "ulkolämpötila",
    "brief_name_indoor_temperature": "sisälämpötila",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo ei ole toimittanut tietoja",
    "why_value_not_reported": "Open-Meteo ei ilmoita arvoa",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value} %",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Sääennustetta ei ole käytössä, joten pyykin kuivausta ulkona ei voi arvioida."
    ),
    "start_favourable": (
        "Nyt on suotuisa aika ripustaa pyykki ulos: kaikki seuraavien {hours} tunnin "
        "tarkistukset ovat kunnossa."
    ),
    "start_favourable_unchecked": (
        "Nyt on suotuisa aika ripustaa pyykki ulos, siltä osin kuin se voitiin "
        "tarkistaa: mikään seuraaville {hours} tunnille tehty tarkistus ei puhu sitä "
        "vastaan."
    ),
    "start_less_favourable": (
        "Nyt on heikommin suotuisa aika ripustaa pyykki ulos: {reasons}."
    ),
    "start_unfavourable": ("Nyt on epäsuotuisa aika ripustaa pyykki ulos: {reasons}."),
    "start_unknown": (
        "Tiedot eivät riitä arvioon siitä, kannattaako pyykki ripustaa ulos nyt: "
        "{reasons}."
    ),
    "current_differs": (
        "Tämä tunti yksinään on {level}, mutta pyykki tarvitsee {hours} sopivaa "
        "tuntia peräkkäin."
    ),
    "best": "Paras aika ennusteessa: {window}, {level}.",
    "best_because": "Paras aika ennusteessa: {window}, {level} ({reasons}).",
    "first_favourable": "Ensimmäinen suotuisa aika: {window}.",
    "earlier": "Sitä ennen: {window}, {level}.",
    "earlier_because": "Sitä ennen: {window}, {level} ({reasons}).",
    "none": (
        "Ennusteessa, joka päättyy {day} klo {time}, ei ole sopivaa vähintään {hours} "
        "tunnin aikaa klo {start}–{end}."
    ),
    "none_uncertain": (
        "Sopivaa vähintään {hours} tunnin aikaa ei löytynyt klo {start}–{end}, mutta "
        "{day} klo {time} päättyvän ennusteen tiedot eivät riitä sulkemaan sellaista "
        "pois."
    ),
    "limits": "Tärkeimmät rajoitteet: {reasons}.",
    "not_checked": "Ei tarkistettu: {checks}.",
    "later": "{reason}, klo {time} alkaen",
    "next_reason": "; ",
    "and": " ja ",
    "now_until": ("tästä hetkestä klo {time} asti (ripusta viimeistään klo {last})"),
    "now_until_day": "tästä hetkestä alkaen, päättyy {day} klo {time}",
    "range": "{day} klo {start}–{end}",
    "today": "tänään",
    "tomorrow": "huomenna",
    # "On Monday": every sentence is made for this form.
    "weekdays": (
        "maanantaina,tiistaina,keskiviikkona,torstaina,perjantaina,lauantaina,"
        "sunnuntaina"
    ),
    "level_favourable": "suotuisa",
    "level_less_favourable": "heikommin suotuisa",
    "level_unfavourable": "epäsuotuisa",
    "level_unknown": "arvioimatta",
    "condition": "ennusteessa {condition}",
    "freezing_air": "ilman lämpötila {value}, pyykki jäätyisi",
    "cold_air": "ilman lämpötila {value}, pyykki kuivuu hitaasti",
    "too_wet": "liian märkää ({detail})",
    "rain_chance": "sateen todennäköisyys {chance} %",
    "rain_amount": "enintään {amount} tunnissa",
    "rain_trace": "alle {amount} tunnissa",
    "less_than": "<{amount}",
    "wind": "tuuli {value}",
    "calm": "heikko tuuli ({value})",
    "gusts": "puuskat {value}",
    "humidity": "ilmankosteus {value} %",
    "near_dew": "ilman ja kastepisteen ero enintään {value}",
    "low_sun": "vähän auringonpaistetta ({value} W/m²)",
    "dark": "ulkona pimeää",
    "outside_suggested_hours": "aikavälin {start}–{end} ulkopuolella",
    # The names are the first part of one word with the Finnish word for "data".
    "missing": "{name}tiedot puuttuvat",
    "missing_forecast": "ennuste ei kata seuraavia {hours} tuntia kokonaan",
    "name_temperature": "lämpötila",
    "name_precipitation": "sade",
    "name_wind": "tuuli",
    "name_humidity": "ilmankosteus",
    "check_condition": "säätyyppi",
    "check_gusts": "puuskat",
    "check_dew_point": "kastepiste",
    "check_solar_radiation": "auringonpaiste",
    "check_daylight": "päivänvalo",
    "type_thunderstorm": "ukkosta",
    "type_thunderstorm_hail": "ukkosta ja rakeita",
    "type_freezing_rain": "jäätävää sadetta",
    "type_freezing_drizzle": "jäätävää tihkua",
    "type_snow": "lumisadetta",
    "type_snow_showers": "lumikuuroja",
    "type_sleet": "räntäsadetta",
    "type_tornado": "trombi",
    "type_ash": "tulivuoren tuhkaa",
    "type_squall": "kovia puuskia",
    "type_smoke": "savua",
    "type_dust": "pölyä tai hiekkaa",
    "brief": "{reason} · {detail}",
    "brief_dry": "Poutaa",
    "brief_good": "Hyvä sää",
    "brief_hours": "{verdict} {hours} tunnin ajan",
    "brief_unchecked": "{verdict}, {check} tarkistamatta",
    "brief_unchecked_several": "{verdict}, {count} tarkistamatta",
    "brief_check_condition": "säätyyppi",
    "brief_check_gusts": "puuskat",
    "brief_check_dew_point": "kastepiste",
    "brief_check_solar_radiation": "aurinko",
    "brief_check_daylight": "päivänvalo",
    "brief_no_forecast": "Ei ajantasaista ennustetta",
    "brief_missing": "{name}tiedot puuttuvat",
    "brief_missing_several": "Puutteellinen ennuste",
    "brief_name_precipitation": "sade",
    "brief_thunderstorm": "Ukkosta",
    "brief_rain": "Sadetta",
    "brief_rain_risk": "Sateen riski",
    "brief_freezing_air": "Pakkasta",
    "brief_cold_air": "Viileää",
    "brief_wind": "Kova tuuli",
    "brief_calm": "Heikko tuuli",
    "brief_gusts": "Voimakkaat puuskat",
    "brief_too_humid": "Liian kosteaa",
    "brief_humidity": "Kosteaa",
    "brief_near_dew": "Lähellä kastepistettä",
    "brief_low_sun": "Vähän aurinkoa",
    "brief_dark": "Ulkona pimeää",
    "brief_dark_later": "Pimeää",
    "brief_too_early": "Liian aikaista",
    "brief_too_late": "Tänään liian myöhäistä",
    "brief_none": "Ei sopivaa aikaa ennusteessa",
    "brief_none_uncertain": "Aikaa ei löytynyt · Puutteellinen ennuste",
    "brief_this_hour": "{reason} tällä tunnilla",
    "brief_at": "{reason} klo {time}",
    "brief_start_by": "Ripusta {time} mennessä",
    "brief_better_from": "Parempi {time} alkaen",
    "brief_better_at": "Parempi klo {time}",
    "brief_better_day": "Parempi {day} {time}",
    "brief_good_from": "Hyvä {time} alkaen",
    "brief_good_at": "Hyvä klo {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "Kohtalainen {time} alkaen",
    "brief_ok_at": "Kohtalainen klo {time}",
    "brief_ok_day": "Kohtalainen {day} {time}",
    "day_start_between": "Ripusta klo {first}–{last}",
    "day_start_by": "Ripusta {last} mennessä",
    "day_start_at": "Ripusta klo {last}",
    "day_dry": "Poutaa",
    "day_hardly_wet": "Pieni sateen riski",
    "day_not_ideal": "Ei ihanteellinen: {reasons}",
    "day_unchecked": "{checks} tarkistamatta",
    "day_range": "{start}–{end}",
    "day_until": "{end} asti",
    "day_two": "{first} ja {second}",
    "day_until_two": "{first}, sitten {second}",
    "air_quality": "{category} ilmanlaatu ({scale})",
    "scale_european": "eurooppalainen indeksi",
    "scale_us": "yhdysvaltalainen indeksi",
    "category_poor": "huono",
    "category_very-poor": "erittäin huono",
    "category_extremely-poor": "äärimmäisen huono",
    "category_unhealthy": "epäterveellinen",
    "category_very-unhealthy": "erittäin epäterveellinen",
    "category_hazardous": "vaarallinen",
    "check_air_quality": "ilmanlaatu",
    "brief_check_air_quality": "ilmanlaatu",
    "brief_air_quality": "Huono ilmanlaatu",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Sääennustetta ei ole käytössä, joten moottoripyöräilysäätä ei voi arvioida."
    ),
    "start_favourable": (
        "Nyt on suotuisa sää moottoripyöräilyyn: kaikki seuraavan tunnin tarkistukset "
        "ovat kunnossa."
    ),
    "start_favourable_unchecked": (
        "Nyt on suotuisa sää moottoripyöräilyyn, siltä osin kuin se voitiin "
        "tarkistaa: mikään seuraavalle tunnille tehty tarkistus ei puhu sitä vastaan."
    ),
    "start_less_favourable": (
        "Nyt on heikommin suotuisa sää moottoripyöräilyyn: {reasons}."
    ),
    "start_unfavourable": "Nyt on epäsuotuisa sää moottoripyöräilyyn: {reasons}.",
    "start_unknown": (
        "Tiedot eivät riitä moottoripyöräilysään arviointiin juuri nyt: {reasons}."
    ),
    "current_differs": (
        "Tämä tunti yksinään on {level}, mutta tunnin ajo jatkuu seuraavan tunnin "
        "puolelle."
    ),
    "wind_and_gusts": "Ennustettu tuuli enintään {wind}, puuskat enintään {gusts}.",
    "wind_only": "Ennustettu tuuli enintään {wind}.",
    "gusts_unknown": "Puuskat eivät ole tiedossa, ja ne voivat olla kovempia.",
    "none": (
        "Ennusteessa, joka päättyy {day} klo {time}, ei ole sopivaa vähintään tunnin "
        "aikaa klo {start}–{end}."
    ),
    "none_uncertain": (
        "Sopivaa vähintään tunnin aikaa ei löytynyt klo {start}–{end}, mutta {day} "
        "klo {time} päättyvän ennusteen tiedot eivät riitä sulkemaan sellaista pois."
    ),
    "now_until": ("tästä hetkestä klo {time} asti (lähde viimeistään klo {last})"),
    "latest_start": (
        "Lähde viimeistään {time}, jos haluat ajaa tunnin suotuisassa säässä."
    ),
    "too_wet": "{detail}",
    "frostbite": "tuntuu kuin {value}, suuri paleltumisvaara",
    "heat": "tuntuu kuin {value}, kuumaa moottoripyöräilyyn",
    "cold_air": "ilman lämpötila {value}, kylmää moottoripyöräilyyn",
    "near_freezing": (
        "ilman lämpötila lähellä jäätymispistettä tai sen alapuolella ({value})"
    ),
    "ice_possible": (
        "jään vaara: ilman lämpötila {value} ja ennusteessa sadetta nyt tai kolmena "
        "edeltävänä tuntina"
    ),
    "rain_uncertain": "säätyyppi on sade, mutta sadetta ei juuri ole ennusteessa",
    "wind_gusts_unknown": (
        "tuuli {value}, puuskat eivät tiedossa ja voivat olla kovempia"
    ),
    "recent_rain": "ennusteessa sadetta edeltävinä tunteina",
    "visibility": "näkyvyys {value}",
    "missing_forecast": "ennuste ei kata seuraavaa tuntia kokonaan",
    "check_visibility": "näkyvyys",
    "check_recent_rain": "edeltävien tuntien sade",
    "type_fog": "sumua",
    "type_mist": "utua",
    "brief_good": "Pieni sateen riski",
    "brief_wind": "Kova tuuli",
    "brief_wind_gusts_unknown": "Puuskat eivät tiedossa",
    "brief_wind_up_to": "Tuuli {wind}",
    "brief_wind_only": "Tuuli {wind}, puuskat eivät tiedossa",
    "brief_gusts_up_to": "Puuskat {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "day_time": "{day} {time}",
    "brief_start_by": "Lähde {time} mennessä",
    "brief_improves_from": "Paranee {time} alkaen",
    "brief_improves_at": "Paranee klo {time}",
    "brief_improves_day": "Paranee {day} {time}",
    "brief_check_visibility": "näkyvyys",
    "brief_check_recent_rain": "aiempi sade",
    "brief_frostbite": "Äärimmäisen kylmää",
    "brief_heat": "Kuumaa",
    "brief_cold_air": "Kylmää",
    "brief_near_freezing": "Lähes pakkasta",
    "brief_ice_possible": "Jään vaara",
    "brief_rain_uncertain": "Sade epävarmaa",
    "brief_below_freezing": "Pakkasta",
    "brief_recent_rain": "Äskettäin sadetta",
    "brief_visibility": "Huono näkyvyys",
    "day_gusts": "Puuskat enintään {gusts}",
    "day_wind_only": "Tuuli enintään {wind}, puuskat eivät tiedossa",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Sääennustetta ei ole käytössä, joten tuuletuksen ulko-olosuhteita ei voi "
        "arvioida."
    ),
    "start_favourable": ("Ulko-olosuhteet ovat tällä tunnilla suotuisat tuuletukseen."),
    "start_favourable_unchecked": (
        "Ulko-olosuhteet ovat tällä tunnilla suotuisat tuuletukseen, siltä osin kuin "
        "ne voitiin tarkistaa."
    ),
    "start_less_favourable": (
        "Ulko-olosuhteet ovat tällä tunnilla heikommin suotuisat tuuletukseen: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Ulko-olosuhteet ovat tällä tunnilla epäsuotuisat tuuletukseen: {reasons}."
    ),
    "start_unknown": (
        "Tiedot eivät riitä tämän tunnin ulko-olosuhteiden arviointiin: {reasons}."
    ),
    "best": "Parhaat ulko-olosuhteet ennusteessa: {window}.",
    "earlier": "Suotuisaa myös sitä ennen: {window}.",
    "now_until": "tästä hetkestä klo {time} asti",
    "none": (
        "Ennusteessa, joka päättyy {day} klo {time}, ei ole suotuisaa aikaa klo "
        "{start}–{end}."
    ),
    "none_uncertain": (
        "Suotuisaa aikaa ei löytynyt klo {start}–{end}, mutta {day} klo {time} "
        "päättyvän ennusteen tiedot eivät riitä sulkemaan sellaista pois."
    ),
    "none_later": (
        "Ennusteessa, joka päättyy {day} klo {time}, ei ole myöhempää suotuisaa aikaa "
        "klo {start}–{end}."
    ),
    "none_later_uncertain": (
        "Myöhempää suotuisaa aikaa ei löytynyt klo {start}–{end}, mutta {day} klo "
        "{time} päättyvän ennusteen tiedot eivät riitä sulkemaan sellaista pois."
    ),
    "missing_forecast": "ennuste ei kata sitä",
    "outdoors_only": (
        "Tämä koskee vain ulkoilmaa, ei sitä, tarvitsevatko huoneesi tuuletusta."
    ),
    "pm25": "ulkoilman PM2.5-pitoisuus {value}",
    "cold_air": "ulkona {value}, alle vähimmäislämpötilasi ({minimum})",
    "minimum_raised": (
        "{minimum}, nostettu arvosta {configured} palautteesi perusteella"
    ),
    "heat": "ulkona kuumaa, {value}",
    "name_pm25": "ulkoilman PM2.5-",
    "check_precipitation": "sade",
    "brief_good_air": "Hyvä ulkoilma",
    "brief_good": "Hyvä ulkoilma",
    "brief_dry": "Hyvä ulkoilma",
    "brief_until": "{time} asti",
    "brief_until_day": "Päättyy {day} {time}",
    "brief_throughout": "Koko ennusteen ajan",
    "brief_good_day": "Hyvä {day} {time}",
    "brief_pm25": "PM2.5 ulkona {value}",
    "brief_cold_air": "{value}, alle rajan {minimum}",
    "brief_heat": "Kuumaa, {value}",
    "brief_check_precipitation": "sade",
    "day_until": "{end} asti",
    "day_favourable": "Suotuisaa {times}",
    "day_less_favourable": "Heikommin suotuisaa {times}",
}

CREDITS: Catalogue = {
    "adapted": ", muokannut SkyLuma",
    "open_meteo": "Säätiedot: Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Säätiedot: OpenWeather, SkyLuman kautta",
    "other": "Säätiedot SkyLuman kautta",
    "uv": "UV-indeksi: CAMS, välittäjä Open-Meteo.com (CC BY 4.0)",
    "air_quality": "Ilmanlaatuennuste: CAMS, välittäjä Open-Meteo.com (CC BY 4.0)",
    "environment": (
        "Ilmanlaadun, UV:n ja siitepölyn ennuste: CAMS, välittäjä Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Siitepölytasot ovat SkyLuman omia: ne perustuvat ennusteen vuorokauden "
        "keskiarvoon ja MeteoSwissin luokkiin. Ne ovat mallin arvioita, eivät "
        "mittauksia eivätkä virallisia varoituksia."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Sijainti",
)

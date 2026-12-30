"""SkyLuma in Polish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Przewietrz krótko: {indoor}, {outdoor} i {temperature}.",
    "do_not_ventilate": "Unikaj wietrzenia z powodu {causes}: {facts}.",
    "no_action_needed": "Nie trzeba wietrzyć: {indoor}.",
    "no_recommendation": (
        "Brak zalecenia: {indoor}, ale prognozowane stężenie PM2.5 na zewnątrz to "
        "{value} μg/m³, czyli między progiem czystego powietrza ({clean}) a progiem "
        "zanieczyszczonego powietrza ({polluted})."
    ),
    "ventilate_humidity": (
        "Przewietrz krótko: {humidity}, {moisture}, {outdoor} i {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Unikaj wietrzenia z powodu wilgotnego powietrza na zewnątrz: {humidity} i "
        "{moisture}."
    ),
    "outdoor_air_not_drier": (
        "Brak zalecenia: {humidity}, ale wietrzenie prawie by jej nie obniżyło, "
        "ponieważ {moisture}."
    ),
    "too_hot_for_pm25": (
        "Brak zalecenia: {indoor}, ale wietrzenie wpuściłoby do środka ciepło, "
        "ponieważ {heat}.{moderate} W miarę możliwości ogranicz źródło "
        "zanieczyszczenia i włącz okap lub oczyszczacz powietrza, jeśli go masz."
    ),
    "too_hot_for_humidity": (
        "Unikaj wietrzenia z powodu upału na zewnątrz: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, wyższa niż w pomieszczeniu ({room} {unit})",
    "hotter_than_last": (
        "{outside}, a przy ostatnim odczycie w pomieszczeniu było {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (próg: co najmniej {limit}), a obecna temperatura w "
        "pomieszczeniu nie jest znana"
    ),
    "outside_estimate": "szacowana temperatura na zewnątrz to {value} {unit}",
    "outside_forecast": "prognozowana temperatura na zewnątrz to {value} {unit}",
    "and_moderate": (
        " Prognozowane stężenie PM2.5 na zewnątrz to {value} μg/m³, powyżej progu "
        "czystego powietrza ({clean})."
    ),
    "insufficient_data": "Za mało danych, aby wydać zalecenie: {problems}.",
    "and": " i ",
    "next_problem": "; ",
    "indoor_pm25": (
        "stężenie PM2.5 w pomieszczeniu wynosi {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_pm25": (
        "prognozowane stężenie PM2.5 na zewnątrz to {value} μg/m³ ({comparison} "
        "{limit})"
    ),
    "outdoor_temperature_estimate": (
        "szacowana temperatura na zewnątrz to {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "prognozowana temperatura na zewnątrz to {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": (
        "wilgotność w pomieszczeniu wynosi {value}% ({comparison} {limit})"
    ),
    "indoor_humidity_continuing": (
        "wilgotność w pomieszczeniu wynosi {value}% (zalecenie od progu {limit}, "
        "koniec poniżej {end})"
    ),
    "drier": (
        "powietrze na zewnątrz zawiera o {value} g/m³ mniej wilgoci ({comparison} "
        "{limit})"
    ),
    "more_humid": (
        "powietrze na zewnątrz zawiera o {value} g/m³ więcej wilgoci ({comparison} "
        "{limit})"
    ),
    "hardly_drier": (
        "powietrze na zewnątrz zawiera tylko o {value} g/m³ mniej wilgoci "
        "({comparison} {limit})"
    ),
    "similar_moisture": "powietrze na zewnątrz zawiera mniej więcej tyle samo wilgoci",
    "not_drier": "powietrze na zewnątrz nie zawiera mniej wilgoci",
    "limit_raised": "{limit}, po podniesieniu z {configured} na podstawie twoich ocen",
    "at_or_above": "próg: co najmniej",
    "at_or_below": "próg: najwyżej",
    "below": "poniżej progu",
    "at_least": "próg: co najmniej",
    "cause_outdoor_pm25_high": "zanieczyszczenia powietrza",
    "cause_outdoor_temperature_too_low": "niskiej temperatury na zewnątrz",
    # Always after the Polish word for "about", so in the locative.
    "name_indoor_pm25": "PM2.5 w pomieszczeniu",
    "name_indoor_temperature": "temperaturze w pomieszczeniu",
    "name_indoor_humidity": "wilgotności w pomieszczeniu",
    "name_outdoor_humidity": "wilgotności na zewnątrz",
    "name_outdoor_pm25": "PM2.5 na zewnątrz",
    "name_outdoor_temperature": "temperaturze na zewnątrz",
    "unusable": "{status} o {name}",
    "unusable_because": "{status} o {name} ({why})",
    "status_missing": "brak danych",
    "status_stale": "nieaktualne dane",
    "status_invalid": "nieprawidłowe dane",
    "why_not_configured": (
        "nie wybrano czujnika; możesz go wybrać, klikając „Konfiguruj” na stronie "
        "integracji"
    ),
    "why_entity_not_found": "wybrany czujnik nie istnieje",
    "why_entity_removed": (
        "wybrany czujnik został usunięty; wybierz inny, klikając „Konfiguruj”"
    ),
    "why_entity_disabled": (
        "wybrany czujnik jest wyłączony; włącz go lub wybierz inny, klikając "
        "„Konfiguruj”"
    ),
    "why_entity_replaced": (
        "wybrany czujnik został zastąpiony inną encją; potwierdź ją lub zmień, "
        "klikając „Konfiguruj”"
    ),
    "why_unavailable": "czujnik jest niedostępny",
    "why_unknown": "czujnik nie ma jeszcze wartości",
    "why_no_data": "nie otrzymano ich od SkyLuma",
    "why_value_not_reported": "SkyLuma nie podaje wartości",
    "why_period_not_covered": "prognoza nie obejmuje obecnej chwili",
    "why_not_numeric": "wartość nie jest liczbą",
    "why_unsupported_unit": "jednostka nie jest obsługiwana",
    "why_out_of_range": "wartość jest nieprawdopodobna",
    "why_future_timestamp": "wartość ma czas z przyszłości",
    "why_too_old": "ostatnia wartość jest zbyt stara",
    "moisture_less": (
        " Powietrze na zewnątrz zawiera mniej wilgoci niż powietrze w pomieszczeniu "
        "({outdoor} wobec {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Powietrze na zewnątrz nie zawiera mniej wilgoci niż powietrze w "
        "pomieszczeniu ({outdoor} wobec {indoor} g/m³)."
    ),
    "pm25_not_measured": " Stężenie PM2.5 w pomieszczeniu nie jest mierzone.",
    "humidity_not_checked": (
        " Wilgotności w pomieszczeniu nie sprawdzono: {problems}."
    ),
    "room_not_checked": (
        " Nie udało się sprawdzić, czy w pomieszczeniu jest znacznie chłodniej niż "
        "na zewnątrz: {problem}."
    ),
    "drier_but_cold": (
        " Wilgotność w pomieszczeniu jest wysoka, a powietrze na zewnątrz zawiera "
        "mniej wilgoci, ale temperatura na zewnątrz jest niższa od twojego minimum."
    ),
    "brief_ventilate": "Wysokie PM2.5 w pomieszczeniu · {indoor} μg/m³",
    "brief_no_action_needed": "Niskie PM2.5 w pomieszczeniu · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 na zewnątrz · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Wysokie PM2.5 na zewnątrz · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Za zimno na zewnątrz · {temperature}",
    "brief_room_unchecked": "W środku: PM2.5 {indoor} μg/m³ · Temp. nieznana",
    "brief_too_hot_for_pm25": "PM2.5 w środku {indoor} μg/m³ · Na zewnątrz upał",
    "brief_outdoor_temperature_too_high": "Za gorąco na zewnątrz · {temperature}",
    "brief_ventilate_humidity": "Wysoka wilgotność w pomieszczeniu · {humidity}%",
    "brief_continuing": "Nadal podwyższona wilgotność w środku · {humidity}%",
    "brief_outdoor_air_more_humid": "Na zewnątrz wilgotniej niż w środku",
    "brief_outdoor_air_not_drier": "Wysoka wilgotność · Na zewnątrz nie dość sucho",
    "brief_humidity_acceptable": "Wilgotność w pomieszczeniu niewysoka · {humidity}%",
    "brief_humidity_not_checked": "Niskie PM2.5 w środku · Wilgotność niesprawdzona",
    "brief_both": "Wysokie PM2.5 na zewnątrz · Za zimno",
    "brief_more": "{problem} · Inne problemy: {count}",
    # In the genitive, which is also the locative of all but the temperature.
    "brief_missing": "Brak wartości {name}",
    "brief_stale": "Stara wartość {name}",
    "brief_invalid": "Błędna wartość {name}",
    "brief_not_configured": "Brak czujnika {name}",
    "brief_entity_not_found": "Nie znaleziono czujnika {name}",
    "brief_entity_removed": "Usunięto czujnik {name}",
    "brief_entity_disabled": "Wyłączony czujnik {name}",
    "brief_entity_replaced": "Zastąpiony czujnik {name}",
    "brief_name_outdoor_temperature": "temperatury na zewnątrz",
    "brief_name_indoor_temperature": "temperatury w pomieszczeniu",
}

DIRECT: Catalogue = {
    "why_no_data": "nie otrzymano ich od Open-Meteo",
    "why_value_not_reported": "Open-Meteo nie podaje wartości",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Brak aktualnej prognozy pogody, więc nie można ocenić warunków do suszenia "
        "prania na zewnątrz."
    ),
    "start_favourable": (
        "Teraz jest korzystna pora na rozwieszenie prania na zewnątrz: przez "
        "najbliższe {hours} godziny wszystkie sprawdzane warunki są spełnione."
    ),
    "start_favourable_unchecked": (
        "Na ile dało się to sprawdzić, teraz jest korzystna pora na rozwieszenie "
        "prania na zewnątrz: żaden z warunków sprawdzonych na najbliższe {hours} "
        "godziny nie przemawia przeciwko temu."
    ),
    "start_less_favourable": (
        "Teraz jest mniej korzystna pora na rozwieszenie prania na zewnątrz: {reasons}."
    ),
    "start_unfavourable": (
        "Teraz jest niekorzystna pora na rozwieszenie prania na zewnątrz: {reasons}."
    ),
    "start_unknown": (
        "Za mało danych, aby ocenić, czy teraz jest dobra pora na rozwieszenie "
        "prania na zewnątrz: {reasons}."
    ),
    "current_differs": (
        "Sama bieżąca godzina jest {level}, ale pranie potrzebuje {hours} "
        "odpowiednich godzin z rzędu."
    ),
    "best": "Najlepsza pora w prognozie: {window}, {level}.",
    "best_because": "Najlepsza pora w prognozie: {window}, {level} ({reasons}).",
    "first_favourable": "Pierwsza korzystna pora: {window}.",
    "earlier": "Wcześniejsza pora: {window}, {level}.",
    "earlier_because": "Wcześniejsza pora: {window}, {level} ({reasons}).",
    "none": (
        "W prognozie, która kończy się {day} o {time}, nie ma odpowiedniej pory "
        "trwającej co najmniej {hours} godziny między {start} a {end}."
    ),
    "none_uncertain": (
        "Między {start} a {end} nie znaleziono odpowiedniej pory trwającej co "
        "najmniej {hours} godziny, ale prognoza, która kończy się {day} o {time}, ma "
        "braki, więc nie można takiej pory wykluczyć."
    ),
    "limits": "Główne ograniczenia: {reasons}.",
    "not_checked": "Nie sprawdzono: {checks}.",
    "later": "{reason}, od {time}",
    "next_reason": "; ",
    "and": " i ",
    "now_until": "od teraz do {time} (rozwieś najpóźniej o {last})",
    "now_until_day": "od teraz (koniec {day} o {time})",
    "range": "{day} od {start} do {end}",
    "today": "dziś",
    "tomorrow": "jutro",
    # With their preposition, as they stand in every sentence.
    "weekdays": (
        "w poniedziałek,we wtorek,w środę,w czwartek,w piątek,w sobotę,w niedzielę"
    ),
    "level_favourable": "korzystna",
    "level_less_favourable": "mniej korzystna",
    "level_unfavourable": "niekorzystna",
    "level_unknown": "bez oceny",
    "condition": "{condition} w prognozie",
    "freezing_air": "temperatura powietrza {value}, pranie by zamarzło",
    "cold_air": "temperatura powietrza {value}, pranie schnie powoli",
    "too_wet": "zbyt mokro ({detail})",
    "rain_chance": "prawdopodobieństwo opadów {chance}%",
    "rain_amount": "opady do {amount} w ciągu godziny",
    "rain_trace": "opady poniżej {amount} w ciągu godziny",
    "less_than": "<{amount}",
    "wind": "wiatr {value}",
    "calm": "słaby wiatr ({value})",
    "gusts": "porywy {value}",
    "humidity": "wilgotność {value}%",
    "near_dew": "temperatura powietrza bliska punktu rosy (różnica {value})",
    "low_sun": "mało słońca ({value} W/m²)",
    "dark": "ciemno",
    "outside_suggested_hours": "poza godzinami od {start} do {end}",
    "missing": "brak danych ({name})",
    "missing_forecast": "prognoza nie obejmuje całych najbliższych {hours} godzin",
    "name_temperature": "temperatura",
    "name_precipitation": "opady",
    "name_wind": "wiatr",
    "name_humidity": "wilgotność",
    "check_condition": "rodzaj pogody",
    "check_gusts": "porywy",
    "check_dew_point": "punkt rosy",
    "check_solar_radiation": "nasłonecznienie",
    "check_daylight": "światło dzienne",
    "type_thunderstorm": "burza",
    "type_thunderstorm_hail": "burza z gradem",
    "type_freezing_rain": "marznący deszcz",
    "type_freezing_drizzle": "marznąca mżawka",
    "type_snow": "śnieg",
    "type_snow_showers": "przelotny śnieg",
    "type_sleet": "deszcz ze śniegiem",
    "type_tornado": "trąba powietrzna",
    "type_ash": "popiół wulkaniczny",
    "type_squall": "szkwały",
    "type_smoke": "dym",
    "type_dust": "pył lub piasek",
    "brief": "{reason} · {detail}",
    "brief_dry": "Bez opadów",
    "brief_good": "Dobre warunki",
    "brief_hours": "{verdict} przez {hours} h",
    "brief_unchecked": "{verdict} · {check}: brak danych",
    "brief_unchecked_several": "{verdict} · Niesprawdzone: {count}",
    "brief_check_condition": "rodzaj pogody",
    "brief_check_gusts": "porywy",
    "brief_check_dew_point": "punkt rosy",
    "brief_check_solar_radiation": "słońce",
    "brief_check_daylight": "światło dzienne",
    "brief_no_forecast": "Brak aktualnej prognozy",
    "brief_missing": "Brak danych: {name}",
    "brief_missing_several": "Niepełna prognoza",
    "brief_name_precipitation": "opady",
    "brief_thunderstorm": "Burza",
    "brief_rain": "Deszcz",
    "brief_rain_risk": "Ryzyko deszczu",
    "brief_freezing_air": "Mróz",
    "brief_cold_air": "Chłodno",
    "brief_wind": "Silny wiatr",
    "brief_calm": "Słaby wiatr",
    "brief_gusts": "Silne porywy",
    "brief_too_humid": "Zbyt wilgotno",
    "brief_humidity": "Wilgotno",
    "brief_near_dew": "Wilgotne powietrze",
    "brief_low_sun": "Mało słońca",
    "brief_dark": "Ciemno na zewnątrz",
    "brief_dark_later": "Ciemno",
    "brief_too_early": "Za wcześnie",
    "brief_too_late": "Dziś już za późno",
    "brief_none": "Brak odpowiedniej pory w prognozie",
    "brief_none_uncertain": "Nie znaleziono pory · Niepełna prognoza",
    "brief_this_hour": "{reason} w tej godzinie",
    "brief_at": "{reason} o {time}",
    "brief_start_by": "Rozwieś najpóźniej o {time}",
    "brief_better_from": "Lepiej od {time}",
    "brief_better_at": "Lepiej o {time}",
    "brief_better_day": "Lepiej {day} o {time}",
    "brief_good_from": "Korzystnie od {time}",
    "brief_good_at": "Korzystnie o {time}",
    "brief_good_day": "{day} o {time}",
    "brief_ok_from": "Znośnie od {time}",
    "brief_ok_at": "Znośnie o {time}",
    "brief_ok_day": "Znośnie {day} o {time}",
    "day_start_between": "Rozwieś między {first} a {last}",
    "day_start_by": "Rozwieś najpóźniej o {last}",
    "day_start_at": "Rozwieś o {last}",
    "day_dry": "Bez opadów",
    "day_hardly_wet": "Małe ryzyko deszczu",
    "day_not_ideal": "Nieidealnie: {reasons}",
    "day_unchecked": "{checks}: brak danych",
    "day_range": "{start}–{end}",
    "day_until": "Do {end}",
    "day_two": "{first} i {second}",
    "day_until_two": "{first}, potem {second}",
    "air_quality": "{category} jakość powietrza ({scale})",
    "scale_european": "indeks europejski",
    "scale_us": "indeks amerykański",
    "category_poor": "zła",
    "category_very-poor": "bardzo zła",
    "category_extremely-poor": "skrajnie zła",
    "category_unhealthy": "niezdrowa",
    "category_very-unhealthy": "bardzo niezdrowa",
    "category_hazardous": "niebezpieczna",
    "check_air_quality": "jakość powietrza",
    "brief_check_air_quality": "jakość powietrza",
    "brief_air_quality": "Zła jakość powietrza",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Brak aktualnej prognozy pogody, więc nie można ocenić pogody na jazdę "
        "motocyklem."
    ),
    "start_favourable": (
        "Pogoda na jazdę motocyklem jest teraz korzystna: przez najbliższą godzinę "
        "wszystkie sprawdzane warunki są spełnione."
    ),
    "start_favourable_unchecked": (
        "Na ile dało się to sprawdzić, pogoda na jazdę motocyklem jest teraz "
        "korzystna: żaden z warunków sprawdzonych na najbliższą godzinę nie "
        "przemawia przeciwko niej."
    ),
    "start_less_favourable": (
        "Pogoda na jazdę motocyklem jest teraz mniej korzystna: {reasons}."
    ),
    "start_unfavourable": (
        "Pogoda na jazdę motocyklem jest teraz niekorzystna: {reasons}."
    ),
    "start_unknown": (
        "Za mało danych, aby ocenić obecną pogodę na jazdę motocyklem: {reasons}."
    ),
    "current_differs": (
        "Sama bieżąca godzina jest {level}, ale godzinna jazda obejmie też część "
        "następnej."
    ),
    "wind_and_gusts": "Prognozowany wiatr do {wind}, porywy do {gusts}.",
    "wind_only": "Prognozowany wiatr do {wind}.",
    "gusts_unknown": "Porywy nie są znane i mogą być silniejsze.",
    "none": (
        "W prognozie, która kończy się {day} o {time}, nie ma odpowiedniej pory "
        "trwającej co najmniej godzinę między {start} a {end}."
    ),
    "none_uncertain": (
        "Między {start} a {end} nie znaleziono odpowiedniej pory trwającej co "
        "najmniej godzinę, ale prognoza, która kończy się {day} o {time}, ma braki, "
        "więc nie można takiej pory wykluczyć."
    ),
    "latest_start": (
        "Najpóźniejszy wyjazd na godzinę jazdy w korzystnej pogodzie: {time}."
    ),
    "too_wet": "{detail}",
    "frostbite": "temperatura odczuwalna {value}, wysokie ryzyko odmrożeń",
    "heat": "temperatura odczuwalna {value}, gorąco jak na jazdę",
    "cold_air": "temperatura powietrza {value}, zimno jak na jazdę",
    "near_freezing": (
        "temperatura powietrza bliska punktu zamarzania lub niższa ({value})"
    ),
    "ice_possible": (
        "możliwe oblodzenie: temperatura powietrza {value} i opady prognozowane "
        "teraz lub w trzech poprzednich godzinach"
    ),
    "rain_uncertain": (
        "prognoza wskazuje na deszcz, ale przewiduje tylko znikome opady"
    ),
    "wind_gusts_unknown": "wiatr {value}, porywy nieznane i mogą być silniejsze",
    "recent_rain": "opady prognozowane na poprzednie godziny",
    "visibility": "widzialność {value}",
    "missing_forecast": "prognoza nie obejmuje całej najbliższej godziny",
    "check_visibility": "widzialność",
    "check_recent_rain": "opady w poprzednich godzinach",
    "type_fog": "mgła",
    "type_mist": "zamglenie",
    "brief_good": "Małe ryzyko deszczu",
    "brief_wind": "Silny wiatr",
    "brief_wind_gusts_unknown": "Porywy nieznane",
    "brief_wind_up_to": "Wiatr {wind}",
    "brief_wind_only": "Wiatr {wind}, porywy nieznane",
    "brief_gusts_up_to": "Porywy {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Poprawa od {time}",
    "brief_improves_at": "Poprawa o {time}",
    "brief_improves_day": "Poprawa {day} o {time}",
    "brief_check_visibility": "widzialność",
    "brief_check_recent_rain": "niedawne opady",
    "brief_frostbite": "Skrajne zimno",
    "brief_heat": "Gorąco",
    "brief_cold_air": "Zimno",
    "brief_near_freezing": "Prawie mróz",
    "brief_ice_possible": "Możliwe oblodzenie",
    "brief_rain_uncertain": "Niepewny deszcz",
    "brief_below_freezing": "Mróz",
    "brief_recent_rain": "Niedawne opady",
    "brief_visibility": "Słaba widzialność",
    "day_gusts": "Porywy do {gusts}",
    "day_wind_only": "Wiatr do {wind}, porywy nieznane",
    "now_until": "od teraz do {time} (wyjazd najpóźniej o {last})",
    "day_time": "{day} o {time}",
    "brief_start_by": "Wyjazd najpóźniej: {time}",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Brak aktualnej prognozy pogody, więc nie można ocenić warunków na zewnątrz "
        "do wietrzenia."
    ),
    "start_favourable": (
        "Warunki na zewnątrz są w tej godzinie korzystne do wietrzenia."
    ),
    "start_favourable_unchecked": (
        "Na ile dało się to sprawdzić, warunki na zewnątrz są w tej godzinie "
        "korzystne do wietrzenia."
    ),
    "start_less_favourable": (
        "Warunki na zewnątrz są w tej godzinie mniej korzystne do wietrzenia: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Warunki na zewnątrz są w tej godzinie niekorzystne do wietrzenia: {reasons}."
    ),
    "start_unknown": (
        "Za mało danych, aby ocenić warunki na zewnątrz w tej godzinie: {reasons}."
    ),
    "best": "Najlepsze warunki na zewnątrz w prognozie: {window}.",
    "earlier": "Wcześniejsza korzystna pora: {window}.",
    "now_until": "od teraz do {time}",
    "none": (
        "W prognozie, która kończy się {day} o {time}, nie ma korzystnej pory między "
        "{start} a {end}."
    ),
    "none_uncertain": (
        "Między {start} a {end} nie znaleziono korzystnej pory, ale prognoza, która "
        "kończy się {day} o {time}, ma braki, więc nie można takiej pory wykluczyć."
    ),
    "none_later": (
        "W prognozie, która kończy się {day} o {time}, nie ma późniejszej korzystnej "
        "pory między {start} a {end}."
    ),
    "none_later_uncertain": (
        "Między {start} a {end} nie znaleziono późniejszej korzystnej pory, ale "
        "prognoza, która kończy się {day} o {time}, ma braki, więc nie można takiej "
        "pory wykluczyć."
    ),
    "missing_forecast": "prognoza jej nie obejmuje",
    "outdoors_only": (
        "Ocena dotyczy tylko powietrza na zewnątrz, a nie tego, czy pomieszczenia "
        "wymagają wietrzenia."
    ),
    "pm25": "PM2.5 na zewnątrz {value}",
    "cold_air": "na zewnątrz {value}, poniżej twojego minimum ({minimum})",
    "minimum_raised": (
        "{minimum}, po podniesieniu z {configured} na podstawie twoich ocen"
    ),
    "heat": "na zewnątrz {value}, gorąco",
    "name_pm25": "PM2.5 na zewnątrz",
    "check_precipitation": "opady",
    "brief_good_air": "Dobre powietrze na zewnątrz",
    "brief_good": "Korzystnie na zewnątrz",
    "brief_dry": "Korzystnie na zewnątrz",
    "brief_until": "Do {time}",
    "brief_until_day": "Koniec {day} o {time}",
    "brief_throughout": "W całej prognozie",
    "brief_good_day": "Korzystnie {day} o {time}",
    "brief_pm25": "PM2.5 na zewnątrz {value}",
    "brief_cold_air": "{value}, poniżej minimum ({minimum})",
    "brief_heat": "Gorąco, {value}",
    "brief_check_precipitation": "opady",
    "day_until": "do {end}",
    "day_favourable": "Korzystnie {times}",
    "day_less_favourable": "Mniej korzystnie {times}",
}

CREDITS: Catalogue = {
    "adapted": ", adaptacja: SkyLuma",
    "open_meteo": "Dane pogodowe: Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Dane pogodowe: OpenWeather, za pośrednictwem SkyLuma",
    "other": "Dane pogodowe za pośrednictwem SkyLuma",
    "uv": "Indeks UV: CAMS za pośrednictwem Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Prognoza jakości powietrza: CAMS za pośrednictwem Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Prognoza jakości powietrza, UV i pyłków: CAMS za pośrednictwem "
        "Open-Meteo.com (CC BY 4.0)"
    ),
    "pollen_levels": (
        "Poziomy pyłków wyznacza SkyLuma na podstawie prognozowanej średniej dobowej "
        "i klas MeteoSwiss: to szacunek modelu, a nie pomiar ani oficjalne "
        "ostrzeżenie."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Lokalizacja",
)

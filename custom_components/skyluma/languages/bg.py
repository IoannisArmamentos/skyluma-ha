"""SkyLuma in Bulgarian."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Проветрете за кратко: {indoor}, {outdoor} и {temperature}.",
    "do_not_ventilate": "Избягвайте проветряването заради {causes}: {facts}.",
    "no_action_needed": "Не е нужно да проветрявате: {indoor}.",
    "no_recommendation": (
        "Няма препоръка: {indoor}, но по прогноза концентрацията на PM2.5 навън е "
        "{value} μg/m³, между прага за чист въздух ({clean}) и прага за замърсен "
        "въздух ({polluted})."
    ),
    "ventilate_humidity": (
        "Проветрете за кратко: {humidity}, {moisture}, {outdoor} и {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Избягвайте проветряването заради влажния въздух навън: {humidity} и "
        "{moisture}."
    ),
    "outdoor_air_not_drier": (
        "Няма препоръка: {humidity}, но проветряването едва ли би я понижило, защото "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Няма препоръка: {indoor}, но с проветряването ще влезе топлина, защото "
        "{heat}.{moderate} Ако можете, ограничете източника на замърсяване и "
        "използвайте аспиратор или пречиствател на въздух, ако имате."
    ),
    "too_hot_for_humidity": (
        "Избягвайте проветряването заради горещината навън: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, по-висока от тази в помещението ({room} {unit})",
    "hotter_than_last": (
        "{outside}, а при последното отчитане в помещението е било {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (праг: поне {limit}), а текущата температура в помещението не е "
        "известна"
    ),
    "outside_estimate": "по оценка температурата навън е {value} {unit}",
    "outside_forecast": "по прогноза температурата навън е {value} {unit}",
    "and_moderate": (
        " По прогноза концентрацията на PM2.5 навън е {value} μg/m³, над прага за "
        "чист въздух ({clean})."
    ),
    "insufficient_data": "Няма достатъчно данни за препоръка: {problems}.",
    "and": " и ",
    "next_problem": "; ",
    "indoor_pm25": (
        "концентрацията на PM2.5 в помещението е {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_pm25": (
        "по прогноза концентрацията на PM2.5 навън е {value} μg/m³ ({comparison} "
        "{limit})"
    ),
    "outdoor_temperature_estimate": (
        "по оценка температурата навън е {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "по прогноза температурата навън е {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "влажността в помещението е {value}% ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "влажността в помещението е {value}% (препоръката започна при праг {limit} и "
        "приключва под {end})"
    ),
    "drier": (
        "въздухът навън съдържа с {value} g/m³ по-малко влага ({comparison} {limit})"
    ),
    "more_humid": (
        "въздухът навън съдържа с {value} g/m³ повече влага ({comparison} {limit})"
    ),
    "hardly_drier": (
        "въздухът навън съдържа само с {value} g/m³ по-малко влага ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "въздухът навън съдържа приблизително същото количество влага",
    "not_drier": "въздухът навън не съдържа по-малко влага",
    "limit_raised": "{limit}, повишен от {configured} според вашите оценки",
    "at_or_above": "праг: поне",
    "at_or_below": "праг: най-много",
    "below": "под прага от",
    "at_least": "праг: поне",
    "cause_outdoor_pm25_high": "замърсения въздух",
    "cause_outdoor_temperature_too_low": "ниската температура навън",
    "name_indoor_pm25": "PM2.5 в помещението",
    "name_indoor_temperature": "температурата в помещението",
    "name_indoor_humidity": "влажността в помещението",
    "name_outdoor_humidity": "влажността навън",
    "name_outdoor_pm25": "PM2.5 навън",
    "name_outdoor_temperature": "температурата навън",
    "unusable": "{status} за {name}",
    "unusable_because": "{status} за {name} ({why})",
    "status_missing": "липсват данни",
    "status_stale": "остарели данни",
    "status_invalid": "невалидни данни",
    "why_not_configured": (
        "не е избран сензор; изберете го чрез „Конфигуриране“ на страницата на "
        "интеграцията"
    ),
    "why_entity_not_found": "избраният сензор не съществува",
    "why_entity_removed": (
        "избраният сензор е премахнат; изберете друг чрез „Конфигуриране“"
    ),
    "why_entity_disabled": (
        "избраният сензор е деактивиран; активирайте го или изберете друг чрез "
        "„Конфигуриране“"
    ),
    "why_entity_replaced": (
        "избраният сензор е заменен от друг обект; потвърдете го или го сменете чрез "
        "„Конфигуриране“"
    ),
    "why_unavailable": "сензорът е недостъпен",
    "why_unknown": "сензорът още няма стойност",
    "why_no_data": "не са получени от SkyLuma",
    "why_value_not_reported": "SkyLuma не дава стойност",
    "why_period_not_covered": "прогнозата не обхваща настоящия момент",
    "why_not_numeric": "стойността не е число",
    "why_unsupported_unit": "мерната единица не се поддържа",
    "why_out_of_range": "стойността е неправдоподобна",
    "why_future_timestamp": "стойността е с бъдещ час",
    "why_too_old": "последната стойност е твърде стара",
    "moisture_less": (
        " Въздухът навън съдържа по-малко влага от въздуха в помещението ({outdoor} "
        "срещу {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Въздухът навън не съдържа по-малко влага от въздуха в помещението "
        "({outdoor} срещу {indoor} g/m³)."
    ),
    "pm25_not_measured": " PM2.5 в помещението не се измерва.",
    "humidity_not_checked": (
        " Влажността в помещението не беше проверена: {problems}."
    ),
    "room_not_checked": (
        " Не можа да се провери дали в помещението е много по-хладно, отколкото навън: "
        "{problem}."
    ),
    "drier_but_cold": (
        " Влажността в помещението е висока, а въздухът навън съдържа по-малко влага, "
        "но температурата навън е под вашия минимум."
    ),
    "brief_ventilate": "Високо PM2.5 в помещението · {indoor} μg/m³",
    "brief_no_action_needed": "Ниско PM2.5 в помещението · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 навън · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Високо PM2.5 навън · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Твърде студено навън · {temperature}",
    "brief_room_unchecked": "Вътре: PM2.5 {indoor} μg/m³ · Неизвестна темп.",
    "brief_too_hot_for_pm25": "PM2.5 вътре {indoor} μg/m³ · Горещо навън",
    "brief_outdoor_temperature_too_high": "Твърде горещо навън · {temperature}",
    "brief_ventilate_humidity": "Висока влажност в помещението · {humidity}%",
    "brief_continuing": "Все още повишена влажност вътре · {humidity}%",
    "brief_outdoor_air_more_humid": "Навън е по-влажно, отколкото вътре",
    "brief_outdoor_air_not_drier": "Висока влажност · Навън не е достатъчно сухо",
    "brief_humidity_acceptable": "Влажността вътре не е висока · {humidity}%",
    "brief_humidity_not_checked": "Ниско PM2.5 вътре · Непроверена влажност",
    "brief_both": "Високо PM2.5 навън · Твърде студено",
    "brief_more": "{problem} · Още {count}",
    "brief_missing": "Няма данни за {name}",
    "brief_stale": "Стари данни за {name}",
    "brief_invalid": "Невалидни данни за {name}",
    "brief_not_configured": "Няма сензор за {name}",
    "brief_entity_not_found": "Не е намерен сензор за {name}",
    "brief_entity_removed": "Премахнат сензор за {name}",
    "brief_entity_disabled": "Деактивиран сензор за {name}",
    "brief_entity_replaced": "Заменен сензор за {name}",
    "brief_name_outdoor_temperature": "температурата навън",
    "brief_name_indoor_temperature": "температурата в помещението",
}

DIRECT: Catalogue = {
    "why_no_data": "не са получени от Open-Meteo",
    "why_value_not_reported": "Open-Meteo не дава стойност",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Няма актуална прогноза за времето, затова не може да се прецени дали е "
        "подходящо за сушене на пране навън."
    ),
    "start_favourable": (
        "Времето е благоприятно за простиране навън сега: следващите {hours} часа "
        "отговарят на всички проверявани условия."
    ),
    "start_favourable_unchecked": (
        "Доколкото можа да се провери, времето е благоприятно за простиране навън "
        "сега: нито една от направените проверки за следващите {hours} часа не "
        "говори против."
    ),
    "start_less_favourable": (
        "Времето е по-малко благоприятно за простиране навън сега: {reasons}."
    ),
    "start_unfavourable": (
        "Времето е неблагоприятно за простиране навън сега: {reasons}."
    ),
    "start_unknown": (
        "Няма достатъчно данни, за да се прецени дали времето е подходящо за "
        "простиране навън сега: {reasons}."
    ),
    "current_differs": (
        "Само за този час времето е {level}, но за прането са нужни {hours} "
        "подходящи часа подред."
    ),
    "best": "Най-доброто време в прогнозата: {window}, {level}.",
    "best_because": "Най-доброто време в прогнозата: {window}, {level} ({reasons}).",
    "first_favourable": "Първото благоприятно време: {window}.",
    "earlier": "По-рано: {window}, {level}.",
    "earlier_because": "По-рано: {window}, {level} ({reasons}).",
    "none": (
        "В прогнозата, която стига до {time} {day}, няма подходящо време с "
        "продължителност поне {hours} часа между {start} и {end}."
    ),
    "none_uncertain": (
        "Не е намерено подходящо време с продължителност поне {hours} часа между "
        "{start} и {end}, но данните в прогнозата, която стига до {time} {day}, не са "
        "достатъчни, за да се изключи такова време."
    ),
    "limits": "Основни пречки: {reasons}.",
    "not_checked": "Не е проверено: {checks}.",
    "later": "{reason}, от {time}",
    "next_reason": "; ",
    "and": " и ",
    "now_until": "отсега до {time} (прострете най-късно в {last})",
    "now_until_day": "отсега до {time} {day}",
    "range": "{day} от {start} до {end}",
    "today": "днес",
    "tomorrow": "утре",
    # With their preposition, as they stand in every sentence.
    "weekdays": (
        "в понеделник,във вторник,в сряда,в четвъртък,в петък,в събота,в неделя"
    ),
    "level_favourable": "благоприятно",
    "level_less_favourable": "по-малко благоприятно",
    "level_unfavourable": "неблагоприятно",
    "level_unknown": "без оценка",
    "condition": "{condition} по прогноза",
    "freezing_air": "температура на въздуха {value}, прането ще замръзне",
    "cold_air": "температура на въздуха {value}, прането съхне бавно",
    "too_wet": "твърде мокро ({detail})",
    "rain_chance": "вероятност за валежи {chance}%",
    "rain_amount": "валежи до {amount} за час",
    "rain_trace": "валежи под {amount} за час",
    "less_than": "<{amount}",
    "wind": "вятър {value}",
    "calm": "слаб вятър ({value})",
    "gusts": "пориви {value}",
    "humidity": "влажност {value}%",
    "near_dew": (
        "температура на въздуха близо до точката на оросяване (разлика {value})"
    ),
    "low_sun": "малко слънце ({value} W/m²)",
    "dark": "тъмно",
    "outside_suggested_hours": "извън часовете от {start} до {end}",
    "missing": "липсват данни ({name})",
    "missing_forecast": "прогнозата не обхваща изцяло следващите {hours} часа",
    "name_temperature": "температура",
    "name_precipitation": "валежи",
    "name_wind": "вятър",
    "name_humidity": "влажност",
    "check_condition": "вид на времето",
    "check_gusts": "пориви",
    "check_dew_point": "точка на оросяване",
    "check_solar_radiation": "слънчево греене",
    "check_daylight": "дневна светлина",
    "type_thunderstorm": "гръмотевична буря",
    "type_thunderstorm_hail": "гръмотевична буря с градушка",
    "type_freezing_rain": "заледяващ дъжд",
    "type_freezing_drizzle": "заледяващ ръмеж",
    "type_snow": "сняг",
    "type_snow_showers": "краткотраен сняг",
    "type_sleet": "мокър сняг",
    "type_tornado": "торнадо",
    "type_ash": "вулканична пепел",
    "type_squall": "шквал",
    "type_smoke": "дим",
    "type_dust": "прах или пясък",
    "brief": "{reason} · {detail}",
    "brief_dry": "Без валежи",
    "brief_good": "Добри условия",
    "brief_hours": "{verdict} за {hours} часа",
    "brief_unchecked": "{verdict} · {check}: няма данни",
    "brief_unchecked_several": "{verdict} · Непроверени: {count}",
    "brief_check_condition": "вид на времето",
    "brief_check_gusts": "пориви",
    "brief_check_dew_point": "точка на оросяване",
    "brief_check_solar_radiation": "слънце",
    "brief_check_daylight": "дневна светлина",
    "brief_no_forecast": "Няма актуална прогноза",
    "brief_missing": "Няма данни: {name}",
    "brief_missing_several": "Непълна прогноза",
    "brief_name_precipitation": "валежи",
    "brief_thunderstorm": "Гръмотевици",
    "brief_rain": "Дъжд",
    "brief_rain_risk": "Риск от дъжд",
    "brief_freezing_air": "Мраз",
    "brief_cold_air": "Хладно",
    "brief_wind": "Силен вятър",
    "brief_calm": "Слаб вятър",
    "brief_gusts": "Силни пориви",
    "brief_too_humid": "Твърде влажно",
    "brief_humidity": "Влажно",
    "brief_near_dew": "Влажен въздух",
    "brief_low_sun": "Малко слънце",
    "brief_dark": "Тъмно навън",
    "brief_dark_later": "Тъмно",
    "brief_too_early": "Твърде рано",
    "brief_too_late": "Късно е за днес",
    "brief_none": "Няма подходящо време в прогнозата",
    "brief_none_uncertain": "Не е намерено време · Непълна прогноза",
    "brief_this_hour": "{reason} в този час",
    "brief_at": "{reason} в {time}",
    "brief_start_by": "Прострете най-късно в {time}",
    "brief_better_from": "По-добре от {time}",
    "brief_better_at": "По-добре в {time}",
    "brief_better_day": "По-добре {day} в {time}",
    "brief_good_from": "Благоприятно от {time}",
    "brief_good_at": "Благоприятно в {time}",
    "brief_good_day": "{day} в {time}",
    "brief_ok_from": "Приемливо от {time}",
    "brief_ok_at": "Приемливо в {time}",
    "brief_ok_day": "Приемливо {day} в {time}",
    "day_start_between": "Прострете между {first} и {last}",
    "day_start_by": "Прострете най-късно в {last}",
    "day_start_at": "Прострете в {last}",
    "day_dry": "Без валежи",
    "day_hardly_wet": "Малък риск от дъжд",
    "day_not_ideal": "Не е идеално: {reasons}",
    "day_unchecked": "{checks}: няма данни",
    "day_range": "{start}–{end}",
    "day_until": "До {end}",
    "day_two": "{first} и {second}",
    "day_until_two": "{first}, после {second}",
    "air_quality": "{category} качество на въздуха ({scale})",
    "scale_european": "европейски индекс",
    "scale_us": "американски индекс",
    "category_poor": "лошо",
    "category_very-poor": "много лошо",
    "category_extremely-poor": "изключително лошо",
    "category_unhealthy": "нездравословно",
    "category_very-unhealthy": "много нездравословно",
    "category_hazardous": "опасно",
    "check_air_quality": "качество на въздуха",
    "brief_check_air_quality": "качество на въздуха",
    "brief_air_quality": "Лошо качество на въздуха",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Няма актуална прогноза, затова не може да се прецени времето за каране на "
        "мотоциклет."
    ),
    "start_favourable": (
        "Времето е благоприятно за каране на мотоциклет сега: следващият час "
        "отговаря на всички проверявани условия."
    ),
    "start_favourable_unchecked": (
        "Доколкото можа да се провери, времето е благоприятно за каране на мотоциклет "
        "сега: нито една от направените проверки за следващия час не говори против."
    ),
    "start_less_favourable": (
        "Времето е по-малко благоприятно за каране на мотоциклет сега: {reasons}."
    ),
    "start_unfavourable": (
        "Времето е неблагоприятно за каране на мотоциклет сега: {reasons}."
    ),
    "start_unknown": (
        "Няма достатъчно данни, за да се прецени времето за каране на мотоциклет "
        "сега: {reasons}."
    ),
    "current_differs": (
        "Само за този час времето е {level}, но едночасово каране навлиза и в "
        "следващия."
    ),
    "wind_and_gusts": "По прогноза: вятър до {wind}, пориви до {gusts}.",
    "wind_only": "По прогноза: вятър до {wind}.",
    "gusts_unknown": "Поривите не са известни и може да са по-силни.",
    "none": (
        "В прогнозата, която стига до {time} {day}, няма подходящо време с "
        "продължителност поне един час между {start} и {end}."
    ),
    "none_uncertain": (
        "Не е намерено подходящо време с продължителност поне един час между {start} и "
        "{end}, но данните в прогнозата, която стига до {time} {day}, не са "
        "достатъчни, за да се изключи такова време."
    ),
    "latest_start": (
        "Последно тръгване за един час каране при благоприятно време: {time}."
    ),
    "too_wet": "{detail}",
    "frostbite": "усеща се като {value}, висок риск от измръзване",
    "heat": "усеща се като {value}, горещо за каране",
    "cold_air": "температура на въздуха {value}, студено за каране",
    "near_freezing": (
        "температура на въздуха близо до точката на замръзване или под нея ({value})"
    ),
    "ice_possible": (
        "възможен е лед: температура на въздуха {value} и валежи по прогноза сега "
        "или през предишните три часа"
    ),
    "rain_uncertain": "прогнозата сочи дъжд, но в нищожно количество",
    "wind_gusts_unknown": (
        "вятър {value} с неизвестни пориви, които може да са по-силни"
    ),
    "recent_rain": "валежи по прогноза за предишните часове",
    "visibility": "видимост {value}",
    "missing_forecast": "прогнозата не обхваща изцяло следващия час",
    "check_visibility": "видимост",
    "check_recent_rain": "валежи в предишните часове",
    "type_fog": "мъгла",
    "type_mist": "лека мъгла",
    "brief_good": "Малък риск от дъжд",
    "brief_wind": "Силен вятър",
    "brief_wind_gusts_unknown": "Неизвестни пориви",
    "brief_wind_up_to": "Вятър {wind}",
    "brief_wind_only": "Вятър {wind}, неизвестни пориви",
    "brief_gusts_up_to": "Пориви {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "brief_improves_from": "Подобрение от {time}",
    "brief_improves_at": "Подобрение в {time}",
    "brief_improves_day": "Подобрение {day} в {time}",
    "brief_check_visibility": "видимост",
    "brief_check_recent_rain": "скорошни валежи",
    "brief_frostbite": "Екстремен студ",
    "brief_heat": "Горещо",
    "brief_cold_air": "Студено",
    "brief_near_freezing": "Почти мраз",
    "brief_ice_possible": "Възможен лед",
    "brief_rain_uncertain": "Несигурен дъжд",
    "brief_below_freezing": "Мраз",
    "brief_recent_rain": "Скорошни валежи",
    "brief_visibility": "Лоша видимост",
    "day_gusts": "Пориви до {gusts}",
    "day_wind_only": "Вятър до {wind}, неизвестни пориви",
    "now_until": "отсега до {time} (тръгнете най-късно в {last})",
    "day_time": "{day} в {time}",
    "brief_start_by": "Последно тръгване: {time}",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Няма актуална прогноза за времето, затова не могат да се преценят "
        "условията навън за проветряване."
    ),
    "start_favourable": "Условията навън са благоприятни за проветряване в този час.",
    "start_favourable_unchecked": (
        "Доколкото можа да се провери, условията навън са благоприятни за "
        "проветряване в този час."
    ),
    "start_less_favourable": (
        "Условията навън са по-малко благоприятни за проветряване в този час: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Условията навън са неблагоприятни за проветряване в този час: {reasons}."
    ),
    "start_unknown": (
        "Няма достатъчно данни, за да се преценят условията навън в този час: "
        "{reasons}."
    ),
    "best": "Най-добрите условия навън в прогнозата: {window}.",
    "earlier": "Благоприятно време преди това: {window}.",
    "now_until": "отсега до {time}",
    "none": (
        "В прогнозата, която стига до {time} {day}, няма благоприятно време между "
        "{start} и {end}."
    ),
    "none_uncertain": (
        "Не е намерено благоприятно време между {start} и {end}, но данните в "
        "прогнозата, която стига до {time} {day}, не са достатъчни, за да се изключи "
        "такова време."
    ),
    "none_later": (
        "В прогнозата, която стига до {time} {day}, няма по-късно благоприятно време "
        "между {start} и {end}."
    ),
    "none_later_uncertain": (
        "Не е намерено по-късно благоприятно време между {start} и {end}, но данните в "
        "прогнозата, която стига до {time} {day}, не са достатъчни, за да се изключи "
        "такова време."
    ),
    "missing_forecast": "прогнозата не го обхваща",
    "outdoors_only": (
        "Това се отнася само за въздуха навън, а не за това дали помещенията ви имат "
        "нужда от проветряване."
    ),
    "pm25": "PM2.5 навън {value}",
    "cold_air": "{value} навън, под вашия минимум ({minimum})",
    "minimum_raised": "{minimum}, повишен от {configured} според вашите оценки",
    "heat": "{value} навън, горещо",
    "name_pm25": "PM2.5 навън",
    "check_precipitation": "валежи",
    "brief_good_air": "Добър въздух навън",
    "brief_good": "Благоприятно навън",
    "brief_dry": "Благоприятно навън",
    "brief_until": "До {time}",
    "brief_until_day": "До {time} {day}",
    "brief_throughout": "През цялата прогноза",
    "brief_good_day": "Благоприятно {day} в {time}",
    "brief_pm25": "PM2.5 навън {value}",
    "brief_cold_air": "{value}, под минимума от {minimum}",
    "brief_heat": "Горещо, {value}",
    "brief_check_precipitation": "валежи",
    "day_until": "до {end}",
    "day_favourable": "Благоприятно {times}",
    "day_less_favourable": "По-малко благоприятно {times}",
}

CREDITS: Catalogue = {
    "adapted": ", адаптация: SkyLuma",
    "open_meteo": "Данни за времето от Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Данни за времето от OpenWeather, предоставени чрез SkyLuma",
    "other": "Данни за времето, предоставени чрез SkyLuma",
    "uv": "UV индекс от CAMS чрез Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Прогноза за качеството на въздуха от CAMS чрез Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Прогноза за качеството на въздуха, UV и полена от CAMS чрез Open-Meteo.com "
        "(CC BY 4.0)"
    ),
    "pollen_levels": (
        "Нивата на полена се определят от SkyLuma по средната дневна стойност в "
        "прогнозата и класовете на MeteoSwiss: това е оценка на модел, а не "
        "измерване или официално предупреждение."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Местоположение",
)

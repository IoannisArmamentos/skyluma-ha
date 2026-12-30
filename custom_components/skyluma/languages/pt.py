"""SkyLuma in Portuguese."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Ventile por pouco tempo: {indoor}, {outdoor} e {temperature}.",
    "do_not_ventilate": "Evite ventilar devido {causes}: {facts}.",
    "no_action_needed": "Não é preciso ventilar: {indoor}.",
    "no_recommendation": (
        "Sem recomendação: {indoor}, mas o nível de PM2.5 exterior previsto é de "
        "{value} μg/m³, entre o limite de ar limpo ({clean}) e o de ar poluído "
        "({polluted})."
    ),
    "ventilate_humidity": (
        "Ventile por pouco tempo: {humidity}, {moisture}, {outdoor} e {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Evite ventilar devido à humidade do ar exterior: {humidity} e {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Sem recomendação: {humidity}, mas ventilar quase não a reduziria, porque "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Sem recomendação: {indoor}, mas ao ventilar entraria calor, porque "
        "{heat}.{moderate} Se puder, reduza a fonte de partículas e use um "
        "exaustor ou um purificador de ar, se tiver."
    ),
    "too_hot_for_humidity": (
        "Evite ventilar devido ao calor no exterior: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside}, superior à interior ({room} {unit})",
    "hotter_than_last": "{outside} e a interior era de {room} {unit} na última leitura",
    "hot_room_unknown": (
        "{outside} (igual ou superior a {limit}) e não se conhece a temperatura "
        "interior atual"
    ),
    "outside_estimate": "a temperatura exterior estimada é de {value} {unit}",
    "outside_forecast": "a temperatura exterior prevista é de {value} {unit}",
    "and_moderate": (
        " O nível de PM2.5 exterior previsto é de {value} μg/m³, acima do limite de ar "
        "limpo ({clean})."
    ),
    "insufficient_data": "Dados insuficientes para uma recomendação: {problems}.",
    "and": " e ",
    "next_problem": "; ",
    "indoor_pm25": (
        "o nível de PM2.5 interior é de {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_pm25": (
        "o nível de PM2.5 exterior previsto é de {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "a temperatura exterior estimada é de {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "a temperatura exterior prevista é de {value} {unit} ({comparison} {limit})"
    ),
    "indoor_humidity": "a humidade interior é de {value}% ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "a humidade interior é de {value}% (a recomendação começou em {limit} e "
        "termina abaixo de {end})"
    ),
    "drier": (
        "o ar exterior contém {value} g/m³ a menos de humidade ({comparison} {limit})"
    ),
    "more_humid": (
        "o ar exterior contém {value} g/m³ a mais de humidade ({comparison} {limit})"
    ),
    "hardly_drier": (
        "o ar exterior contém apenas {value} g/m³ a menos de humidade ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "o ar exterior contém mais ou menos a mesma humidade",
    "not_drier": "o ar exterior não contém menos humidade",
    "limit_raised": "{limit}, aumentado a partir de {configured} pelas suas avaliações",
    "at_or_above": "igual ou superior a",
    "at_or_below": "igual ou inferior a",
    "below": "inferior a",
    "at_least": "pelo menos",
    "cause_outdoor_pm25_high": "à poluição do ar exterior",
    "cause_outdoor_temperature_too_low": "à baixa temperatura exterior",
    "name_indoor_pm25": "PM2.5 interior",
    "name_indoor_temperature": "temperatura interior",
    "name_indoor_humidity": "humidade interior",
    "name_outdoor_humidity": "humidade exterior",
    "name_outdoor_pm25": "PM2.5 exterior",
    "name_outdoor_temperature": "temperatura exterior",
    "unusable": "{status} de {name}",
    "unusable_because": "{status} de {name} ({why})",
    "status_missing": "faltam dados",
    "status_stale": "dados desatualizados",
    "status_invalid": "dados inválidos",
    "why_not_configured": (
        "nenhum sensor selecionado; escolha um em «Configurar», na página da integração"
    ),
    "why_entity_not_found": "o sensor selecionado não existe",
    "why_entity_removed": (
        "o sensor selecionado foi removido; selecione outro em «Configurar»"
    ),
    "why_entity_disabled": (
        "o sensor selecionado está desativado; ative-o ou selecione outro em "
        "«Configurar»"
    ),
    "why_entity_replaced": (
        "o sensor selecionado foi substituído por outra entidade; confirme-a ou "
        "altere-a em «Configurar»"
    ),
    "why_unavailable": "o sensor está indisponível",
    "why_unknown": "o sensor ainda não tem nenhum valor",
    "why_no_data": "o SkyLuma não os forneceu",
    "why_value_not_reported": "o SkyLuma não indica nenhum valor",
    "why_period_not_covered": "a previsão não abrange o momento atual",
    "why_not_numeric": "o valor não é um número",
    "why_unsupported_unit": "a unidade não é suportada",
    "why_out_of_range": "o valor não é plausível",
    "why_future_timestamp": "a hora do valor está no futuro",
    "why_too_old": "o último valor é demasiado antigo",
    "moisture_less": (
        " O ar exterior contém menos humidade do que o interior ({outdoor} contra "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " O ar exterior não contém menos humidade do que o interior ({outdoor} contra "
        "{indoor} g/m³)."
    ),
    "pm25_not_measured": " O nível de PM2.5 interior não é medido.",
    "humidity_not_checked": " A humidade interior não foi verificada: {problems}.",
    "room_not_checked": (
        " Não foi possível verificar se o interior está muito mais fresco do que o "
        "exterior: {problem}."
    ),
    "drier_but_cold": (
        " A humidade interior é elevada e o ar exterior contém menos, mas a "
        "temperatura exterior está abaixo do seu mínimo."
    ),
    "brief_ventilate": "PM2.5 interior elevado · {indoor} μg/m³",
    "brief_no_action_needed": "PM2.5 interior baixo · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 exterior · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "PM2.5 exterior elevado · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Demasiado frio lá fora · {temperature}",
    "brief_room_unchecked": "Interior: PM2.5 {indoor} μg/m³ · Temp. desconhecida",
    "brief_too_hot_for_pm25": "PM2.5 interior {indoor} μg/m³ · Calor lá fora",
    "brief_outdoor_temperature_too_high": "Demasiado calor lá fora · {temperature}",
    "brief_ventilate_humidity": "Humidade interior elevada · {humidity}%",
    "brief_continuing": "Humidade interior ainda alta · {humidity}%",
    "brief_outdoor_air_more_humid": "Mais humidade lá fora do que dentro",
    "brief_outdoor_air_not_drier": "Humidade elevada · Pouca diferença lá fora",
    "brief_humidity_acceptable": "A humidade interior não é elevada · {humidity}%",
    "brief_humidity_not_checked": "PM2.5 interior baixo · Humidade por verificar",
    "brief_both": "PM2.5 exterior elevado · Demasiado frio",
    "brief_more": "{problem} · mais {count}",
    "brief_missing": "Faltam dados de {name}",
    "brief_stale": "Dados antigos de {name}",
    "brief_invalid": "Dados inválidos de {name}",
    "brief_not_configured": "Sem sensor de {name}",
    "brief_entity_not_found": "Sensor de {name} não encontrado",
    "brief_entity_removed": "Sensor de {name} removido",
    "brief_entity_disabled": "Sensor de {name} desativado",
    "brief_entity_replaced": "Sensor de {name} substituído",
    "brief_name_outdoor_temperature": "temperatura exterior",
    "brief_name_indoor_temperature": "temperatura interior",
}

DIRECT: Catalogue = {
    "why_no_data": "a Open-Meteo não os forneceu",
    "why_value_not_reported": "a Open-Meteo não indica nenhum valor",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
    "no_forecast": (
        "Não há nenhuma previsão do tempo em uso, por isso não é possível avaliar a "
        "secagem da roupa lá fora."
    ),
    "start_favourable": (
        "Condições favoráveis para estender a roupa agora: as próximas {hours} horas "
        "cumprem todos os critérios."
    ),
    "start_favourable_unchecked": (
        "Condições favoráveis para estender a roupa agora, até onde foi possível "
        "verificar: nenhuma das verificações feitas para as próximas {hours} horas "
        "indica o contrário."
    ),
    "start_less_favourable": (
        "Condições menos favoráveis para estender a roupa agora: {reasons}."
    ),
    "start_unfavourable": (
        "Condições desfavoráveis para estender a roupa agora: {reasons}."
    ),
    "start_unknown": (
        "Dados insuficientes para avaliar as condições para estender a roupa agora: "
        "{reasons}."
    ),
    "current_differs": (
        "Esta hora, por si só, é {level}, mas a roupa precisa de {hours} horas "
        "adequadas seguidas."
    ),
    "best": "Melhor período da previsão: {window}, {level}.",
    "best_because": "Melhor período da previsão: {window}, {level} ({reasons}).",
    "first_favourable": "Primeiro período favorável: {window}.",
    "earlier": "Antes: {window}, {level}.",
    "earlier_because": "Antes: {window}, {level} ({reasons}).",
    "none": (
        "Na previsão, que vai até {day} às {time}, não há nenhum período adequado de "
        "pelo menos {hours} horas entre as {start} e as {end}."
    ),
    "none_uncertain": (
        "Não foi encontrado nenhum período adequado de pelo menos {hours} horas entre "
        "as {start} e as {end}, mas faltam dados na previsão, que vai até {day} às "
        "{time}, para excluir essa possibilidade."
    ),
    "limits": "Principais limitações: {reasons}.",
    "not_checked": "Por verificar: {checks}.",
    "later": "{reason}, a partir das {time}",
    "next_reason": "; ",
    "and": " e ",
    "now_until": "de agora até às {time} (estenda a roupa o mais tardar às {last})",
    "now_until_day": "de agora até {day} às {time}",
    "range": "{day} das {start} às {end}",
    "today": "hoje",
    "tomorrow": "amanhã",
    "weekdays": (
        "segunda-feira,terça-feira,quarta-feira,quinta-feira,sexta-feira,sábado,domingo"
    ),
    "level_favourable": "favorável",
    "level_less_favourable": "menos favorável",
    "level_unfavourable": "desfavorável",
    "level_unknown": "não avaliado",
    "condition": "previsão de {condition}",
    "freezing_air": "ar a {value}, a roupa congelaria",
    "cold_air": "ar a {value}, a roupa seca devagar",
    "too_wet": "risco demasiado alto de a roupa se molhar ({detail})",
    "rain_chance": "{chance}% de probabilidade de precipitação",
    "rain_amount": "até {amount} por hora",
    "rain_trace": "menos de {amount} por hora",
    "less_than": "<{amount}",
    "wind": "vento de {value}",
    "calm": "pouco vento ({value})",
    "gusts": "rajadas de {value}",
    "humidity": "humidade de {value}%",
    "near_dew": "ar a apenas {value} do ponto de orvalho",
    "low_sun": "pouca insolação ({value} W/m²)",
    "dark": "sem luz do dia",
    "outside_suggested_hours": "fora do horário das {start} às {end}",
    "missing": "faltam dados de {name}",
    "missing_forecast": "a previsão não abrange por completo as próximas {hours} horas",
    "name_temperature": "temperatura",
    "name_precipitation": "precipitação",
    "name_wind": "vento",
    "name_humidity": "humidade",
    "check_condition": "tipo de tempo",
    "check_gusts": "rajadas",
    "check_dew_point": "ponto de orvalho",
    "check_solar_radiation": "insolação",
    "check_daylight": "luz do dia",
    "type_thunderstorm": "trovoada",
    "type_thunderstorm_hail": "trovoada com granizo",
    "type_freezing_rain": "chuva gelada",
    "type_freezing_drizzle": "chuvisco gelado",
    "type_snow": "neve",
    "type_snow_showers": "aguaceiros de neve",
    "type_sleet": "água-neve",
    "type_tornado": "tornado",
    "type_ash": "cinza vulcânica",
    "type_squall": "borrasca",
    "type_smoke": "fumo",
    "type_dust": "poeira ou areia",
    "brief": "{reason} · {detail}",
    "brief_dry": "Seco",
    "brief_good": "Bom tempo",
    "brief_hours": "{verdict} durante {hours} horas",
    "brief_unchecked": "{verdict}, {check} por verificar",
    "brief_unchecked_several": "{verdict}, {count} dados por verificar",
    "brief_check_condition": "tipo de tempo",
    "brief_check_gusts": "rajadas",
    "brief_check_dew_point": "ponto de orvalho",
    "brief_check_solar_radiation": "sol",
    "brief_check_daylight": "luz do dia",
    "brief_no_forecast": "Sem previsão atual",
    "brief_missing": "faltam dados de {name}",
    "brief_missing_several": "Previsão incompleta",
    "brief_name_precipitation": "chuva",
    "brief_thunderstorm": "Trovoada",
    "brief_rain": "Chuva",
    "brief_rain_risk": "Risco de chuva",
    "brief_freezing_air": "Ar gelado",
    "brief_cold_air": "Ar fresco",
    "brief_wind": "Vento forte",
    "brief_calm": "Pouco vento",
    "brief_gusts": "Rajadas fortes",
    "brief_too_humid": "Demasiada humidade",
    "brief_humidity": "Humidade elevada",
    "brief_near_dew": "Ar húmido",
    "brief_low_sun": "Pouco sol",
    "brief_dark": "Está escuro",
    "brief_dark_later": "Escuro",
    "brief_too_early": "Ainda é cedo",
    "brief_too_late": "Hoje já é tarde",
    "brief_none": "Nenhum período adequado na previsão",
    "brief_none_uncertain": "Nenhum período encontrado · Previsão parcial",
    "brief_this_hour": "{reason} a esta hora",
    "brief_at": "{reason} às {time}",
    "brief_start_by": "Estenda o mais tardar às {time}",
    "brief_better_from": "Melhor a partir das {time}",
    "brief_better_at": "Melhor às {time}",
    "brief_better_day": "Melhor {day} às {time}",
    "brief_good_from": "Favorável a partir das {time}",
    "brief_good_at": "Favorável às {time}",
    "brief_good_day": "{day} às {time}",
    "brief_ok_from": "Aceitável a partir das {time}",
    "brief_ok_at": "Aceitável às {time}",
    "brief_ok_day": "Aceitável {day} às {time}",
    "day_start_between": "Estenda entre as {first} e as {last}",
    "day_start_by": "Estenda o mais tardar às {last}",
    "day_start_at": "Estenda às {last}",
    "day_dry": "Seco",
    "day_hardly_wet": "Baixo risco de chuva",
    "day_not_ideal": "Não é ideal: {reasons}",
    "day_unchecked": "{checks} por verificar",
    "day_range": "{start}–{end}",
    "day_until": "Até às {end}",
    "day_two": "{first} e {second}",
    "day_until_two": "{first} e depois {second}",
    "air_quality": "qualidade do ar {category} ({scale})",
    "scale_european": "índice europeu",
    "scale_us": "índice dos EUA",
    "category_poor": "má",
    "category_very-poor": "muito má",
    "category_extremely-poor": "extremamente má",
    "category_unhealthy": "prejudicial",
    "category_very-unhealthy": "muito prejudicial",
    "category_hazardous": "perigosa",
    "check_air_quality": "qualidade do ar",
    "brief_check_air_quality": "qualidade do ar",
    "brief_air_quality": "Má qualidade do ar",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Não há nenhuma previsão do tempo em uso, por isso não é possível avaliar o "
        "tempo para andar de moto."
    ),
    "start_favourable": (
        "Tempo favorável para andar de moto agora: a próxima hora cumpre todos os "
        "critérios."
    ),
    "start_favourable_unchecked": (
        "Tempo favorável para andar de moto agora, até onde foi possível verificar: "
        "nenhuma das verificações feitas para a próxima hora indica o contrário."
    ),
    "start_less_favourable": (
        "Tempo menos favorável para andar de moto agora: {reasons}."
    ),
    "start_unfavourable": "Tempo desfavorável para andar de moto agora: {reasons}.",
    "start_unknown": (
        "Dados insuficientes para avaliar o tempo para andar de moto agora: {reasons}."
    ),
    "current_differs": (
        "Esta hora, por si só, é {level}, mas um percurso de uma hora prolonga-se até "
        "à seguinte."
    ),
    "wind_and_gusts": "Vento previsto até {wind}, com rajadas até {gusts}.",
    "wind_only": "Vento previsto até {wind}.",
    "gusts_unknown": "As rajadas são desconhecidas e podem ser mais fortes.",
    "now_until": "de agora até às {time} (saia o mais tardar às {last})",
    "none": (
        "Na previsão, que vai até {day} às {time}, não há nenhum período adequado de "
        "pelo menos uma hora entre as {start} e as {end}."
    ),
    "none_uncertain": (
        "Não foi encontrado nenhum período adequado de pelo menos uma hora entre as "
        "{start} e as {end}, mas faltam dados na previsão, que vai até {day} às "
        "{time}, para excluir essa possibilidade."
    ),
    "latest_start": (
        "Hora-limite de saída para ter uma hora de tempo favorável: {time}."
    ),
    "too_wet": "{detail}",
    "frostbite": "sensação térmica de {value}, risco elevado de queimaduras pelo frio",
    "heat": "sensação térmica de {value}, calor para andar de moto",
    "cold_air": "ar a {value}, frio para andar de moto",
    "near_freezing": "ar perto do ponto de congelação ou abaixo ({value})",
    "ice_possible": (
        "possível gelo (ar a {value} com precipitação prevista agora ou nas três horas "
        "anteriores)"
    ),
    "rain_uncertain": "o tipo de tempo é chuva, mas quase não se prevê precipitação",
    "wind_gusts_unknown": (
        "vento de {value} com rajadas desconhecidas, que podem ser mais fortes"
    ),
    "recent_rain": "precipitação prevista para as horas anteriores",
    "visibility": "visibilidade de {value}",
    "missing_forecast": "a previsão não abrange por completo a próxima hora",
    "check_visibility": "visibilidade",
    "check_recent_rain": "precipitação nas horas anteriores",
    "type_fog": "nevoeiro",
    "type_mist": "neblina",
    "brief_good": "Baixo risco de chuva",
    "brief_wind": "Vento forte",
    "brief_wind_gusts_unknown": "Rajadas desconhecidas",
    "brief_wind_up_to": "Vento {wind}",
    "brief_wind_only": "Vento {wind}, rajadas desconhecidas",
    "brief_gusts_up_to": "Rajadas {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "day_time": "{day} às {time}",
    "brief_start_by": "Saída o mais tardar: {time}",
    "brief_improves_from": "Melhora a partir das {time}",
    "brief_improves_at": "Melhora às {time}",
    "brief_improves_day": "Melhora {day} às {time}",
    "brief_check_visibility": "visibilidade",
    "brief_check_recent_rain": "chuva recente",
    "brief_frostbite": "Frio extremo",
    "brief_heat": "Calor",
    "brief_cold_air": "Frio",
    "brief_near_freezing": "Quase a gelar",
    "brief_ice_possible": "Possível gelo",
    "brief_rain_uncertain": "Chuva incerta",
    "brief_below_freezing": "Ar gelado",
    "brief_recent_rain": "Chuva recente",
    "brief_visibility": "Pouca visibilidade",
    "day_gusts": "Rajadas até {gusts}",
    "day_wind_only": "Vento até {wind}, rajadas desconhecidas",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Catalogue = {
    "no_forecast": (
        "Não há nenhuma previsão do tempo em uso, por isso não é possível avaliar as "
        "condições exteriores para ventilar."
    ),
    "start_favourable": (
        "As condições exteriores são favoráveis para ventilar a esta hora."
    ),
    "start_favourable_unchecked": (
        "As condições exteriores são favoráveis para ventilar a esta hora, até onde "
        "foi possível verificá-las."
    ),
    "start_less_favourable": (
        "As condições exteriores são menos favoráveis para ventilar a esta hora: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "As condições exteriores são desfavoráveis para ventilar a esta hora: "
        "{reasons}."
    ),
    "start_unknown": (
        "Dados insuficientes para avaliar as condições exteriores desta hora: "
        "{reasons}."
    ),
    "best": "Melhores condições exteriores da previsão: {window}.",
    "earlier": "Período favorável anterior: {window}.",
    "now_until": "de agora até às {time}",
    "none": (
        "Na previsão, que vai até {day} às {time}, não há nenhum período favorável "
        "entre as {start} e as {end}."
    ),
    "none_uncertain": (
        "Não foi encontrado nenhum período favorável entre as {start} e as {end}, mas "
        "faltam dados na previsão, que vai até {day} às {time}, para excluir essa "
        "possibilidade."
    ),
    "none_later": (
        "Na previsão, que vai até {day} às {time}, não há mais nenhum período "
        "favorável depois deste entre as {start} e as {end}."
    ),
    "none_later_uncertain": (
        "Não foi encontrado mais nenhum período favorável depois deste entre as "
        "{start} e as {end}, mas faltam dados na previsão, que vai até {day} às "
        "{time}, para excluir essa possibilidade."
    ),
    "missing_forecast": "a previsão não a abrange",
    "outdoors_only": (
        "Isto diz respeito apenas ao ar exterior, não à necessidade de ventilar a sua "
        "casa."
    ),
    "pm25": "PM2.5 exterior de {value}",
    "cold_air": "{value} no exterior, abaixo do seu mínimo de {minimum}",
    "minimum_raised": (
        "{minimum}, aumentado a partir de {configured} pelas suas avaliações"
    ),
    "heat": "calor no exterior ({value})",
    "name_pm25": "PM2.5 exterior",
    "check_precipitation": "precipitação",
    "brief_good_air": "Bom ar exterior",
    "brief_good": "Bom ar exterior",
    "brief_dry": "Bom ar exterior",
    "brief_until": "Até às {time}",
    "brief_until_day": "Até {day} às {time}",
    "brief_throughout": "Durante toda a previsão",
    "brief_good_day": "Favorável {day} às {time}",
    "brief_pm25": "PM2.5 exterior {value}",
    "brief_cold_air": "{value}, abaixo do mínimo de {minimum}",
    "brief_heat": "Calor, {value}",
    "brief_check_precipitation": "chuva",
    "day_until": "até às {end}",
    "day_favourable": "Favorável {times}",
    "day_less_favourable": "Menos favorável {times}",
}

CREDITS: Catalogue = {
    "adapted": ", com adaptação do SkyLuma",
    "open_meteo": "Dados meteorológicos da Open-Meteo.com (CC BY 4.0)",
    "open_weather": (
        "Dados meteorológicos da OpenWeather, fornecidos através do SkyLuma"
    ),
    "other": "Dados meteorológicos fornecidos através do SkyLuma",
    "uv": "Índice UV do CAMS através da Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Previsão da qualidade do ar do CAMS através da Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Previsão da qualidade do ar, UV e pólen do CAMS através da Open-Meteo.com (CC "
        "BY 4.0)"
    ),
    "pollen_levels": (
        "Os níveis de pólen são do SkyLuma, calculados a partir da média diária da "
        "previsão com as classes da MeteoSwiss: são uma estimativa de um modelo, não "
        "uma medição nem um aviso oficial."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Localização",
)

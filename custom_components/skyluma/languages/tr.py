"""SkyLuma in Turkish."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "i=İ,ı=I",
    "ventilate": "Kısa süre havalandırın: {indoor}, {outdoor} ve {temperature}.",
    "do_not_ventilate": "Şu anda {causes} nedeniyle havalandırmaktan kaçının: {facts}.",
    "no_action_needed": "Havalandırmaya gerek yok: {indoor}.",
    "no_recommendation": (
        "Öneri yok: {indoor}, ancak dış ortamdaki PM2.5 düzeyinin {value} μg/m³ olması "
        "bekleniyor; bu, temiz hava sınırı ({clean}) ile kirli hava sınırı "
        "({polluted}) arasında."
    ),
    "ventilate_humidity": (
        "Kısa süre havalandırın: {humidity}, {moisture}, {outdoor} ve {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Dış hava nemli olduğu için havalandırmaktan kaçının: {humidity} ve {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Öneri yok: {humidity}, ancak havalandırmak bunu pek düşürmez, çünkü "
        "{moisture}."
    ),
    "too_hot_for_pm25": (
        "Öneri yok: {indoor}, ancak havalandırırsanız içeri sıcak girer, çünkü "
        "{heat}.{moderate} Mümkünse kaynağı azaltın; varsa davlumbaz veya hava "
        "temizleyici kullanın."
    ),
    "too_hot_for_humidity": (
        "Dışarıdaki sıcak nedeniyle havalandırmaktan kaçının: {heat}. {humidity}."
    ),
    "hotter_than_room": "{outside} ve bu, oda sıcaklığından ({room} {unit}) yüksek",
    "hotter_than_last": "{outside}; odanın son bildirilen sıcaklığı ise {room} {unit}",
    "hot_room_unknown": (
        "{outside} ({limit} sınırında veya üzerinde) ve odanın şu anki sıcaklığı "
        "bilinmiyor"
    ),
    "outside_estimate": "dış ortam sıcaklığı {value} {unit} olarak hesaplanıyor",
    "outside_forecast": "dış ortam sıcaklığının {value} {unit} olması bekleniyor",
    "and_moderate": (
        " Dış ortamdaki PM2.5 düzeyinin {value} μg/m³ olması bekleniyor; bu, temiz "
        "hava sınırının ({clean}) üzerinde."
    ),
    "insufficient_data": "Öneri için yeterli veri yok: {problems}.",
    "and": " ve ",
    "next_problem": "; ",
    "indoor_pm25": "iç ortamdaki PM2.5 düzeyi {value} μg/m³ ({limit} {comparison})",
    "outdoor_pm25": (
        "dış ortamdaki PM2.5 düzeyinin {value} μg/m³ ({limit} {comparison}) olması "
        "bekleniyor"
    ),
    "outdoor_temperature_estimate": (
        "dış ortam sıcaklığı {value} {unit} ({limit} {comparison}) olarak hesaplanıyor"
    ),
    "outdoor_temperature_forecast": (
        "dış ortam sıcaklığının {value} {unit} ({limit} {comparison}) olması bekleniyor"
    ),
    "indoor_humidity": "iç ortam nemi %{value} ({limit} {comparison})",
    "indoor_humidity_continuing": (
        "iç ortam nemi %{value} (öneri {limit} değerinde başladı, {end} değerinin "
        "altında sona erer)"
    ),
    "drier": "dış hava {value} g/m³ daha az nem içeriyor ({limit} {comparison})",
    "more_humid": (
        "dış hava {value} g/m³ daha fazla nem içeriyor ({limit} {comparison})"
    ),
    "hardly_drier": (
        "dış hava yalnızca {value} g/m³ daha az nem içeriyor ({limit} {comparison})"
    ),
    "similar_moisture": "dış hava yaklaşık aynı miktarda nem içeriyor",
    "not_drier": "dış havadaki nem daha az değil",
    "limit_raised": "geri bildiriminizle {configured} değerinden yükseltilen {limit}",
    "at_or_above": "sınırında veya üzerinde",
    "at_or_below": "sınırında veya altında",
    "below": "sınırının altında",
    "at_least": "sınırında veya üzerinde",
    "cause_outdoor_pm25_high": "dış hava kirliliği",
    "cause_outdoor_temperature_too_low": "düşük dış ortam sıcaklığı",
    "name_indoor_pm25": "iç ortam PM2.5 verisi",
    "name_indoor_temperature": "iç ortam sıcaklık verisi",
    "name_indoor_humidity": "iç ortam nem verisi",
    "name_outdoor_humidity": "dış ortam nem verisi",
    "name_outdoor_pm25": "dış ortam PM2.5 verisi",
    "name_outdoor_temperature": "dış ortam sıcaklık verisi",
    "unusable": "{name} {status}",
    "unusable_because": "{name} {status} ({why})",
    "status_missing": "eksik",
    "status_stale": "güncel değil",
    "status_invalid": "geçersiz",
    "why_not_configured": (
        "seçili sensör yok; entegrasyonun sayfasında “Yapılandır” altından bir sensör "
        "seçin"
    ),
    "why_entity_not_found": "seçili sensör bulunmuyor",
    "why_entity_removed": (
        "seçili sensör kaldırıldı; “Yapılandır” altından başka bir sensör seçin"
    ),
    "why_entity_disabled": (
        "seçili sensör devre dışı; etkinleştirin veya “Yapılandır” altından başka bir "
        "sensör seçin"
    ),
    "why_entity_replaced": (
        "seçili sensörün yerini başka bir varlık aldı; “Yapılandır” altından onaylayın "
        "veya değiştirin"
    ),
    "why_unavailable": "sensör kullanılamıyor",
    "why_unknown": "sensörün henüz bir değeri yok",
    "why_no_data": "SkyLuma bu veriyi iletmedi",
    "why_value_not_reported": "SkyLuma değer bildirmiyor",
    "why_period_not_covered": "tahmin şu anı kapsamıyor",
    "why_not_numeric": "değer bir sayı değil",
    "why_unsupported_unit": "birim desteklenmiyor",
    "why_out_of_range": "değer olası sınırların dışında",
    "why_future_timestamp": "değerin zamanı gelecekte",
    "why_too_old": "son değer çok eski",
    "moisture_less": (
        " Dış hava, iç havadan daha az nem içeriyor (dışarıda {outdoor}, içeride "
        "{indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Dış havadaki nem iç havadakinden az değil (dışarıda {outdoor}, içeride "
        "{indoor} g/m³)."
    ),
    "pm25_not_measured": " İç ortamdaki PM2.5 düzeyi ölçülmüyor.",
    "humidity_not_checked": " İç ortam nemi denetlenmedi: {problems}.",
    "room_not_checked": (
        " Odanın dışarıdaki sıcaktan çok daha serin olup olmadığı denetlenemedi: "
        "{problem}."
    ),
    "drier_but_cold": (
        " İç ortam nemi yüksek ve dış hava daha az nem içeriyor, ancak dışarısı "
        "alt sınırınızdan daha soğuk."
    ),
    "brief_ventilate": "İç ortam PM2.5 yüksek · {indoor} μg/m³",
    "brief_no_action_needed": "İç ortam PM2.5 düşük · {indoor} μg/m³",
    "brief_no_recommendation": "Dış ortam PM2.5 · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Dış ortam PM2.5 yüksek · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Dışarısı çok soğuk · {temperature}",
    "brief_room_unchecked": "İçeride PM2.5 {indoor} μg/m³ · Sıcaklık bilinmiyor",
    "brief_too_hot_for_pm25": "İç ortam PM2.5 {indoor} μg/m³ · Dışarısı sıcak",
    "brief_outdoor_temperature_too_high": "Dışarısı çok sıcak · {temperature}",
    "brief_ventilate_humidity": "İç ortam nemi yüksek · %{humidity}",
    "brief_continuing": "İç ortam nemi hâlâ yüksekçe · %{humidity}",
    "brief_outdoor_air_more_humid": "Dışarısı içeriden daha nemli",
    "brief_outdoor_air_not_drier": "Nem yüksek · Dış hava yeterince kuru değil",
    "brief_humidity_acceptable": "İç ortam nemi yüksek değil · %{humidity}",
    "brief_humidity_not_checked": "İç ortam PM2.5 düşük · Nem denetlenmedi",
    "brief_both": "Dış ortam PM2.5 yüksek · Çok soğuk",
    "brief_more": "{problem} · {count} sorun daha",
    "brief_missing": "{name} eksik",
    "brief_stale": "{name} eski",
    "brief_invalid": "{name} geçersiz",
    "brief_not_configured": "{name} için sensör yok",
    "brief_entity_not_found": "{name} için sensör bulunamadı",
    "brief_entity_removed": "{name} için sensör kaldırıldı",
    "brief_entity_disabled": "{name} için sensör devre dışı",
    "brief_entity_replaced": "{name} için sensör değişti",
    "brief_name_outdoor_temperature": "dış ortam sıcaklık verisi",
    "brief_name_indoor_temperature": "iç ortam sıcaklık verisi",
}

DIRECT: Catalogue = {
    "why_no_data": "Open-Meteo bu veriyi iletmedi",
    "why_value_not_reported": "Open-Meteo değer bildirmiyor",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "%{value}",
    "first_letters": "i=İ,ı=I",
    "capital_inside": "",
    "no_forecast": (
        "Kullanılabilir bir hava tahmini yok, bu yüzden dışarıda çamaşır kurutma "
        "değerlendirilemiyor."
    ),
    "start_favourable": (
        "Şu an çamaşır asmak için uygun: önümüzdeki {hours} saat bütün denetimlerden "
        "geçiyor."
    ),
    "start_favourable_unchecked": (
        "Denetlenebildiği kadarıyla şu an çamaşır asmak için uygun: önümüzdeki {hours} "
        "saat için yapılan denetimlerin hiçbiri bir engel göstermiyor."
    ),
    "start_less_favourable": "Şu an çamaşır asmak için daha az uygun: {reasons}.",
    "start_unfavourable": "Şu an çamaşır asmak için uygun değil: {reasons}.",
    "start_unknown": (
        "Şu an çamaşır asmanın uygun olup olmadığını değerlendirmek için yeterli veri "
        "yok: {reasons}."
    ),
    "current_differs": (
        "Yalnızca bu saate bakılırsa koşullar {level}, ancak çamaşır için art arda "
        "{hours} uygun saat gerekir."
    ),
    "best": "Tahmindeki en iyi zaman: {window}; koşullar {level}.",
    "best_because": "Tahmindeki en iyi zaman: {window}; koşullar {level} ({reasons}).",
    "first_favourable": "İlk uygun zaman: {window}.",
    "earlier": "Daha erken: {window}; koşullar {level}.",
    "earlier_because": "Daha erken: {window}; koşullar {level} ({reasons}).",
    "none": (
        "Tahminde {start} ile {end} arasında en az {hours} saatlik uygun bir zaman "
        "yok; tahmin {day} saat {time} itibarıyla bitiyor."
    ),
    "none_uncertain": (
        "{start} ile {end} arasında en az {hours} saatlik uygun bir zaman bulunamadı; "
        "ancak {day} saat {time} itibarıyla biten tahminde, böyle bir zamanın "
        "olmadığını söylemeye yetecek veri yok."
    ),
    "limits": "Başlıca engeller: {reasons}.",
    "not_checked": "Denetlenmedi: {checks}.",
    "later": "saat {time} itibarıyla {reason}",
    "next_reason": "; ",
    "and": " ve ",
    "now_until": "şimdiden {time} saatine kadar (en geç asma saati: {last})",
    "now_until_day": "şimdiden {day} {time} saatine kadar",
    "range": "{day} {start}–{end}",
    "today": "bugün",
    "tomorrow": "yarın",
    "weekdays": "pazartesi,salı,çarşamba,perşembe,cuma,cumartesi,pazar",
    "level_favourable": "uygun",
    "level_less_favourable": "daha az uygun",
    "level_unfavourable": "uygun değil",
    "level_unknown": "değerlendirilmedi",
    "condition": "{condition} bekleniyor",
    "freezing_air": "hava {value}, çamaşır donar",
    "cold_air": "hava {value}, çamaşır yavaş kurur",
    "too_wet": "çamaşır ıslanabilir ({detail})",
    "rain_chance": "yağış olasılığı %{chance}",
    "rain_amount": "saatte en çok {amount}",
    "rain_trace": "saatte {amount} altında",
    "less_than": "<{amount}",
    "wind": "rüzgâr {value}",
    "calm": "az rüzgâr ({value})",
    "gusts": "rüzgâr hamlesi {value}",
    "humidity": "nem %{value}",
    "near_dew": "hava çiy noktasına çok yakın ({value} fark)",
    "low_sun": "az güneş ({value} W/m²)",
    "dark": "dışarısı karanlık",
    "outside_suggested_hours": "{start}–{end} saatlerinin dışında",
    "missing": "{name} verisi eksik",
    "missing_forecast": "tahmin önümüzdeki {hours} saatin tamamını kapsamıyor",
    "name_temperature": "sıcaklık",
    "name_precipitation": "yağış",
    "name_wind": "rüzgâr",
    "name_humidity": "nem",
    "check_condition": "hava türü",
    "check_gusts": "rüzgâr hamlesi",
    "check_dew_point": "çiy noktası",
    "check_solar_radiation": "güneşlenme",
    "check_daylight": "gün ışığı",
    "type_thunderstorm": "gök gürültülü fırtına",
    "type_thunderstorm_hail": "dolu ile gök gürültülü fırtına",
    "type_freezing_rain": "donan yağmur",
    "type_freezing_drizzle": "donan çisenti",
    "type_snow": "kar",
    "type_snow_showers": "kar sağanağı",
    "type_sleet": "karla karışık yağmur",
    "type_tornado": "hortum",
    "type_ash": "volkan külü",
    "type_squall": "kuvvetli fırtına",
    "type_smoke": "duman",
    "type_dust": "toz veya kum",
    "brief": "{reason} · {detail}",
    "brief_dry": "Yağışsız",
    "brief_good": "Hava iyi",
    "brief_hours": "{verdict}, {hours} saat boyunca",
    "brief_unchecked": "{verdict} · {check} denetlenmedi",
    "brief_unchecked_several": "{verdict} · {count} denetim yapılamadı",
    "brief_check_condition": "hava türü",
    "brief_check_gusts": "rüzgâr hamlesi",
    "brief_check_dew_point": "çiy noktası",
    "brief_check_solar_radiation": "güneş",
    "brief_check_daylight": "gün ışığı",
    "brief_no_forecast": "Güncel tahmin yok",
    "brief_missing": "{name} verisi eksik",
    "brief_missing_several": "Tahmin eksik",
    "brief_name_precipitation": "yağmur",
    "brief_thunderstorm": "Gök gürültülü fırtına",
    "brief_rain": "Yağmur",
    "brief_rain_risk": "Yağmur riski",
    "brief_freezing_air": "Don",
    "brief_cold_air": "Serin hava",
    "brief_wind": "Kuvvetli rüzgâr",
    "brief_calm": "Az rüzgâr",
    "brief_gusts": "Kuvvetli rüzgâr hamlesi",
    "brief_too_humid": "Fazla nemli",
    "brief_humidity": "Nemli",
    "brief_near_dew": "Rutubetli hava",
    "brief_low_sun": "Az güneş",
    "brief_dark": "Dışarısı karanlık",
    "brief_dark_later": "Karanlık",
    "brief_too_early": "Çok erken",
    "brief_too_late": "Bugün için çok geç",
    "brief_none": "Tahminde uygun zaman yok",
    "brief_none_uncertain": "Uygun zaman bulunamadı · Tahmin eksik",
    "brief_this_hour": "{reason}, bu saatte",
    "brief_at": "{reason}, saat {time}",
    "brief_start_by": "En geç asma saati: {time}",
    "brief_better_from": "{time} itibarıyla daha iyi",
    "brief_better_at": "Daha iyi: {time}",
    "brief_better_day": "Daha iyi: {day} {time}",
    "brief_good_from": "{time} itibarıyla uygun",
    "brief_good_at": "Uygun: {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "{time} itibarıyla kabul edilebilir",
    "brief_ok_at": "Kabul edilebilir: {time}",
    "brief_ok_day": "Kabul edilebilir: {day} {time}",
    "day_start_between": "{first} ile {last} arasında asın",
    "day_start_by": "En geç asma saati: {last}",
    "day_start_at": "Asma saati: {last}",
    "day_dry": "Yağışsız",
    "day_hardly_wet": "Yağmur riski düşük",
    "day_not_ideal": "İdeal değil: {reasons}",
    "day_unchecked": "{checks} denetlenmedi",
    "day_range": "{start}–{end}",
    "day_until": "{end} saatine kadar",
    "day_two": "{first} ve {second}",
    "day_until_two": "{first}, sonra {second}",
    "air_quality": "hava kalitesi {category} ({scale})",
    "scale_european": "Avrupa indeksi",
    "scale_us": "ABD indeksi",
    "category_poor": "kötü",
    "category_very-poor": "çok kötü",
    "category_extremely-poor": "son derece kötü",
    "category_unhealthy": "sağlıksız",
    "category_very-unhealthy": "çok sağlıksız",
    "category_hazardous": "tehlikeli",
    "check_air_quality": "hava kalitesi",
    "brief_check_air_quality": "hava kalitesi",
    "brief_air_quality": "Hava kalitesi kötü",
}

MOTORCYCLE: Catalogue = {
    "no_forecast": (
        "Kullanılabilir bir hava tahmini yok, bu yüzden motosiklet için hava "
        "değerlendirilemiyor."
    ),
    "start_favourable": (
        "Hava şu an motosiklet sürmek için uygun: önümüzdeki bir saat bütün "
        "denetimlerden geçiyor."
    ),
    "start_favourable_unchecked": (
        "Denetlenebildiği kadarıyla hava şu an motosiklet sürmek için uygun: "
        "önümüzdeki bir saat için yapılan denetimlerin hiçbiri bir engel göstermiyor."
    ),
    "start_less_favourable": (
        "Hava şu an motosiklet sürmek için daha az uygun: {reasons}."
    ),
    "start_unfavourable": "Hava şu an motosiklet sürmek için uygun değil: {reasons}.",
    "start_unknown": (
        "Havanın şu an motosiklet sürmek için uygun olup olmadığını değerlendirmek "
        "için yeterli veri yok: {reasons}."
    ),
    "current_differs": (
        "Yalnızca bu saate bakılırsa koşullar {level}, ancak bir saatlik sürüş sonraki "
        "saate de uzanıyor."
    ),
    "wind_and_gusts": "Beklenen rüzgâr en çok {wind}, hamle en çok {gusts}.",
    "wind_only": "Beklenen rüzgâr en çok {wind}.",
    "gusts_unknown": "Rüzgâr hamlesi bilinmiyor ve daha kuvvetli olabilir.",
    "now_until": "şimdiden {time} saatine kadar (en geç çıkış: {last})",
    "none": (
        "Tahminde {start} ile {end} arasında en az bir saatlik uygun bir zaman yok; "
        "tahmin {day} saat {time} itibarıyla bitiyor."
    ),
    "none_uncertain": (
        "{start} ile {end} arasında en az bir saatlik uygun bir zaman bulunamadı; "
        "ancak {day} saat {time} itibarıyla biten tahminde, böyle bir zamanın "
        "olmadığını söylemeye yetecek veri yok."
    ),
    "latest_start": "Bir saatlik uygun hava için en geç çıkış: {time}.",
    "too_wet": "{detail}",
    "frostbite": "hissedilen {value}, soğuk ısırması riski yüksek",
    "heat": "hissedilen {value}, motosiklet için sıcak",
    "cold_air": "hava {value}, motosiklet için soğuk",
    "near_freezing": "hava sıcaklığı donma noktasına yakın veya altında ({value})",
    "ice_possible": (
        "buzlanma olası (hava {value}; şu an veya önceki üç saat için yağış "
        "öngörülüyor)"
    ),
    "rain_uncertain": "tahmin yağmur gösteriyor, ancak beklenen miktar neredeyse sıfır",
    "wind_gusts_unknown": "rüzgâr {value}, hamle bilinmiyor ve daha kuvvetli olabilir",
    "recent_rain": "önceki saatler için yağış öngörülüyor",
    "visibility": "görüş mesafesi {value}",
    "missing_forecast": "tahmin önümüzdeki bir saatin tamamını kapsamıyor",
    "check_visibility": "görüş mesafesi",
    "check_recent_rain": "önceki saatlerdeki yağış",
    "type_fog": "sis",
    "type_mist": "hafif sis",
    "brief_good": "Yağmur riski düşük",
    "brief_wind": "Kuvvetli rüzgâr",
    "brief_wind_gusts_unknown": "Rüzgâr hamlesi bilinmiyor",
    "brief_wind_up_to": "Rüzgâr {wind}",
    "brief_wind_only": "Rüzgâr {wind}, hamle bilinmiyor",
    "brief_gusts_up_to": "Hamle {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    "day_time": "{day} {time}",
    "brief_start_by": "En geç çıkış: {time}",
    "brief_improves_from": "{time} itibarıyla düzeliyor",
    "brief_improves_at": "Düzelme: {time}",
    "brief_improves_day": "Düzelme: {day} {time}",
    "brief_check_visibility": "görüş mesafesi",
    "brief_check_recent_rain": "önceki saatlerdeki yağmur",
    "brief_frostbite": "Aşırı soğuk",
    "brief_heat": "Sıcak",
    "brief_cold_air": "Soğuk",
    "brief_near_freezing": "Donma noktasına yakın",
    "brief_ice_possible": "Buzlanma olası",
    "brief_rain_uncertain": "Yağmur belirsiz",
    "brief_below_freezing": "Don",
    "brief_recent_rain": "Önceki saatlerde yağmur",
    "brief_visibility": "Görüş kötü",
    "day_gusts": "Rüzgâr hamlesi en çok {gusts}",
    "day_wind_only": "Rüzgâr en çok {wind}, hamle bilinmiyor",
}

VENTILATION: Catalogue = {
    "no_forecast": (
        "Kullanılabilir bir hava tahmini yok, bu yüzden havalandırma için dış ortam "
        "koşulları değerlendirilemiyor."
    ),
    "start_favourable": "Dış ortam koşulları bu saatte havalandırma için uygun.",
    "start_favourable_unchecked": (
        "Denetlenebildiği kadarıyla dış ortam koşulları bu saatte havalandırma için "
        "uygun."
    ),
    "start_less_favourable": (
        "Dış ortam koşulları bu saatte havalandırma için daha az uygun: {reasons}."
    ),
    "start_unfavourable": (
        "Dış ortam koşulları bu saatte havalandırma için uygun değil: {reasons}."
    ),
    "start_unknown": (
        "Bu saatteki dış ortam koşullarını değerlendirmek için yeterli veri yok: "
        "{reasons}."
    ),
    "best": "Tahmindeki en iyi dış ortam koşulları: {window}.",
    "earlier": "Bundan önceki uygun zaman: {window}.",
    "now_until": "şimdiden {time} saatine kadar",
    "none": (
        "Tahminde {start} ile {end} arasında uygun bir zaman yok; tahmin {day} saat "
        "{time} itibarıyla bitiyor."
    ),
    "none_uncertain": (
        "{start} ile {end} arasında uygun bir zaman bulunamadı; ancak {day} saat "
        "{time} itibarıyla biten tahminde, böyle bir zamanın olmadığını söylemeye "
        "yetecek veri yok."
    ),
    "none_later": (
        "Tahminde {start} ile {end} arasında daha sonra uygun bir zaman yok; tahmin "
        "{day} saat {time} itibarıyla bitiyor."
    ),
    "none_later_uncertain": (
        "{start} ile {end} arasında daha sonra uygun bir zaman bulunamadı; ancak {day} "
        "saat {time} itibarıyla biten tahminde, böyle bir zamanın olmadığını söylemeye "
        "yetecek veri yok."
    ),
    "missing_forecast": "tahmin bu saati kapsamıyor",
    "outdoors_only": (
        "Bu değerlendirme yalnızca dış havayla ilgilidir; odalarınızın "
        "havalandırılması gerekip gerekmediğini göstermez."
    ),
    "pm25": "dış ortamda PM2.5 {value}",
    "cold_air": "dışarısı {value}, alt sınırınızın altında ({minimum})",
    "minimum_raised": (
        "{minimum}, geri bildiriminizle {configured} değerinden yükseltildi"
    ),
    "heat": "dışarısı {value}, sıcak",
    "name_pm25": "dış ortam PM2.5",
    "check_precipitation": "yağış",
    "brief_good_air": "Dış hava iyi",
    "brief_good": "Dış hava iyi",
    "brief_dry": "Dış hava iyi",
    "brief_until": "{time} saatine kadar uygun",
    "brief_until_day": "Uygun: {day} {time} saatine kadar",
    "brief_throughout": "Tahmin süresi boyunca",
    "brief_good_day": "Uygun: {day} {time}",
    "brief_pm25": "Dış ortam PM2.5 {value}",
    "brief_cold_air": "{value}, alt sınırın ({minimum}) altında",
    "brief_heat": "Sıcak, {value}",
    "brief_check_precipitation": "yağmur",
    "day_until": "{end} saatine kadar",
    "day_favourable": "Uygun: {times}",
    "day_less_favourable": "Daha az uygun: {times}",
}

CREDITS: Catalogue = {
    "adapted": ", SkyLuma tarafından uyarlandı",
    "open_meteo": "Hava durumu verileri: Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Hava durumu verileri: OpenWeather, SkyLuma aracılığıyla",
    "other": "Hava durumu verileri SkyLuma aracılığıyla sağlanıyor",
    "uv": "UV indeksi: CAMS, Open-Meteo.com aracılığıyla (CC BY 4.0)",
    "air_quality": (
        "Hava kalitesi tahmini: CAMS, Open-Meteo.com aracılığıyla (CC BY 4.0)"
    ),
    "environment": (
        "Hava kalitesi, UV ve polen tahmini: CAMS, Open-Meteo.com aracılığıyla (CC BY "
        "4.0)"
    ),
    "pollen_levels": (
        "Polen düzeylerini SkyLuma, tahminin günlük ortalamasından MeteoSwiss "
        "sınıflarıyla belirler: bunlar bir model hesabıdır, ölçüm veya resmî uyarı "
        "değildir."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Konum",
)

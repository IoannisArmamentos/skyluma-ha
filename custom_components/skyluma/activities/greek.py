"""The Greek words for the activities, by the keys of the English catalogues.

As there, riding and ventilating take over what laundry says the same way.
"""

from collections.abc import Mapping

LAUNDRY: Mapping[str, str] = {
    "decimal_point": ",",
    "no_forecast": (
        "Δεν υπάρχει διαθέσιμη πρόγνωση καιρού, οπότε δεν μπορεί να κριθεί αν "
        "τα ρούχα θα στεγνώσουν έξω."
    ),
    "start_favourable": (
        "Ευνοϊκός καιρός για να απλώσετε τώρα: οι επόμενες {hours} ώρες περνούν "
        "όλους τους ελέγχους."
    ),
    "start_favourable_unchecked": (
        "Ευνοϊκός καιρός για να απλώσετε τώρα, με όσα μπόρεσαν να ελεγχθούν: "
        "κανένας έλεγχος για τις επόμενες {hours} ώρες δεν έδειξε πρόβλημα."
    ),
    "start_less_favourable": (
        "Λιγότερο ευνοϊκός καιρός για να απλώσετε τώρα: {reasons}."
    ),
    "start_unfavourable": "Ακατάλληλος καιρός για να απλώσετε τώρα: {reasons}.",
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να κριθεί αν μπορείτε να απλώσετε τώρα: "
        "{reasons}."
    ),
    "current_differs": (
        "Αυτή η ώρα μόνη της έχει {level}, αλλά τα ρούχα χρειάζονται {hours} "
        "κατάλληλες ώρες στη σειρά."
    ),
    "best": "Η καλύτερη ώρα στην πρόγνωση: {window}, με {level}.",
    "best_because": "Η καλύτερη ώρα στην πρόγνωση: {window}, με {level} ({reasons}).",
    "first_favourable": "Η πρώτη ευνοϊκή ώρα: {window}.",
    "earlier": "Νωρίτερα: {window}, με {level}.",
    "earlier_because": "Νωρίτερα: {window}, με {level} ({reasons}).",
    "none": (
        "Δεν υπάρχει κατάλληλο διάστημα τουλάχιστον {hours} ωρών μεταξύ {start} "
        "και {end} στην πρόγνωση, που φτάνει έως {day} στις {time}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε κατάλληλο διάστημα τουλάχιστον {hours} ωρών μεταξύ {start} "
        "και {end}, αλλά δεν αποκλείεται να υπάρχει: από την πρόγνωση, που φτάνει "
        "έως {day} στις {time}, λείπουν δεδομένα."
    ),
    "limits": "Κυριότερα εμπόδια: {reasons}.",
    "not_checked": "Χωρίς έλεγχο: {checks}.",
    "later": "{reason}, από τις {time}",
    "next_reason": "· ",
    "and": " και ",
    "now_until": "τώρα έως τις {time} (ξεκινήστε έως τις {last})",
    "now_until_day": "τώρα έως {day} στις {time}",
    "range": "{day} {start} έως {end}",
    "today": "σήμερα",
    "tomorrow": "αύριο",
    # With their article, as they stand in every sentence.
    "weekdays": (
        "τη Δευτέρα,την Τρίτη,την Τετάρτη,την Πέμπτη,την Παρασκευή,το Σάββατο,"
        "την Κυριακή"
    ),
    "level_favourable": "ευνοϊκές συνθήκες",
    "level_less_favourable": "λιγότερο ευνοϊκές συνθήκες",
    "level_unfavourable": "ακατάλληλες συνθήκες",
    "level_unknown": "άγνωστες συνθήκες",
    "condition": "προβλέπεται {condition}",
    "freezing_air": "θερμοκρασία {value}, τα ρούχα θα παγώσουν",
    "cold_air": "θερμοκρασία {value}, τα ρούχα στεγνώνουν αργά",
    "too_wet": "τα ρούχα θα βραχούν ({detail})",
    "rain_chance": "πιθανότητα βροχής {chance}%",
    "rain_amount": "έως {amount} την ώρα",
    "less_than": "<{amount}",
    "wind": "άνεμος {value}",
    "calm": "λίγος αέρας ({value})",
    "gusts": "ριπές {value}",
    "humidity": "υγρασία {value}%",
    "near_dew": "ο αέρας απέχει μόλις {value} από το σημείο δρόσου",
    "low_sun": "λίγη ηλιοφάνεια ({value} W/m²)",
    "dark": "σκοτάδι",
    "outside_suggested_hours": "εκτός του διαστήματος {start} έως {end}",
    "missing": "λείπουν δεδομένα ({name})",
    "missing_forecast": "η πρόγνωση δεν καλύπτει όλες τις επόμενες {hours} ώρες",
    "name_temperature": "θερμοκρασία",
    "name_precipitation": "βροχόπτωση",
    "name_wind": "άνεμος",
    "name_humidity": "υγρασία",
    "check_condition": "είδος καιρού",
    "check_gusts": "ριπές ανέμου",
    "check_dew_point": "σημείο δρόσου",
    "check_solar_radiation": "ηλιοφάνεια",
    "check_daylight": "φως ημέρας",
    "type_thunderstorm": "καταιγίδα",
    "type_thunderstorm_hail": "καταιγίδα με χαλάζι",
    "type_freezing_rain": "παγωμένη βροχή",
    "type_freezing_drizzle": "παγωμένο ψιλόβροχο",
    "type_snow": "χιόνι",
    "type_snow_showers": "μπόρα χιονιού",
    "type_sleet": "χιονόνερο",
    "type_tornado": "ανεμοστρόβιλος",
    "type_ash": "ηφαιστειακή τέφρα",
    "type_squall": "μπουρίνι",
    "type_smoke": "καπνός",
    "type_dust": "σκόνη ή άμμος",
    "brief": "{reason} · {detail}",
    "brief_dry": "Χωρίς βροχή",
    "brief_good": "Καλός καιρός",
    "brief_hours": "{verdict} για {hours} ώρες",
    "brief_unchecked": "{verdict}, χωρίς έλεγχο: {check}",
    "brief_unchecked_several": "{verdict}, {count} χωρίς έλεγχο",
    "brief_check_condition": "είδος καιρού",
    "brief_check_gusts": "ριπές",
    "brief_check_dew_point": "σημείο δρόσου",
    "brief_check_solar_radiation": "ήλιος",
    "brief_check_daylight": "φως ημέρας",
    "brief_no_forecast": "Χωρίς τρέχουσα πρόγνωση",
    "brief_missing": "{name}: λείπουν δεδομένα",
    "brief_missing_several": "Ελλιπής πρόγνωση",
    "brief_name_precipitation": "βροχή",
    "brief_thunderstorm": "Καταιγίδα",
    "brief_rain": "Βροχή",
    "brief_rain_risk": "Πιθανή βροχή",
    "brief_freezing_air": "Παγετός",
    "brief_cold_air": "Ψύχρα",
    "brief_wind": "Δυνατός άνεμος",
    "brief_calm": "Λίγος αέρας",
    "brief_gusts": "Δυνατές ριπές",
    "brief_too_humid": "Πολλή υγρασία",
    "brief_humidity": "Υγρασία",
    "brief_near_dew": "Υγρός αέρας",
    "brief_low_sun": "Λίγος ήλιος",
    "brief_dark": "Σκοτάδι έξω",
    "brief_dark_later": "Σκοτάδι",
    "brief_too_early": "Πολύ νωρίς",
    "brief_too_late": "Πολύ αργά για σήμερα",
    "brief_none": "Καμία κατάλληλη ώρα στην πρόγνωση",
    "brief_none_uncertain": "Δεν βρέθηκε ώρα · Ελλιπής πρόγνωση",
    "brief_this_hour": "{reason} αυτή την ώρα",
    "brief_at": "{reason} στις {time}",
    # Without an article, because riding puts a day before the time.
    "brief_start_by": "Ξεκινήστε έως {time}",
    "brief_better_from": "Καλύτερα από τις {time}",
    "brief_better_at": "Καλύτερα στις {time}",
    "brief_better_day": "Καλύτερα {day} στις {time}",
    "brief_good_from": "Ευνοϊκά από τις {time}",
    "brief_good_at": "Ευνοϊκά στις {time}",
    "brief_good_day": "{day} στις {time}",
    "brief_ok_from": "Αποδεκτά από τις {time}",
    "brief_ok_at": "Αποδεκτά στις {time}",
    "brief_ok_day": "Αποδεκτά {day} στις {time}",
    "day_start_between": "Ξεκινήστε από {first} έως {last}",
    "day_start_by": "Ξεκινήστε έως {last}",
    "day_start_at": "Ξεκινήστε στις {last}",
    "day_dry": "Χωρίς βροχή",
    "day_hardly_wet": "Μικρή πιθανότητα βροχής",
    "day_not_ideal": "Όχι ιδανικά: {reasons}",
    "day_unchecked": "{checks}: χωρίς έλεγχο",
    "day_range": "{start}–{end}",
    "day_until": "Έως {end}",
    "day_two": "{first} και {second}",
    "day_until_two": "{first}, μετά {second}",
    "air_quality": "{category} ποιότητα αέρα ({scale})",
    "scale_european": "ευρωπαϊκός δείκτης",
    "scale_us": "δείκτης ΗΠΑ",
    "category_poor": "κακή",
    "category_very-poor": "πολύ κακή",
    "category_extremely-poor": "εξαιρετικά κακή",
    "category_unhealthy": "ανθυγιεινή",
    "category_very-unhealthy": "πολύ ανθυγιεινή",
    "category_hazardous": "επικίνδυνη",
    "check_air_quality": "ποιότητα αέρα",
    "brief_check_air_quality": "ποιότητα αέρα",
    "brief_air_quality": "Κακή ποιότητα αέρα",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Mapping[str, str] = {
    **LAUNDRY,
    "no_forecast": (
        "Δεν υπάρχει διαθέσιμη πρόγνωση, οπότε δεν μπορεί να κριθεί ο καιρός για "
        "μοτοσυκλέτα."
    ),
    "start_favourable": (
        "Ευνοϊκός καιρός για μοτοσυκλέτα τώρα: η επόμενη ώρα περνά όλους τους ελέγχους."
    ),
    "start_favourable_unchecked": (
        "Ευνοϊκός καιρός για μοτοσυκλέτα τώρα, με όσα μπόρεσαν να ελεγχθούν: "
        "κανένας έλεγχος για την επόμενη ώρα δεν έδειξε πρόβλημα."
    ),
    "start_less_favourable": (
        "Λιγότερο ευνοϊκός καιρός για μοτοσυκλέτα τώρα: {reasons}."
    ),
    "start_unfavourable": "Ακατάλληλος καιρός για μοτοσυκλέτα τώρα: {reasons}.",
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να κριθεί ο καιρός για μοτοσυκλέτα "
        "τώρα: {reasons}."
    ),
    "current_differs": (
        "Αυτή η ώρα μόνη της έχει {level}, αλλά μια διαδρομή μίας ώρας φτάνει και "
        "στην επόμενη."
    ),
    "wind_and_gusts": "Πρόγνωση: άνεμος έως {wind}, ριπές έως {gusts}.",
    "wind_only": "Πρόγνωση: άνεμος έως {wind}.",
    "gusts_unknown": "Οι ριπές δεν είναι γνωστές και μπορεί να είναι ισχυρότερες.",
    "none": (
        "Δεν υπάρχει κατάλληλο διάστημα τουλάχιστον μίας ώρας μεταξύ {start} και "
        "{end} στην πρόγνωση, που φτάνει έως {day} στις {time}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε κατάλληλο διάστημα τουλάχιστον μίας ώρας μεταξύ {start} και "
        "{end}, αλλά δεν αποκλείεται να υπάρχει: από την πρόγνωση, που φτάνει έως "
        "{day} στις {time}, λείπουν δεδομένα."
    ),
    "latest_start": "Τελευταία εκκίνηση για μία ώρα με ευνοϊκό καιρό: {time}.",
    "too_wet": "{detail}",
    "frostbite": "αίσθηση {value}, υψηλός κίνδυνος κρυοπαγημάτων",
    "heat": "αίσθηση {value}, ζέστη για μοτοσυκλέτα",
    "cold_air": "θερμοκρασία {value}, κρύο για μοτοσυκλέτα",
    "near_freezing": "θερμοκρασία κοντά στο όριο παγετού ή χαμηλότερη ({value})",
    "ice_possible": (
        "πιθανός πάγος: θερμοκρασία {value} και πρόγνωση βροχής ή χιονιού για "
        "τώρα ή για τις τρεις προηγούμενες ώρες"
    ),
    "rain_uncertain": (
        "το είδος καιρού είναι βροχή, αλλά η ποσότητα στην πρόγνωση είναι ελάχιστη"
    ),
    "wind_gusts_unknown": (
        "άνεμος {value} με άγνωστες ριπές, που μπορεί να είναι ισχυρότερες"
    ),
    "recent_rain": "πρόγνωση βροχής ή χιονιού για τις προηγούμενες ώρες",
    "visibility": "ορατότητα {value}",
    "missing_forecast": "η πρόγνωση δεν καλύπτει όλη την επόμενη ώρα",
    "check_visibility": "ορατότητα",
    "check_recent_rain": "βροχή των προηγούμενων ωρών",
    "type_fog": "ομίχλη",
    "type_mist": "αραιή ομίχλη",
    "brief_good": "Μικρή πιθανότητα βροχής",
    "brief_wind": "Δυνατός άνεμος",
    "brief_wind_gusts_unknown": "Άγνωστες ριπές",
    "brief_wind_up_to": "Άνεμος {wind}",
    "brief_wind_only": "Άνεμος {wind}, άγνωστες ριπές",
    "brief_gusts_up_to": "Ριπές {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_improves_from": "Βελτίωση από τις {time}",
    "brief_improves_at": "Βελτίωση στις {time}",
    "brief_improves_day": "Βελτίωση {day} στις {time}",
    "brief_check_visibility": "ορατότητα",
    "brief_check_recent_rain": "πρόσφατη βροχή",
    "brief_frostbite": "Ακραίο κρύο",
    "brief_heat": "Ζέστη",
    "brief_cold_air": "Κρύο",
    "brief_near_freezing": "Σχεδόν παγετός",
    "brief_ice_possible": "Πιθανός πάγος",
    "brief_rain_uncertain": "Αβέβαιη βροχή",
    "brief_below_freezing": "Παγετός",
    "brief_recent_rain": "Πρόσφατη βροχή",
    "brief_visibility": "Χαμηλή ορατότητα",
    "day_gusts": "Ριπές έως {gusts}",
    "day_wind_only": "Άνεμος έως {wind}, άγνωστες ριπές",
}

# Of the outdoor air only, never that a room should be ventilated.
VENTILATION: Mapping[str, str] = {
    **LAUNDRY,
    "no_forecast": (
        "Δεν υπάρχει διαθέσιμη πρόγνωση καιρού, οπότε δεν μπορούν να κριθούν οι "
        "συνθήκες έξω για αερισμό."
    ),
    "start_favourable": "Οι συνθήκες έξω είναι ευνοϊκές για αερισμό αυτή την ώρα.",
    "start_favourable_unchecked": (
        "Οι συνθήκες έξω είναι ευνοϊκές για αερισμό αυτή την ώρα, με όσα μπόρεσαν "
        "να ελεγχθούν."
    ),
    "start_less_favourable": (
        "Οι συνθήκες έξω είναι λιγότερο ευνοϊκές για αερισμό αυτή την ώρα: {reasons}."
    ),
    "start_unfavourable": (
        "Οι συνθήκες έξω είναι ακατάλληλες για αερισμό αυτή την ώρα: {reasons}."
    ),
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να κριθούν οι συνθήκες έξω αυτή την ώρα: "
        "{reasons}."
    ),
    "best": "Οι καλύτερες συνθήκες έξω στην πρόγνωση: {window}.",
    "earlier": "Ευνοϊκά και πριν από αυτό: {window}.",
    "now_until": "τώρα έως τις {time}",
    "none": (
        "Δεν υπάρχει ευνοϊκή ώρα μεταξύ {start} και {end} στην πρόγνωση, που "
        "φτάνει έως {day} στις {time}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε ευνοϊκή ώρα μεταξύ {start} και {end}, αλλά δεν αποκλείεται να "
        "υπάρχει: από την πρόγνωση, που φτάνει έως {day} στις {time}, λείπουν "
        "δεδομένα."
    ),
    "none_later": (
        "Δεν υπάρχει άλλη ευνοϊκή ώρα αργότερα μεταξύ {start} και {end} στην "
        "πρόγνωση, που φτάνει έως {day} στις {time}."
    ),
    "none_later_uncertain": (
        "Δεν βρέθηκε άλλη ευνοϊκή ώρα αργότερα μεταξύ {start} και {end}, αλλά δεν "
        "αποκλείεται να υπάρχει: από την πρόγνωση, που φτάνει έως {day} στις "
        "{time}, λείπουν δεδομένα."
    ),
    "missing_forecast": "η πρόγνωση δεν την καλύπτει",
    "outdoors_only": (
        "Αυτό αφορά μόνο τον αέρα έξω, όχι το αν χρειάζονται αερισμό τα δωμάτιά σας."
    ),
    "pm25": "PM2.5 έξω {value}",
    "cold_air": "{value} έξω, κάτω από το ελάχιστο των {minimum} που έχετε ορίσει",
    "minimum_raised": "{minimum} (αυξημένο από {configured} με τις αξιολογήσεις σας)",
    "heat": "{value} έξω, ζέστη",
    "name_pm25": "PM2.5 έξω",
    "check_precipitation": "βροχόπτωση",
    "brief_good": "Καλός αέρας έξω",
    "brief_dry": "Καλός αέρας έξω",
    "brief_until": "Έως τις {time}",
    "brief_until_day": "Έως {day} στις {time}",
    "brief_throughout": "Σε όλη την πρόγνωση",
    "brief_good_day": "Ευνοϊκά {day} στις {time}",
    "brief_pm25": "PM2.5 έξω {value}",
    "brief_cold_air": "{value}, κάτω από το ελάχιστο ({minimum})",
    "brief_heat": "Ζέστη, {value}",
    "brief_check_precipitation": "βροχή",
    "day_until": "έως {end}",
    "day_favourable": "Ευνοϊκά {times}",
    "day_less_favourable": "Λιγότερο ευνοϊκά {times}",
}

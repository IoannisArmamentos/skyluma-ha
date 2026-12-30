"""The Greek words for the activities, by the keys of the English catalogues.

As there, riding and ventilating take over what laundry says the same way.
"""

from collections.abc import Mapping

LAUNDRY: Mapping[str, str] = {
    "decimal_point": ",",
    "no_forecast": (
        "Δεν υπάρχει διαθέσιμη πρόγνωση καιρού, οπότε δεν μπορεί να εκτιμηθεί αν "
        "είναι καλή ώρα για άπλωμα."
    ),
    "start_favourable": (
        "Καλή ώρα για άπλωμα: οι συνθήκες είναι ευνοϊκές για τις επόμενες {hours} ώρες."
    ),
    "start_favourable_unchecked": (
        "Καλή ώρα για άπλωμα, με βάση τα διαθέσιμα στοιχεία: δεν προκύπτει εμπόδιο "
        "για τις επόμενες {hours} ώρες."
    ),
    "start_less_favourable": "Λιγότερο ευνοϊκές συνθήκες για άπλωμα τώρα: {reasons}.",
    "start_unfavourable": "Ακατάλληλες συνθήκες για άπλωμα τώρα: {reasons}.",
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να εκτιμηθεί αν είναι καλή ώρα για "
        "άπλωμα: {reasons}."
    ),
    "current_differs": (
        "Για αυτή την ώρα προβλέπονται {level}, αλλά τα ρούχα χρειάζονται {hours} "
        "κατάλληλες ώρες στη σειρά."
    ),
    "best": "Το καλύτερο διάστημα στην πρόγνωση: {window}, με {level}.",
    "best_because": (
        "Το καλύτερο διάστημα στην πρόγνωση: {window}, με {level} ({reasons})."
    ),
    "first_favourable": "Το πρώτο ευνοϊκό διάστημα: {window}.",
    "earlier": "Υπάρχει και νωρίτερα κατάλληλο διάστημα: {window}, με {level}.",
    "earlier_because": (
        "Υπάρχει και νωρίτερα κατάλληλο διάστημα: {window}, με {level} ({reasons})."
    ),
    "none": (
        "Στην πρόγνωση, που φτάνει έως {day} στις {time}, δεν υπάρχει κατάλληλο "
        "διάστημα τουλάχιστον {hours} ωρών μεταξύ {start} και {end}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε κατάλληλο διάστημα τουλάχιστον {hours} ωρών μεταξύ {start} και "
        "{end}. Η πρόγνωση, που φτάνει έως {day} στις {time}, έχει ελλείψεις, οπότε "
        "δεν αποκλείεται να υπάρχει."
    ),
    "limits": "Κύριοι λόγοι: {reasons}.",
    "not_checked": "Δεν υπάρχουν στοιχεία για: {checks}.",
    "later": "{reason}, από τις {time}",
    "next_reason": "· ",
    "and": " και ",
    "now_until": "από τώρα έως τις {time} (απλώστε το αργότερο στις {last})",
    "now_until_day": "από τώρα έως {day} στις {time}",
    "range": "{day} από τις {start} έως τις {end}",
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
    "too_wet": "κίνδυνος να βραχούν τα ρούχα ({detail})",
    "rain_chance": "πιθανότητα βροχής {chance}%",
    "rain_amount": "έως {amount} την ώρα",
    "less_than": "<{amount}",
    "wind": "άνεμος {value}",
    "calm": "λίγος αέρας ({value})",
    "gusts": "ριπές {value}",
    "humidity": "υγρασία {value}%",
    "near_dew": "η θερμοκρασία απέχει μόλις {value} από το σημείο δρόσου",
    "low_sun": "λίγη ηλιοφάνεια ({value} W/m²)",
    "dark": "σκοτάδι",
    "outside_suggested_hours": "εκτός των ωρών {start} έως {end}",
    "missing": "λείπουν δεδομένα ({name})",
    "missing_forecast": "η πρόγνωση δεν καλύπτει όλες τις επόμενες {hours} ώρες",
    "name_temperature": "θερμοκρασία",
    "name_precipitation": "βροχόπτωση",
    "name_wind": "άνεμος",
    "name_humidity": "υγρασία",
    "check_condition": "καιρικά φαινόμενα",
    "check_gusts": "ριπές ανέμου",
    "check_dew_point": "σημείο δρόσου",
    "check_solar_radiation": "ηλιοφάνεια",
    "check_daylight": "φως ημέρας",
    "type_thunderstorm": "καταιγίδα",
    "type_thunderstorm_hail": "καταιγίδα με χαλάζι",
    "type_freezing_rain": "παγωμένη βροχή",
    "type_freezing_drizzle": "παγωμένο ψιλόβροχο",
    "type_snow": "χιόνι",
    "type_snow_showers": "παροδική χιονόπτωση",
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
    "brief_unchecked": "{verdict} · {check}",
    "brief_unchecked_several": "{verdict} · {count} άγνωστα στοιχεία",
    "brief_check_condition": "άγνωστα καιρικά φαινόμενα",
    "brief_check_gusts": "άγνωστες ριπές",
    "brief_check_dew_point": "άγνωστο σημείο δρόσου",
    "brief_check_solar_radiation": "άγνωστη ηλιοφάνεια",
    "brief_check_daylight": "άγνωστο αν θα είναι μέρα",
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
    "brief_near_dew": "Υγρή ατμόσφαιρα",
    "brief_low_sun": "Λίγη ηλιοφάνεια",
    "brief_dark": "Σκοτάδι έξω",
    "brief_dark_later": "Σκοτάδι",
    "brief_too_early": "Πολύ νωρίς",
    "brief_too_late": "Πολύ αργά για σήμερα",
    "brief_none": "Κανένα κατάλληλο διάστημα στην πρόγνωση",
    "brief_none_uncertain": "Δεν βρέθηκε διάστημα · Ελλιπής πρόγνωση",
    "brief_this_hour": "{reason} αυτή την ώρα",
    "brief_at": "{reason} στις {time}",
    "brief_start_by": "Απλώστε έως τις {time}",
    "brief_better_from": "Καλύτερα από τις {time}",
    "brief_better_at": "Καλύτερα στις {time}",
    "brief_better_day": "Καλύτερα {day} στις {time}",
    "brief_good_from": "Ευνοϊκά από τις {time}",
    "brief_good_at": "Ευνοϊκά στις {time}",
    "brief_good_day": "{day} στις {time}",
    "brief_ok_from": "Μέτρια από τις {time}",
    "brief_ok_at": "Μέτρια στις {time}",
    "brief_ok_day": "Μέτρια {day} στις {time}",
    "day_start_between": "Απλώστε από τις {first} έως τις {last}",
    "day_start_by": "Απλώστε έως τις {last}",
    "day_start_at": "Απλώστε στις {last}",
    "day_dry": "Χωρίς βροχή",
    "day_hardly_wet": "Μικρή πιθανότητα βροχής",
    "day_not_ideal": "Όχι ιδανικές συνθήκες: {reasons}",
    "day_unchecked": "{checks}",
    "day_range": "{start}–{end}",
    "day_until": "Έως τις {end}",
    "day_two": "{first} και {second}",
    "day_until_two": "{first} και μετά {second}",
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
    "brief_check_air_quality": "άγνωστη ποιότητα αέρα",
    "brief_air_quality": "Κακή ποιότητα αέρα",
}

# Of the weather only, never that riding is safe or a road is dry.
MOTORCYCLE: Mapping[str, str] = {
    **LAUNDRY,
    "no_forecast": (
        "Δεν υπάρχει διαθέσιμη πρόγνωση, οπότε δεν μπορεί να εκτιμηθεί ο καιρός για "
        "μοτοσυκλέτα."
    ),
    "start_favourable": (
        "Οι καιρικές συνθήκες είναι ευνοϊκές για μοτοσυκλέτα την επόμενη ώρα."
    ),
    "start_favourable_unchecked": (
        "Με βάση τα διαθέσιμα στοιχεία, οι καιρικές συνθήκες είναι ευνοϊκές για "
        "μοτοσυκλέτα την επόμενη ώρα."
    ),
    "start_less_favourable": (
        "Λιγότερο ευνοϊκές καιρικές συνθήκες για μοτοσυκλέτα τώρα: {reasons}."
    ),
    "start_unfavourable": (
        "Ακατάλληλες καιρικές συνθήκες για μοτοσυκλέτα τώρα: {reasons}."
    ),
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να εκτιμηθεί ο καιρός για μοτοσυκλέτα "
        "τώρα: {reasons}."
    ),
    "current_differs": (
        "Για αυτή την ώρα προβλέπονται {level}, αλλά μια διαδρομή μίας ώρας "
        "συνεχίζεται και στην επόμενη."
    ),
    "wind_and_gusts": "Προβλέπεται άνεμος έως {wind}, με ριπές έως {gusts}.",
    "wind_only": "Προβλέπεται άνεμος έως {wind}.",
    "gusts_unknown": "Οι ριπές δεν είναι γνωστές και μπορεί να είναι ισχυρότερες.",
    "now_until": "από τώρα έως τις {time} (ξεκινήστε το αργότερο στις {last})",
    "none": (
        "Στην πρόγνωση, που φτάνει έως {day} στις {time}, δεν υπάρχει κατάλληλο "
        "διάστημα τουλάχιστον μίας ώρας μεταξύ {start} και {end}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε κατάλληλο διάστημα τουλάχιστον μίας ώρας μεταξύ {start} και "
        "{end}. Η πρόγνωση, που φτάνει έως {day} στις {time}, έχει ελλείψεις, οπότε "
        "δεν αποκλείεται να υπάρχει."
    ),
    "latest_start": "Για μία ώρα με ευνοϊκό καιρό, ξεκινήστε έως {time}.",
    "too_wet": "{detail}",
    "frostbite": "αίσθηση {value}, υψηλός κίνδυνος κρυοπαγημάτων",
    "heat": "αίσθηση {value}, ζέστη για μοτοσυκλέτα",
    "cold_air": "θερμοκρασία {value}, κρύο για μοτοσυκλέτα",
    "near_freezing": "θερμοκρασία κοντά στο όριο παγετού ή χαμηλότερη ({value})",
    "ice_possible": (
        "πιθανός πάγος: θερμοκρασία {value}, με βροχή ή χιόνι στην πρόγνωση για "
        "τώρα ή για τις τρεις προηγούμενες ώρες"
    ),
    "rain_uncertain": "η πρόγνωση δείχνει βροχή, αλλά σε ελάχιστη ποσότητα",
    "wind_gusts_unknown": (
        "άνεμος {value} με άγνωστες ριπές, που μπορεί να είναι ισχυρότερες"
    ),
    "recent_rain": "η πρόγνωση έδινε βροχή ή χιόνι για τις προηγούμενες ώρες",
    "visibility": "ορατότητα {value}",
    "missing_forecast": "η πρόγνωση δεν καλύπτει όλη την επόμενη ώρα",
    "check_visibility": "ορατότητα",
    "check_recent_rain": "βροχή τις προηγούμενες ώρες",
    "type_fog": "ομίχλη",
    "type_mist": "αραιή ομίχλη",
    "brief_good": "Μικρή πιθανότητα βροχής",
    "brief_wind": "Δυνατός άνεμος",
    "brief_wind_gusts_unknown": "Άγνωστες ριπές",
    "brief_wind_up_to": "Άνεμος {wind}",
    "brief_wind_only": "Άνεμος {wind}, άγνωστες ριπές",
    "brief_gusts_up_to": "Ριπές {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_valued_long": "{reason} · {detail} · {value}",
    # Without an article, because a day can stand before the time.
    "brief_start_by": "Ξεκινήστε έως {time}",
    "brief_improves_from": "Βελτίωση από τις {time}",
    "brief_improves_at": "Βελτίωση στις {time}",
    "brief_improves_day": "Βελτίωση {day} στις {time}",
    "brief_check_visibility": "άγνωστη ορατότητα",
    "brief_check_recent_rain": "άγνωστο αν έβρεξε πρόσφατα",
    "brief_frostbite": "Ακραίο κρύο",
    "brief_heat": "Ζέστη",
    "brief_cold_air": "Κρύο",
    "brief_near_freezing": "Κοντά στον παγετό",
    "brief_ice_possible": "Πιθανός πάγος",
    "brief_rain_uncertain": "Αβέβαιο αν θα βρέξει",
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
        "Δεν υπάρχει διαθέσιμη πρόγνωση καιρού, οπότε δεν μπορούν να εκτιμηθούν οι "
        "εξωτερικές συνθήκες για αερισμό."
    ),
    "start_favourable": (
        "Οι εξωτερικές συνθήκες είναι ευνοϊκές για αερισμό αυτή την ώρα."
    ),
    "start_favourable_unchecked": (
        "Με βάση τα διαθέσιμα στοιχεία, οι εξωτερικές συνθήκες είναι ευνοϊκές για "
        "αερισμό αυτή την ώρα."
    ),
    "start_less_favourable": (
        "Οι εξωτερικές συνθήκες είναι λιγότερο ευνοϊκές για αερισμό αυτή την ώρα: "
        "{reasons}."
    ),
    "start_unfavourable": (
        "Οι εξωτερικές συνθήκες είναι ακατάλληλες για αερισμό αυτή την ώρα: {reasons}."
    ),
    "start_unknown": (
        "Δεν υπάρχουν αρκετά δεδομένα για να εκτιμηθούν οι εξωτερικές συνθήκες αυτή "
        "την ώρα: {reasons}."
    ),
    "best": "Οι καλύτερες εξωτερικές συνθήκες στην πρόγνωση: {window}.",
    "earlier": "Υπάρχει και νωρίτερα ευνοϊκό διάστημα: {window}.",
    "now_until": "από τώρα έως τις {time}",
    "none": (
        "Στην πρόγνωση, που φτάνει έως {day} στις {time}, δεν υπάρχει ευνοϊκό "
        "διάστημα μεταξύ {start} και {end}."
    ),
    "none_uncertain": (
        "Δεν βρέθηκε ευνοϊκό διάστημα μεταξύ {start} και {end}. Η πρόγνωση, που "
        "φτάνει έως {day} στις {time}, έχει ελλείψεις, οπότε δεν αποκλείεται να "
        "υπάρχει."
    ),
    "none_later": (
        "Στην πρόγνωση, που φτάνει έως {day} στις {time}, δεν υπάρχει άλλο ευνοϊκό "
        "διάστημα αργότερα μεταξύ {start} και {end}."
    ),
    "none_later_uncertain": (
        "Δεν βρέθηκε άλλο ευνοϊκό διάστημα αργότερα μεταξύ {start} και {end}. Η "
        "πρόγνωση, που φτάνει έως {day} στις {time}, έχει ελλείψεις, οπότε δεν "
        "αποκλείεται να υπάρχει."
    ),
    "missing_forecast": "η πρόγνωση δεν την καλύπτει",
    "outdoors_only": (
        "Η εκτίμηση αφορά μόνο τον εξωτερικό αέρα, όχι το αν χρειάζονται αερισμό τα "
        "δωμάτιά σας."
    ),
    "pm25": "εξωτερικά PM2.5 στα {value}",
    "cold_air": "{value} έξω, κάτω από το ελάχιστο που ισχύει για εσάς ({minimum})",
    "minimum_raised": (
        "{minimum}, αυξημένο από {configured} με βάση τις αξιολογήσεις σας"
    ),
    "heat": "ζέστη έξω, {value}",
    "name_pm25": "εξωτερικά PM2.5",
    "check_precipitation": "βροχόπτωση",
    "brief_good_air": "Καλή ποιότητα εξωτερικού αέρα",
    "brief_good": "Ευνοϊκές συνθήκες έξω",
    "brief_dry": "Ευνοϊκές συνθήκες έξω",
    "brief_until": "Έως τις {time}",
    "brief_until_day": "Έως {day} στις {time}",
    "brief_throughout": "Σε όλη την πρόγνωση",
    "brief_good_day": "Ευνοϊκά {day} στις {time}",
    "brief_pm25": "Εξωτερικά PM2.5 στα {value}",
    "brief_cold_air": "{value}, κάτω από το ελάχιστο ({minimum})",
    "brief_heat": "Ζέστη, {value}",
    "brief_check_precipitation": "άγνωστο αν θα βρέξει",
    # The PM2.5 is known, the index of all pollutants is not.
    "brief_check_air_quality": "άγνωστος δείκτης ποιότητας αέρα",
    "day_until": "έως τις {end}",
    "day_favourable": "Ευνοϊκές συνθήκες {times}",
    "day_less_favourable": "Λιγότερο ευνοϊκές συνθήκες {times}",
}

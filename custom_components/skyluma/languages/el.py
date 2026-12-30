"""SkyLuma in Greek."""

from .words import Catalogue, Words

DECISION: Catalogue = {
    "decimal_point": ",",
    "first_letters": "",
    "ventilate": "Αερίστε για λίγο: {indoor}, {outdoor} και {temperature}.",
    "do_not_ventilate": "Αποφύγετε τον αερισμό λόγω {causes}: {facts}.",
    "no_action_needed": "Δεν χρειάζεται αερισμός: {indoor}.",
    "no_recommendation": (
        "Δεν δίνεται σύσταση: {indoor}, αλλά τα εξωτερικά PM2.5 προβλέπονται στα "
        "{value} μg/m³, ανάμεσα στο όριο καθαρού αέρα ({clean}) και στο όριο "
        "ρύπανσης ({polluted})."
    ),
    "ventilate_humidity": (
        "Αερίστε για λίγο: {humidity}, {moisture}, {outdoor} και {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Αποφύγετε τον αερισμό, επειδή ο εξωτερικός αέρας έχει πολλή υγρασία: "
        "{humidity} και {moisture}."
    ),
    "outdoor_air_not_drier": (
        "Δεν δίνεται σύσταση: {humidity}, αλλά ο αερισμός δύσκολα θα τη μείωνε, "
        "επειδή {moisture}."
    ),
    "too_hot_for_pm25": (
        "Δεν δίνεται σύσταση: {indoor}, αλλά με τον αερισμό θα έμπαινε ζέστη στον "
        "χώρο, επειδή {heat}.{moderate} Αν γίνεται, περιορίστε την εσωτερική πηγή και "
        "χρησιμοποιήστε απορροφητήρα ή καθαριστή αέρα, εφόσον έχετε."
    ),
    "too_hot_for_humidity": (
        "Αποφύγετε τον αερισμό λόγω της ζέστης έξω: {heat}. {humidity}."
    ),
    "hotter_than_room": (
        "{outside}, πάνω από τη θερμοκρασία του δωματίου ({room} {unit})"
    ),
    "hotter_than_last": (
        "{outside}, ενώ στην τελευταία μέτρηση το δωμάτιο είχε {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (όριο: τουλάχιστον {limit}) και η τωρινή θερμοκρασία του "
        "δωματίου δεν είναι γνωστή"
    ),
    "outside_estimate": "η εξωτερική θερμοκρασία εκτιμάται στους {value} {unit}",
    "outside_forecast": "η εξωτερική θερμοκρασία προβλέπεται στους {value} {unit}",
    "and_moderate": (
        " Τα εξωτερικά PM2.5 προβλέπονται στα {value} μg/m³, πάνω από το όριο "
        "καθαρού αέρα ({clean})."
    ),
    "insufficient_data": "Δεν υπάρχουν αρκετά δεδομένα για σύσταση: {problems}.",
    "and": " και ",
    "next_problem": "· ",
    "indoor_pm25": "τα εσωτερικά PM2.5 είναι {value} μg/m³ ({comparison} {limit})",
    "outdoor_pm25": (
        "τα εξωτερικά PM2.5 προβλέπονται στα {value} μg/m³ ({comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "η εξωτερική θερμοκρασία εκτιμάται στους {value} {unit} ({comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "η εξωτερική θερμοκρασία προβλέπεται στους {value} {unit} ({comparison} "
        "{limit})"
    ),
    "indoor_humidity": "η εσωτερική υγρασία είναι {value}% ({comparison} {limit})",
    "indoor_humidity_continuing": (
        "η εσωτερική υγρασία είναι {value}% (η σύσταση ξεκίνησε με όριο το {limit} "
        "και λήγει κάτω από το {end})"
    ),
    "drier": (
        "ο εξωτερικός αέρας έχει {value} g/m³ λιγότερη υγρασία ({comparison} {limit})"
    ),
    "more_humid": (
        "ο εξωτερικός αέρας έχει {value} g/m³ περισσότερη υγρασία ({comparison} "
        "{limit})"
    ),
    "hardly_drier": (
        "ο εξωτερικός αέρας έχει μόνο {value} g/m³ λιγότερη υγρασία ({comparison} "
        "{limit})"
    ),
    "similar_moisture": "ο εξωτερικός αέρας έχει περίπου την ίδια υγρασία",
    "not_drier": "ο εξωτερικός αέρας δεν έχει λιγότερη υγρασία",
    "limit_raised": "{limit}, αυξημένο από {configured} με βάση τις αξιολογήσεις σας",
    "at_or_above": "όριο: τουλάχιστον",
    "at_or_below": "όριο: έως",
    "below": "κάτω από το όριο:",
    "at_least": "όριο: τουλάχιστον",
    "cause_outdoor_pm25_high": "της ατμοσφαιρικής ρύπανσης",
    "cause_outdoor_temperature_too_low": "της χαμηλής εξωτερικής θερμοκρασίας",
    # Always after the Greek word for "for", so in the accusative.
    "name_indoor_pm25": "τα εσωτερικά PM2.5",
    "name_indoor_temperature": "την εσωτερική θερμοκρασία",
    "name_indoor_humidity": "την εσωτερική υγρασία",
    "name_outdoor_humidity": "την εξωτερική υγρασία",
    "name_outdoor_pm25": "τα εξωτερικά PM2.5",
    "name_outdoor_temperature": "την εξωτερική θερμοκρασία",
    "unusable": "{status} για {name}",
    "unusable_because": "{status} για {name} ({why})",
    "status_missing": "λείπουν δεδομένα",
    "status_stale": "δεν υπάρχουν πρόσφατα δεδομένα",
    "status_invalid": "μη έγκυρα δεδομένα",
    "why_not_configured": (
        "δεν έχει επιλεγεί αισθητήρας· μπορείτε να επιλέξετε έναν από τη "
        "«Διαμόρφωση» στη σελίδα της ενσωμάτωσης"
    ),
    "why_entity_not_found": "ο επιλεγμένος αισθητήρας δεν υπάρχει",
    "why_entity_removed": (
        "ο επιλεγμένος αισθητήρας αφαιρέθηκε· επιλέξτε άλλον από τη «Διαμόρφωση»"
    ),
    "why_entity_disabled": (
        "ο επιλεγμένος αισθητήρας είναι απενεργοποιημένος· ενεργοποιήστε τον ή "
        "επιλέξτε άλλον από τη «Διαμόρφωση»"
    ),
    "why_entity_replaced": (
        "τη θέση του επιλεγμένου αισθητήρα έχει πάρει άλλη οντότητα· επιβεβαιώστε "
        "την ή αλλάξτε την από τη «Διαμόρφωση»"
    ),
    "why_unavailable": "ο αισθητήρας δεν είναι διαθέσιμος",
    "why_unknown": "ο αισθητήρας δεν έχει ακόμη τιμή",
    "why_no_data": "δεν έχουν ληφθεί από το SkyLuma",
    "why_value_not_reported": "το SkyLuma δεν δίνει τιμή",
    "why_period_not_covered": "η πρόγνωση δεν καλύπτει την τρέχουσα ώρα",
    "why_not_numeric": "η τιμή δεν είναι αριθμός",
    "why_unsupported_unit": "η μονάδα μέτρησης δεν υποστηρίζεται",
    "why_out_of_range": "η τιμή είναι εκτός λογικών ορίων",
    "why_future_timestamp": "η τιμή έχει μελλοντική ώρα",
    "why_too_old": "η τελευταία τιμή είναι πολύ παλιά",
    "moisture_less": (
        " Ο εξωτερικός αέρας έχει λιγότερη υγρασία από τον εσωτερικό ({outdoor} "
        "έναντι {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Ο εξωτερικός αέρας δεν έχει λιγότερη υγρασία από τον εσωτερικό ({outdoor} "
        "έναντι {indoor} g/m³)."
    ),
    "pm25_not_measured": " Τα εσωτερικά PM2.5 δεν μετρώνται.",
    "humidity_not_checked": " Η εσωτερική υγρασία δεν λήφθηκε υπόψη: {problems}.",
    "room_not_checked": (
        " Δεν είναι γνωστό αν το δωμάτιο είναι πολύ πιο δροσερό από έξω: {problem}."
    ),
    "drier_but_cold": (
        " Η εσωτερική υγρασία είναι υψηλή και ο εξωτερικός αέρας έχει λιγότερη, αλλά "
        "η εξωτερική θερμοκρασία είναι κάτω από το ελάχιστο που ισχύει για εσάς."
    ),
    "brief_ventilate": "Υψηλά εσωτερικά PM2.5 · {indoor} μg/m³",
    "brief_no_action_needed": "Χαμηλά εσωτερικά PM2.5 · {indoor} μg/m³",
    "brief_no_recommendation": "Εξωτερικά PM2.5 · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Υψηλά εξωτερικά PM2.5 · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Πολύ κρύο έξω · {temperature}",
    "brief_room_unchecked": "Μέσα: PM2.5 {indoor} μg/m³, άγνωστη θερμοκρασία",
    "brief_too_hot_for_pm25": "Εσωτερικά PM2.5 {indoor} μg/m³ · Ζέστη έξω",
    "brief_outdoor_temperature_too_high": "Πολλή ζέστη έξω · {temperature}",
    "brief_ventilate_humidity": "Υψηλή εσωτερική υγρασία · {humidity}%",
    "brief_continuing": "Ακόμη αυξημένη εσωτερική υγρασία · {humidity}%",
    "brief_outdoor_air_more_humid": "Περισσότερη υγρασία έξω από ό,τι μέσα",
    "brief_outdoor_air_not_drier": "Υψηλή υγρασία · Έξω όχι αισθητά λιγότερη",
    "brief_humidity_acceptable": "Η εσωτερική υγρασία δεν είναι υψηλή · {humidity}%",
    "brief_humidity_not_checked": "Χαμηλά εσωτερικά PM2.5 · Άγνωστη υγρασία",
    "brief_both": "Υψηλά εξωτερικά PM2.5 · Πολύ κρύο",
    "brief_more": "{problem} · {count} ακόμη",
    "brief_missing": "Λείπουν δεδομένα για {name}",
    "brief_stale": "Παλιά δεδομένα για {name}",
    "brief_invalid": "Μη έγκυρα δεδομένα για {name}",
    "brief_not_configured": "Χωρίς αισθητήρα για {name}",
    "brief_entity_not_found": "Δεν βρέθηκε αισθητήρας για {name}",
    "brief_entity_removed": "Αφαιρέθηκε ο αισθητήρας για {name}",
    "brief_entity_disabled": "Ανενεργός αισθητήρας για {name}",
    "brief_entity_replaced": "Άλλαξε ο αισθητήρας για {name}",
    "brief_name_outdoor_temperature": "την εξωτερική θερμοκρασία",
    "brief_name_indoor_temperature": "την εσωτερική θερμοκρασία",
}

DIRECT: Catalogue = {
    "why_no_data": "δεν έχουν ληφθεί από το Open-Meteo",
    "why_value_not_reported": "το Open-Meteo δεν δίνει τιμή",
}

LAUNDRY: Catalogue = {
    "decimal_point": ",",
    "percent": "{value}%",
    "first_letters": "",
    "capital_inside": "",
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
    "rain_trace": "κάτω από {amount} την ώρα",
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
MOTORCYCLE: Catalogue = {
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
    "latest_start": "Για μία ώρα με ευνοϊκό καιρό, ξεκινήστε το αργότερο: {time}.",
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
    "day_time": "{day} στις {time}",
    "brief_start_by": "Εκκίνηση το αργότερο: {time}",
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
VENTILATION: Catalogue = {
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

CREDITS: Catalogue = {
    "adapted": ", με επεξεργασία από το SkyLuma",
    "open_meteo": "Δεδομένα καιρού από το Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Δεδομένα καιρού από το OpenWeather, μέσω του SkyLuma",
    "other": "Δεδομένα καιρού μέσω του SkyLuma",
    "uv": "Δείκτης UV από το CAMS μέσω του Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Πρόγνωση ποιότητας αέρα από το CAMS μέσω του Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Πρόγνωση ποιότητας αέρα, UV και γύρης από το CAMS μέσω του "
        "Open-Meteo.com (CC BY 4.0)"
    ),
    "pollen_levels": (
        "Τα επίπεδα γύρης υπολογίζονται από το SkyLuma με βάση τη μέση ημερήσια "
        "τιμή της πρόγνωσης και τις κλίμακες της MeteoSwiss: είναι εκτίμηση "
        "μοντέλου, όχι μέτρηση ούτε επίσημη προειδοποίηση."
    ),
}

WORDS = Words(
    decision=DECISION,
    direct=DIRECT,
    laundry=LAUNDRY,
    motorcycle=MOTORCYCLE,
    ventilation=VENTILATION,
    credits=CREDITS,
    place="Τοποθεσία",
)

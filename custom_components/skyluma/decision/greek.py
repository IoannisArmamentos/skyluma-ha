"""The Greek words for a decision, by the keys of the English catalogue."""

from collections.abc import Mapping

GREEK: Mapping[str, str] = {
    "decimal_point": ",",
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
        "χώρο, επειδή {heat}.{moderate} Αν γίνεται, περιορίστε την πηγή τους και "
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

# What differs for a location that asks Open-Meteo itself.
GREEK_DIRECT: Mapping[str, str] = {
    "why_no_data": "δεν έχουν ληφθεί από το Open-Meteo",
    "why_value_not_reported": "το Open-Meteo δεν δίνει τιμή",
}

"""The Greek words for a decision, by the keys of the English catalogue."""

from collections.abc import Mapping

GREEK: Mapping[str, str] = {
    "decimal_point": ",",
    "ventilate": "Αερίστε για λίγο: {indoor}, {outdoor} και {temperature}.",
    "do_not_ventilate": "Αποφύγετε τον αερισμό λόγω {causes}: {facts}.",
    "no_action_needed": "Δεν χρειάζεται αερισμός: {indoor}.",
    "no_recommendation": (
        "Καμία σύσταση: {indoor}, αλλά τα PM2.5 έξω προβλέπονται στα "
        "{value} μg/m³, ανάμεσα στο όριο για καθαρό αέρα ({clean}) και στο "
        "όριο για ρυπασμένο αέρα ({polluted})."
    ),
    "ventilate_humidity": (
        "Αερίστε για λίγο: {humidity}, {moisture}, {outdoor} και {temperature}."
    ),
    "outdoor_air_more_humid": (
        "Αποφύγετε τον αερισμό, γιατί ο αέρας έξω είναι υγρός: {humidity} και "
        "{moisture}."
    ),
    "outdoor_air_not_drier": (
        "Καμία σύσταση: {humidity}, αλλά ο αερισμός δύσκολα θα τη μείωνε, "
        "επειδή {moisture}."
    ),
    "too_hot_for_pm25": (
        "Καμία σύσταση: {indoor}, αλλά με τον αερισμό θα έμπαινε ζέστη, επειδή "
        "{heat}.{moderate} Περιορίστε την πηγή αν μπορείτε και χρησιμοποιήστε "
        "απορροφητήρα ή καθαριστή αέρα, αν έχετε."
    ),
    "too_hot_for_humidity": (
        "Αποφύγετε τον αερισμό λόγω της ζέστης έξω: {heat}. {humidity}."
    ),
    "hotter_than_room": (
        "{outside}, υψηλότερη από του δωματίου, που είναι {room} {unit}"
    ),
    "hotter_than_last": (
        "{outside}, ενώ στην τελευταία μέτρηση το δωμάτιο είχε {room} {unit}"
    ),
    "hot_room_unknown": (
        "{outside} (όριο: τουλάχιστον {limit}) και δεν είναι γνωστή η τωρινή "
        "θερμοκρασία του δωματίου"
    ),
    "outside_estimate": "η θερμοκρασία έξω εκτιμάται στους {value} {unit}",
    "outside_forecast": "η θερμοκρασία έξω προβλέπεται στους {value} {unit}",
    "and_moderate": (
        " Τα PM2.5 έξω προβλέπονται στα {value} μg/m³, πάνω από το όριο για "
        "καθαρό αέρα ({clean})."
    ),
    "insufficient_data": "Δεν υπάρχουν αρκετά δεδομένα για σύσταση: {problems}.",
    "and": " και ",
    "next_problem": "· ",
    "indoor_pm25": "τα PM2.5 μέσα είναι {value} μg/m³ (όριο: {comparison} {limit})",
    "outdoor_pm25": (
        "τα PM2.5 έξω προβλέπονται στα {value} μg/m³ (όριο: {comparison} {limit})"
    ),
    "outdoor_temperature_estimate": (
        "η θερμοκρασία έξω εκτιμάται στους {value} {unit} (όριο: {comparison} {limit})"
    ),
    "outdoor_temperature_forecast": (
        "η θερμοκρασία έξω προβλέπεται στους {value} {unit} "
        "(όριο: {comparison} {limit})"
    ),
    "indoor_humidity": "η υγρασία μέσα είναι {value}% (όριο: {comparison} {limit})",
    "indoor_humidity_continuing": (
        "η υγρασία μέσα είναι {value}% (η σύσταση ξεκίνησε στο {limit} και "
        "σταματά κάτω από {end})"
    ),
    "drier": (
        "ο αέρας έξω έχει {value} g/m³ λιγότερη υγρασία (όριο: {comparison} {limit})"
    ),
    "more_humid": (
        "ο αέρας έξω έχει {value} g/m³ περισσότερη υγρασία (όριο: {comparison} {limit})"
    ),
    "hardly_drier": (
        "ο αέρας έξω έχει μόνο {value} g/m³ λιγότερη υγρασία "
        "(όριο: {comparison} {limit})"
    ),
    "similar_moisture": "ο αέρας έξω έχει περίπου την ίδια υγρασία",
    "not_drier": "ο αέρας έξω δεν έχει λιγότερη υγρασία",
    "limit_raised": "{limit}, αυξημένο από {configured} με βάση τις αξιολογήσεις σας",
    "at_or_above": "τουλάχιστον",
    "at_or_below": "έως",
    "below": "κάτω από",
    "at_least": "τουλάχιστον",
    "cause_outdoor_pm25_high": "της ατμοσφαιρικής ρύπανσης",
    "cause_outdoor_temperature_too_low": "της χαμηλής θερμοκρασίας έξω",
    # Always after the Greek word for "for", so in the accusative.
    "name_indoor_pm25": "τα PM2.5 μέσα",
    "name_indoor_temperature": "τη θερμοκρασία μέσα",
    "name_indoor_humidity": "την υγρασία μέσα",
    "name_outdoor_humidity": "την υγρασία έξω",
    "name_outdoor_pm25": "τα PM2.5 έξω",
    "name_outdoor_temperature": "τη θερμοκρασία έξω",
    "unusable": "{status} για {name}",
    "unusable_because": "{status} για {name} ({why})",
    "status_missing": "λείπουν δεδομένα",
    "status_stale": "παλιά δεδομένα",
    "status_invalid": "μη έγκυρα δεδομένα",
    "why_not_configured": (
        "δεν έχει επιλεγεί αισθητήρας· επιλέξτε έναν από τη «Διαμόρφωση» στη "
        "σελίδα της ενσωμάτωσης"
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
        "στη θέση του επιλεγμένου αισθητήρα υπάρχει άλλη οντότητα· "
        "επιβεβαιώστε την ή αλλάξτε την από τη «Διαμόρφωση»"
    ),
    "why_unavailable": "ο αισθητήρας δεν είναι διαθέσιμος",
    "why_unknown": "ο αισθητήρας δεν έχει ακόμη τιμή",
    "why_no_data": "το SkyLuma δεν τα έχει στείλει",
    "why_value_not_reported": "το SkyLuma δεν δίνει τιμή",
    "why_period_not_covered": "η πρόγνωση δεν καλύπτει την τωρινή ώρα",
    "why_not_numeric": "η τιμή δεν είναι αριθμός",
    "why_unsupported_unit": "η μονάδα μέτρησης δεν υποστηρίζεται",
    "why_out_of_range": "η τιμή δεν είναι λογική",
    "why_future_timestamp": "η ώρα τους είναι στο μέλλον",
    "why_too_old": "η τελευταία τιμή είναι πολύ παλιά",
    "moisture_less": (
        " Ο αέρας έξω έχει λιγότερη υγρασία από τον αέρα μέσα "
        "({outdoor} έναντι {indoor} g/m³)."
    ),
    "moisture_no_less": (
        " Ο αέρας έξω δεν έχει λιγότερη υγρασία από τον αέρα μέσα "
        "({outdoor} έναντι {indoor} g/m³)."
    ),
    "pm25_not_measured": " Τα PM2.5 μέσα δεν μετριούνται.",
    "humidity_not_checked": " Η υγρασία μέσα δεν ελέγχθηκε: {problems}.",
    "room_not_checked": (
        " Δεν ήταν δυνατό να ελεγχθεί αν το δωμάτιο είναι πολύ πιο δροσερό από "
        "έξω: {problem}."
    ),
    "drier_but_cold": (
        " Η υγρασία μέσα είναι υψηλή και ο αέρας έξω έχει λιγότερη, αλλά η "
        "θερμοκρασία έξω είναι κάτω από το ελάχιστο που έχετε ορίσει."
    ),
    "brief_ventilate": "Υψηλά PM2.5 μέσα · {indoor} μg/m³",
    "brief_no_action_needed": "Χαμηλά PM2.5 μέσα · {indoor} μg/m³",
    "brief_no_recommendation": "PM2.5 έξω · {outdoor} μg/m³",
    "brief_outdoor_pm25_high": "Υψηλά PM2.5 έξω · {outdoor} μg/m³",
    "brief_outdoor_temperature_too_low": "Πολύ κρύο έξω · {temperature}",
    "brief_room_unchecked": "Μέσα: PM2.5 {indoor} μg/m³ · Άγνωστη θερμ.",
    "brief_too_hot_for_pm25": "PM2.5 μέσα {indoor} μg/m³ · Ζέστη έξω",
    "brief_outdoor_temperature_too_high": "Πολλή ζέστη έξω · {temperature}",
    "brief_ventilate_humidity": "Υψηλή υγρασία μέσα · {humidity}%",
    "brief_continuing": "Ακόμη αυξημένη υγρασία μέσα · {humidity}%",
    "brief_outdoor_air_more_humid": "Περισσότερη υγρασία έξω παρά μέσα",
    "brief_outdoor_air_not_drier": "Υψηλή υγρασία μέσα · Έξω όχι πιο ξηρά",
    "brief_humidity_acceptable": "Όχι υψηλή υγρασία μέσα · {humidity}%",
    "brief_humidity_not_checked": "Χαμηλά PM2.5 μέσα · Άγνωστη υγρασία",
    "brief_both": "Υψηλά PM2.5 έξω · Πολύ κρύο",
    "brief_more": "{problem} · {count} ακόμη",
    "brief_missing": "Λείπουν δεδομένα για {name}",
    "brief_stale": "Παλιά δεδομένα για {name}",
    "brief_invalid": "Μη έγκυρα δεδομένα για {name}",
    "brief_not_configured": "Χωρίς αισθητήρα για {name}",
    "brief_entity_not_found": "Δεν βρέθηκε αισθητήρας για {name}",
    "brief_entity_removed": "Αφαιρέθηκε ο αισθητήρας για {name}",
    "brief_entity_disabled": "Ανενεργός αισθητήρας για {name}",
    "brief_entity_replaced": "Άλλαξε ο αισθητήρας για {name}",
    "brief_name_outdoor_temperature": "τη θερμοκρασία έξω",
    "brief_name_indoor_temperature": "τη θερμοκρασία μέσα",
}

# What differs for a location that asks Open-Meteo itself.
GREEK_DIRECT: Mapping[str, str] = {
    "why_no_data": "το Open-Meteo δεν τα έχει στείλει",
    "why_value_not_reported": "το Open-Meteo δεν δίνει τιμή",
}

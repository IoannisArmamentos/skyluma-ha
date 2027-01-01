/*
 * The SkyLuma dashboard card and the ready-made dashboard around it, loaded by
 * the integration itself (card.py).
 *
 * The card shows what the integration decided and decides nothing: no value is
 * compared with a limit, no age is worked out and no sentence is read to find
 * out what to do. What both rely on is described in docs/architecture.md,
 * "Dashboard card" and "Ready-made dashboard".
 *
 * One file without a build step or a library. Of Home Assistant's own elements
 * only ha-card is used. The icons are from Material Design Icons
 * (https://pictogrammers.com, Apache License 2.0).
 */

const ICONS = {
  windowOpen: "M21 20V2H3V20H1V23H23V20M19 4V11H17V4M5 4H7V11H5M5 20V13H7V20M9 20V4H15V20M17 20V13H19V20Z",
  windowClosed: "M21 20V2H3V20H1V23H23V20M19 4V11H13V4M5 4H11V11H5M5 20V13H11V20M13 20V13H19V20Z",
  windy: "M4,10A1,1 0 0,1 3,9A1,1 0 0,1 4,8H12A2,2 0 0,0 14,6A2,2 0 0,0 12,4C11.45,4 10.95,4.22 10.59,4.59C10.2,5 9.56,5 9.17,4.59C8.78,4.2 8.78,3.56 9.17,3.17C9.9,2.45 10.9,2 12,2A4,4 0 0,1 16,6A4,4 0 0,1 12,10H4M19,12A1,1 0 0,0 20,11A1,1 0 0,0 19,10C18.72,10 18.47,10.11 18.29,10.29C17.9,10.68 17.27,10.68 16.88,10.29C16.5,9.9 16.5,9.27 16.88,8.88C17.42,8.34 18.17,8 19,8A3,3 0 0,1 22,11A3,3 0 0,1 19,14H5A1,1 0 0,1 4,13A1,1 0 0,1 5,12H19M18,18H4A1,1 0 0,1 3,17A1,1 0 0,1 4,16H18A3,3 0 0,1 21,19A3,3 0 0,1 18,22C17.17,22 16.42,21.66 15.88,21.12C15.5,20.73 15.5,20.1 15.88,19.71C16.27,19.32 16.9,19.32 17.29,19.71C17.47,19.89 17.72,20 18,20A1,1 0 0,0 19,19A1,1 0 0,0 18,18Z",
  checkCircle: "M12 2C6.5 2 2 6.5 2 12S6.5 22 12 22 22 17.5 22 12 17.5 2 12 2M12 20C7.59 20 4 16.41 4 12S7.59 4 12 4 20 7.59 20 12 16.41 20 12 20M16.59 7.58L10 14.17L7.41 11.59L6 13L10 17L18 9L16.59 7.58Z",
  alert: "M13 14H11V9H13M13 18H11V16H13M1 21H23L12 2L1 21Z",
  help: "M11,18H13V16H11V18M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2M12,20C7.59,20 4,16.41 4,12C4,7.59 7.59,4 12,4C16.41,4 20,7.59 20,12C20,16.41 16.41,20 12,20M12,6A4,4 0 0,0 8,10H10A2,2 0 0,1 12,8A2,2 0 0,1 14,10C14,12 11,11.75 11,15H13C13,12.75 16,12.5 16,10A4,4 0 0,0 12,6Z",
  shirt: "M16,21H8A1,1 0 0,1 7,20V12.07L5.7,13.07C5.31,13.46 4.68,13.46 4.29,13.07L1.46,10.29C1.07,9.9 1.07,9.27 1.46,8.88L7.34,3H9C9,4.1 10.34,5 12,5C13.66,5 15,4.1 15,3H16.66L22.54,8.88C22.93,9.27 22.93,9.9 22.54,10.29L19.71,13.12C19.32,13.5 18.69,13.5 18.3,13.12L17,12.12V20A1,1 0 0,1 16,21",
  shirtOutline: "M16,21H8A1,1 0 0,1 7,20V12.07L5.7,13.12C5.31,13.5 4.68,13.5 4.29,13.12L1.46,10.29C1.07,9.9 1.07,9.27 1.46,8.88L7.34,3H9C9,4.1 10.34,5 12,5C13.66,5 15,4.1 15,3H16.66L22.54,8.88C22.93,9.27 22.93,9.9 22.54,10.29L19.71,13.12C19.32,13.5 18.69,13.5 18.3,13.12L17,12.07V20A1,1 0 0,1 16,21M20.42,9.58L16.11,5.28C15.8,5.63 15.43,5.94 15,6.2C14.16,6.7 13.13,7 12,7C10.3,7 8.79,6.32 7.89,5.28L3.58,9.58L5,11L8,9H9V19H15V9H16L19,11L20.42,9.58Z",
  hanger: "M12 4A3.5 3.5 0 0 0 8.5 7.5H10.5A1.5 1.5 0 0 1 12 6A1.5 1.5 0 0 1 13.5 7.5A1.5 1.5 0 0 1 12 9C11.45 9 11 9.45 11 10V11.75L2.4 18.2A1 1 0 0 0 3 20H21A1 1 0 0 0 21.6 18.2L13 11.75V10.85A3.5 3.5 0 0 0 15.5 7.5A3.5 3.5 0 0 0 12 4M12 13.5L18 18H6Z",
  motorbike: "M17.42,10L13.41,6H9V8H12.59L14.59,10H6.5C4,10 2,12 2,14.5C2,17 4,19 6.5,19C8.72,19 10.56,17.38 10.92,15.27L13.04,14C13,14.17 13,14.33 13,14.5C13,17 15,19 17.5,19C20,19 22,17 22,14.5C22,12 20,10 17.5,10M8.84,15.26C8.5,16.27 7.58,17 6.47,17C5.09,17 3.97,15.88 3.97,14.5C3.97,13.12 5.09,12 6.47,12C7.59,12 8.5,12.74 8.84,13.75H6V15.25L8.84,15.26M17.47,17C16.09,17 14.97,15.88 14.97,14.5C14.97,13.12 16.09,12 17.47,12A2.5,2.5 0 0,1 19.97,14.5A2.5,2.5 0 0,1 17.47,17Z",
  motorbikeOff: "M22.1 21.5L2.4 1.7L1.1 3L8.1 10H6.5C4 10 2 12 2 14.5S4 19 6.5 19C8.7 19 10.6 17.4 10.9 15.3L12.4 14.4L13 15C13.2 17.1 14.9 18.8 17 19L20.8 22.8L22.1 21.5M8.8 15.3C8.5 16.3 7.5 17 6.4 17C5.1 17 4 15.9 4 14.5S5.1 12 6.5 12C7.6 12 8.5 12.7 8.9 13.8H6V15.3H8.8M11.2 8L9.2 6H13.4L17.4 10H17.5C20 10 22 12 22 14.5C22 15.7 21.5 16.8 20.8 17.6L19.4 16.2C19.8 15.8 20 15.2 20 14.6C20 13.2 18.9 12.1 17.5 12.1C16.9 12.1 16.3 12.3 15.9 12.7L13.2 10H14.6L12.6 8H11.2Z",
  snowflake: "M16.46,9.41L13,7.38V5.12L14.71,3.41L13.29,2L12,3.29L10.71,2L9.29,3.41L11,5.12V7.38L8.5,8.82L6.5,7.69L5.92,5.36L4,5.88L4.47,7.65L2.7,8.12L3.22,10.05L5.55,9.43L7.55,10.56V13.45L5.55,14.58L3.22,13.96L2.7,15.89L4.47,16.36L4,18.12L5.93,18.64L6.55,16.31L8.55,15.18L11,16.62V18.88L9.29,20.59L10.71,22L12,20.71L13.29,22L14.7,20.59L13,18.88V16.62L16.46,14.61M9.5,10.56L12,9.11L14.5,10.56V13.44L12,14.89L9.5,13.44M19,13V7H21V13H19M19,17V15H21V17H19Z",
  chevron: "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
  check: "M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z",
  cog: "M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10M10,22C9.75,22 9.54,21.82 9.5,21.58L9.13,18.93C8.5,18.68 7.96,18.34 7.44,17.94L4.95,18.95C4.73,19.03 4.46,18.95 4.34,18.73L2.34,15.27C2.21,15.05 2.27,14.78 2.46,14.63L4.57,12.97L4.5,12L4.57,11L2.46,9.37C2.27,9.22 2.21,8.95 2.34,8.73L4.34,5.27C4.46,5.05 4.73,4.96 4.95,5.05L7.44,6.05C7.96,5.66 8.5,5.32 9.13,5.07L9.5,2.42C9.54,2.18 9.75,2 10,2H14C14.25,2 14.46,2.18 14.5,2.42L14.87,5.07C15.5,5.32 16.04,5.66 16.56,6.05L19.05,5.05C19.27,4.96 19.54,5.05 19.66,5.27L21.66,8.73C21.79,8.95 21.73,9.22 21.54,9.37L19.43,11L19.5,12L19.43,13L21.54,14.63C21.73,14.78 21.79,15.05 21.66,15.27L19.66,18.73C19.54,18.95 19.27,19.04 19.05,18.95L16.56,17.95C16.04,18.34 15.5,18.68 14.87,18.93L14.5,21.58C14.46,21.82 14.25,22 14,22H10M11.25,4L10.88,6.61C9.68,6.86 8.62,7.5 7.85,8.39L5.44,7.35L4.69,8.65L6.8,10.2C6.4,11.37 6.4,12.64 6.8,13.8L4.68,15.36L5.43,16.66L7.86,15.62C8.63,16.5 9.68,17.14 10.87,17.38L11.24,20H12.76L13.13,17.39C14.32,17.14 15.37,16.5 16.14,15.62L18.57,16.66L19.32,15.36L17.2,13.81C17.6,12.64 17.6,11.37 17.2,10.2L19.31,8.65L18.56,7.35L16.15,8.39C15.38,7.5 14.32,6.86 13.12,6.62L12.75,4H11.25Z",
  cloudOff: "M19.8 22.6L17.15 20H6.5Q4.2 20 2.6 18.4T1 14.5Q1 12.58 2.19 11.08 3.38 9.57 5.25 9.15 5.33 8.95 5.4 8.76 5.5 8.57 5.55 8.35L1.4 4.2L2.8 2.8L21.2 21.2M6.5 18H15.15L7.1 9.95Q7.05 10.23 7.03 10.5 7 10.73 7 11H6.5Q5.05 11 4.03 12.03 3 13.05 3 14.5 3 15.95 4.03 17 5.05 18 6.5 18M11.13 14M21.6 18.75L20.15 17.35Q20.58 17 20.79 16.54 21 16.08 21 15.5 21 14.45 20.27 13.73 19.55 13 18.5 13H17V11Q17 8.93 15.54 7.46 14.08 6 12 6 11.33 6 10.7 6.16 10.07 6.33 9.5 6.68L8.05 5.23Q8.93 4.63 9.91 4.31 10.9 4 12 4 14.93 4 16.96 6.04 19 8.07 19 11 20.73 11.2 21.86 12.5 23 13.78 23 15.5 23 16.5 22.63 17.31 22.25 18.15 21.6 18.75M14.83 12.03Z",
};

// Words that no entity of the integration has, by language. What a language
// does not have is said in English. One more language is one more entry here.
export const TEXTS = {
  en: {
    tooCold: "It was too cold",
    lastTooCold: "Last time was too cold",
    chooseSensor: "Choose a sensor",
    checkSensors: "Check indoor sensors",
    more: "History and details",
    needSensor: "A sensor for indoor PM2.5, or for temperature and humidity, lets SkyLuma say when your rooms need ventilating.",
    outlook: "Forecast of the outdoor air alone. The advice above also takes your rooms into account.",
    outdoorsNow: "Outdoors now:",
    weighOutdoors: "The advice above goes by PM2.5, temperature and humidity only. Take the outdoor conditions into account as well.",
    offline: "It returns by itself when the data source answers.",
    ridingLimits: "Weather only: the state of the road and official warnings are not known.",
    noLocation: "No SkyLuma location is set up.",
    chooseLocation: "There are several SkyLuma locations. Choose one in the settings of this card.",
    goneLocation: "The chosen SkyLuma location was not found. It may be disabled or removed. Enable it again, or choose another one in the settings of this card.",
    waiting: "The advice is not there yet. It appears by itself.",
    nothingShown: "Nothing to show. Switch something on in the settings of this card, or enable the entities of this location.",
    noAccess: "Your user account has no access to this SkyLuma location.",
    noAccessAtAll: "Your user account has no access to any SkyLuma location.",
    nothingNow: "Nothing is currently shown for this location.",
    notYet: "Home Assistant is starting. This page is complete once it has started.",
    nothingHere: "Nothing to show here. Switch a recommendation on in the settings of this dashboard, or enable the entities of this location.",
    namelessLocation: "SkyLuma location",
    previewWaiting: "The preview appears once your locations are loaded.",
    previewNone: "There is no SkyLuma location for a preview. The dashboard shows each location once it is set up.",
    previewHidden: "All recommendations are hidden. The dashboard still shows the weather and the air quality of each location.",
    previewDisabled: "No location has these recommendations enabled, so there is no preview.",
    preview: "Preview: {place}",
    // The choices and fields of the settings, by what they are called in the configuration.
    labels: {
      ventilation: "Ventilation",
      laundry: "Laundry drying",
      riding: "Motorcycle riding",
      compact: "Compact",
      tiles: "Tiles",
      device_id: "Location",
      card_style: "Card style",
      current: "Current weather",
      daily: "Daily forecast",
      hourly: "Hourly forecast",
      european_aqi: "European AQI",
      us_aqi: "US AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV index",
      // The groups of these, and the cards that show them.
      advice: "Recommendations",
      weather: "Weather",
      air: "Air Quality",
      full: "Full",
    },
    showAdvice: "Show recommendations",
    oneLocation: "The location to show.",
    everyLocation: "The location to show. Leave empty for all of them.",
    needsEntity: "Shown once this entity is enabled.",
    pm25InAdvice: "The outdoor value, as a tile while the ventilation recommendation does not show it.",
    weatherAbout: "Current weather with the daily and the hourly forecast.",
    airAbout: "Air quality indexes, fine dust and the UV index.",
    fullAbout: "The whole SkyLuma dashboard as one card: recommendations, weather and air quality.",
    cardAbout: "When to ventilate, dry laundry outside and ride, with the reasons.",
    dashboardAbout: "Advice, weather and air quality for all your SkyLuma locations.",
    noConfig: "Invalid configuration",
    badStyle: "card_style must be one of: {styles}",
    badLocation: "device_id must be the ID of a SkyLuma location",
    badSwitch: "{option} must be true or false",
    // The credits: each gets links to the source and to its licence.
    dataBy: "Data by {source}, {licence}",
    weatherBy: "Weather data by {source}, {licence}",
    weatherProvidedBy: "Weather data provided by {source}, {licence}",
    weatherByEither: "Weather data by {source}{licence} or OpenWeather",
    weatherByOther: "Weather data provided through SkyLuma",
    airFrom: "Air quality from {source}",
    airFromBy: "Air quality from {source} by {by}, {licence}",
    adapted: "Adapted by SkyLuma",
    // How the attribution of an entity begins, by the provider of the weather.
    credits: {
      openmeteo: "Weather data by Open-Meteo.com",
      openweather: "Weather data by OpenWeather",
      other: "Weather data provided through SkyLuma",
    },
  },
  el: {
    tooCold: "Έκανε πολύ κρύο",
    lastTooCold: "Την τελευταία φορά έκανε πολύ κρύο",
    chooseSensor: "Επιλέξτε αισθητήρα",
    checkSensors: "Ελέγξτε τους εσωτερικούς αισθητήρες",
    more: "Ιστορικό και λεπτομέρειες",
    needSensor: "Με εσωτερικό αισθητήρα PM2.5, ή με αισθητήρες θερμοκρασίας και υγρασίας, το SkyLuma μπορεί να σας λέει πότε χρειάζονται αερισμό τα δωμάτιά σας.",
    outlook: "Η πρόγνωση αφορά μόνο τον εξωτερικό αέρα. Η παραπάνω σύσταση λαμβάνει υπόψη και τα δωμάτιά σας.",
    outdoorsNow: "Συνθήκες έξω τώρα:",
    weighOutdoors: "Η παραπάνω σύσταση βασίζεται μόνο στα PM2.5, τη θερμοκρασία και την υγρασία. Λάβετε υπόψη και τις υπόλοιπες συνθήκες έξω.",
    offline: "Θα επανέλθει αυτόματα μόλις απαντήσει η πηγή δεδομένων.",
    ridingLimits: "Η εκτίμηση αφορά μόνο τον καιρό. Δεν λαμβάνει υπόψη την κατάσταση του δρόμου ούτε επίσημες προειδοποιήσεις.",
    noLocation: "Δεν έχει προστεθεί τοποθεσία SkyLuma.",
    chooseLocation: "Υπάρχουν περισσότερες από μία τοποθεσίες SkyLuma. Επιλέξτε μία στις ρυθμίσεις αυτής της κάρτας.",
    goneLocation: "Η επιλεγμένη τοποθεσία SkyLuma δεν βρέθηκε. Μπορεί να έχει απενεργοποιηθεί ή αφαιρεθεί. Ενεργοποιήστε την ξανά ή επιλέξτε άλλη στις ρυθμίσεις αυτής της κάρτας.",
    waiting: "Η σύσταση δεν είναι ακόμη έτοιμη. Θα εμφανιστεί αυτόματα.",
    nothingShown: "Δεν υπάρχει κάτι για εμφάνιση. Ενεργοποιήστε μια σύσταση στις ρυθμίσεις αυτής της κάρτας ή ενεργοποιήστε τις οντότητες αυτής της τοποθεσίας.",
    noAccess: "Ο λογαριασμός σας δεν έχει πρόσβαση σε αυτή την τοποθεσία SkyLuma.",
    noAccessAtAll: "Ο λογαριασμός σας δεν έχει πρόσβαση σε καμία τοποθεσία SkyLuma.",
    nothingNow: "Προς το παρόν δεν εμφανίζεται κάτι για αυτή την τοποθεσία.",
    notYet: "Το Home Assistant ξεκινά. Αυτή η σελίδα θα συμπληρωθεί μόλις ολοκληρωθεί η εκκίνηση.",
    nothingHere: "Δεν υπάρχει κάτι για εμφάνιση εδώ. Ενεργοποιήστε μια σύσταση στις ρυθμίσεις αυτού του ταμπλό ή ενεργοποιήστε τις οντότητες αυτής της τοποθεσίας.",
    namelessLocation: "Τοποθεσία SkyLuma",
    previewWaiting: "Η προεπισκόπηση θα εμφανιστεί μόλις φορτωθούν οι τοποθεσίες σας.",
    previewNone: "Δεν υπάρχει τοποθεσία SkyLuma για προεπισκόπηση. Το ταμπλό δείχνει κάθε τοποθεσία μόλις προστεθεί.",
    previewHidden: "Όλες οι συστάσεις είναι κρυμμένες. Το ταμπλό εξακολουθεί να δείχνει τον καιρό και την ποιότητα του αέρα κάθε τοποθεσίας.",
    previewDisabled: "Αυτές οι συστάσεις δεν είναι ενεργές σε καμία τοποθεσία, οπότε δεν υπάρχει προεπισκόπηση.",
    preview: "Προεπισκόπηση: {place}",
    labels: {
      ventilation: "Αερισμός",
      laundry: "Άπλωμα ρούχων",
      riding: "Μοτοσυκλέτα",
      compact: "Συμπαγής",
      tiles: "Πλακίδια",
      device_id: "Τοποθεσία",
      card_style: "Εμφάνιση κάρτας",
      current: "Καιρός τώρα",
      daily: "Πρόγνωση ανά ημέρα",
      hourly: "Πρόγνωση ανά ώρα",
      european_aqi: "Ευρωπαϊκός δείκτης AQI",
      us_aqi: "Δείκτης AQI ΗΠΑ",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Δείκτης UV",
      advice: "Συστάσεις",
      weather: "Καιρός",
      air: "Ποιότητα αέρα",
      full: "Όλα",
    },
    showAdvice: "Συστάσεις που εμφανίζονται",
    oneLocation: "Η τοποθεσία που θα εμφανίζεται.",
    everyLocation: "Η τοποθεσία που θα εμφανίζεται. Αφήστε το κενό για όλες.",
    needsEntity: "Εμφανίζεται όταν ενεργοποιηθεί αυτή η οντότητα.",
    pm25InAdvice: "Η εξωτερική τιμή, ως πλακίδιο όσο δεν τη δείχνει η σύσταση αερισμού.",
    weatherAbout: "Ο καιρός τώρα, με πρόγνωση ανά ημέρα και ανά ώρα.",
    airAbout: "Δείκτες ποιότητας αέρα, αιωρούμενα σωματίδια και δείκτης UV.",
    fullAbout: "Ολόκληρο το ταμπλό του SkyLuma σε μία κάρτα: συστάσεις, καιρός και ποιότητα αέρα.",
    cardAbout: "Πότε να αερίσετε, να απλώσετε ρούχα και να βγείτε με τη μοτοσυκλέτα, και γιατί.",
    dashboardAbout: "Συστάσεις, καιρός και ποιότητα αέρα για όλες τις τοποθεσίες SkyLuma.",
    noConfig: "Μη έγκυρες ρυθμίσεις",
    badStyle: "Το card_style πρέπει να είναι ένα από τα: {styles}",
    badLocation: "Το device_id πρέπει να είναι το ID μιας τοποθεσίας SkyLuma",
    badSwitch: "Το {option} πρέπει να είναι true ή false",
    dataBy: "Δεδομένα από το {source}, {licence}",
    weatherBy: "Δεδομένα καιρού από το {source}, {licence}",
    weatherProvidedBy: "Δεδομένα καιρού από το {source}, {licence}",
    weatherByEither: "Δεδομένα καιρού από το {source}{licence} ή το OpenWeather",
    weatherByOther: "Δεδομένα καιρού μέσω του SkyLuma",
    airFrom: "Ποιότητα αέρα από το {source}",
    airFromBy: "Ποιότητα αέρα από το {source} μέσω του {by}, {licence}",
    adapted: "Επεξεργασία από το SkyLuma",
    credits: {
      openmeteo: "Δεδομένα καιρού από το Open-Meteo.com",
      openweather: "Δεδομένα καιρού από το OpenWeather",
      other: "Δεδομένα καιρού μέσω του SkyLuma",
    },
  },
  de: {
    tooCold: "Es war zu kalt",
    lastTooCold: "Letztes Mal war es zu kalt",
    chooseSensor: "Sensor auswählen",
    checkSensors: "Innensensoren prüfen",
    more: "Verlauf und Details",
    needSensor: "Mit einem Innensensor für PM2.5 oder mit Sensoren für Temperatur und Luftfeuchtigkeit kann SkyLuma dir sagen, wann deine Räume gelüftet werden müssen.",
    outlook: "Vorhersage nur für die Außenluft. Die Empfehlung oben berücksichtigt auch deine Räume.",
    outdoorsNow: "Jetzt draußen:",
    weighOutdoors: "Die Empfehlung oben richtet sich nur nach PM2.5, Temperatur und Luftfeuchtigkeit. Berücksichtige auch die Bedingungen draußen.",
    offline: "Die Anzeige kommt von selbst zurück, sobald die Datenquelle antwortet.",
    ridingLimits: "Nur das Wetter: Straßenzustand und amtliche Warnungen sind nicht bekannt.",
    noLocation: "Es ist kein SkyLuma-Standort eingerichtet.",
    chooseLocation: "Es gibt mehrere SkyLuma-Standorte. Wähle einen in den Einstellungen dieser Karte.",
    goneLocation: "Der ausgewählte SkyLuma-Standort wurde nicht gefunden. Vielleicht wurde er deaktiviert oder entfernt. Aktiviere ihn wieder oder wähle in den Einstellungen dieser Karte einen anderen.",
    waiting: "Die Empfehlung ist noch nicht da. Sie erscheint von selbst.",
    nothingShown: "Nichts anzuzeigen. Schalte in den Einstellungen dieser Karte etwas ein oder aktiviere die Entitäten dieses Standorts.",
    noAccess: "Dein Benutzerkonto hat keinen Zugriff auf diesen SkyLuma-Standort.",
    noAccessAtAll: "Dein Benutzerkonto hat auf keinen SkyLuma-Standort Zugriff.",
    nothingNow: "Für diesen Standort wird derzeit nichts angezeigt.",
    notYet: "Home Assistant startet. Diese Seite ist vollständig, sobald der Start abgeschlossen ist.",
    nothingHere: "Hier gibt es nichts anzuzeigen. Schalte in den Einstellungen dieses Dashboards eine Empfehlung ein oder aktiviere die Entitäten dieses Standorts.",
    namelessLocation: "SkyLuma-Standort",
    previewWaiting: "Die Vorschau erscheint, sobald deine Standorte geladen sind.",
    previewNone: "Es gibt keinen SkyLuma-Standort für eine Vorschau. Das Dashboard zeigt jeden Standort, sobald er eingerichtet ist.",
    previewHidden: "Alle Empfehlungen sind ausgeblendet. Das Dashboard zeigt weiterhin das Wetter und die Luftqualität jedes Standorts.",
    previewDisabled: "Diese Empfehlungen sind an keinem Standort aktiviert, daher gibt es keine Vorschau.",
    preview: "Vorschau: {place}",
    labels: {
      ventilation: "Lüften",
      laundry: "Wäschetrocknen",
      riding: "Motorradfahren",
      compact: "Kompakt",
      tiles: "Kacheln",
      device_id: "Standort",
      card_style: "Kartenstil",
      current: "Aktuelles Wetter",
      daily: "Tagesvorhersage",
      hourly: "Stundenvorhersage",
      european_aqi: "Europäischer AQI",
      us_aqi: "US-AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-Index",
      advice: "Empfehlungen",
      weather: "Wetter",
      air: "Luftqualität",
      full: "Komplett",
    },
    showAdvice: "Empfehlungen anzeigen",
    oneLocation: "Der Standort, der gezeigt wird.",
    everyLocation: "Der Standort, der gezeigt wird. Leer lassen für alle.",
    needsEntity: "Wird gezeigt, sobald diese Entität aktiviert ist.",
    pm25InAdvice: "Der Außenwert als Kachel, solange ihn die Lüftungsempfehlung nicht zeigt.",
    weatherAbout: "Aktuelles Wetter mit Tages- und Stundenvorhersage.",
    airAbout: "Luftqualitätsindizes, Feinstaub und UV-Index.",
    fullAbout: "Das ganze SkyLuma-Dashboard als eine Karte: Empfehlungen, Wetter und Luftqualität.",
    cardAbout: "Wann es günstig ist, zu lüften, Wäsche draußen zu trocknen und Motorrad zu fahren, mit den Gründen.",
    dashboardAbout: "Empfehlungen, Wetter und Luftqualität für alle deine SkyLuma-Standorte.",
    noConfig: "Ungültige Konfiguration",
    badStyle: "card_style muss einer dieser Werte sein: {styles}",
    badLocation: "device_id muss die ID eines SkyLuma-Standorts sein",
    badSwitch: "{option} muss true oder false sein",
    dataBy: "Daten von {source}, {licence}",
    weatherBy: "Wetterdaten von {source}, {licence}",
    weatherProvidedBy: "Wetterdaten bereitgestellt von {source}, {licence}",
    weatherByEither: "Wetterdaten von {source}{licence} oder OpenWeather",
    weatherByOther: "Wetterdaten bereitgestellt über SkyLuma",
    airFrom: "Luftqualität von {source}",
    airFromBy: "Luftqualität von {source} über {by}, {licence}",
    adapted: "Bearbeitet von SkyLuma",
    credits: {
      openmeteo: "Wetterdaten von Open-Meteo.com",
      openweather: "Wetterdaten von OpenWeather",
      other: "Wetterdaten bereitgestellt über SkyLuma",
    },
  },
  es: {
    tooCold: "Hizo demasiado frío",
    lastTooCold: "La última vez hizo demasiado frío",
    chooseSensor: "Elegir un sensor",
    checkSensors: "Revisar los sensores interiores",
    more: "Historial y detalles",
    needSensor: "Con un sensor interior de PM2.5, o de temperatura y humedad, SkyLuma puede decirte cuándo hace falta ventilar tus habitaciones.",
    outlook: "Pronóstico solo del aire exterior. La recomendación de arriba también tiene en cuenta tus habitaciones.",
    outdoorsNow: "Condiciones exteriores ahora:",
    weighOutdoors: "La recomendación de arriba se basa solo en el PM2.5, la temperatura y la humedad. Ten en cuenta también las condiciones exteriores.",
    offline: "Volverá automáticamente cuando responda la fuente de datos.",
    ridingLimits: "Solo el tiempo: no se conocen el estado de la carretera ni los avisos oficiales.",
    noLocation: "No hay ninguna ubicación de SkyLuma configurada.",
    chooseLocation: "Hay varias ubicaciones de SkyLuma. Elige una en los ajustes de esta tarjeta.",
    goneLocation: "No se ha encontrado la ubicación de SkyLuma elegida. Puede que esté deshabilitada o eliminada. Vuelve a habilitarla o elige otra en los ajustes de esta tarjeta.",
    waiting: "La recomendación aún no está lista. Aparecerá automáticamente.",
    nothingShown: "No hay nada que mostrar. Activa algo en los ajustes de esta tarjeta o habilita las entidades de esta ubicación.",
    noAccess: "Tu cuenta de usuario no tiene acceso a esta ubicación de SkyLuma.",
    noAccessAtAll: "Tu cuenta de usuario no tiene acceso a ninguna ubicación de SkyLuma.",
    nothingNow: "Ahora mismo no se muestra nada para esta ubicación.",
    notYet: "Home Assistant se está iniciando. Esta página estará completa cuando termine de iniciarse.",
    nothingHere: "No hay nada que mostrar aquí. Activa una recomendación en los ajustes de este panel de control o habilita las entidades de esta ubicación.",
    namelessLocation: "Ubicación de SkyLuma",
    previewWaiting: "La vista previa aparecerá cuando se carguen tus ubicaciones.",
    previewNone: "No hay ninguna ubicación de SkyLuma para la vista previa. El panel de control muestra cada ubicación en cuanto se configura.",
    previewHidden: "Todas las recomendaciones están ocultas. El panel de control sigue mostrando el tiempo y la calidad del aire de cada ubicación.",
    previewDisabled: "Ninguna ubicación tiene habilitadas estas recomendaciones, así que no hay vista previa.",
    preview: "Vista previa: {place}",
    labels: {
      ventilation: "Ventilación",
      laundry: "Secado de ropa",
      riding: "Ir en moto",
      compact: "Compacto",
      tiles: "Mosaicos",
      device_id: "Ubicación",
      card_style: "Estilo de la tarjeta",
      current: "Tiempo actual",
      daily: "Previsión diaria",
      hourly: "Previsión por horas",
      european_aqi: "AQI europeo",
      us_aqi: "AQI de EE. UU.",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Índice UV",
      advice: "Recomendaciones",
      weather: "Tiempo",
      air: "Calidad del aire",
      full: "Completa",
    },
    showAdvice: "Mostrar recomendaciones",
    oneLocation: "La ubicación que se muestra.",
    everyLocation: "La ubicación que se muestra. Déjalo vacío para mostrarlas todas.",
    needsEntity: "Se muestra cuando se habilita esta entidad.",
    pm25InAdvice: "El valor exterior, como mosaico mientras la recomendación de ventilación no lo muestre.",
    weatherAbout: "El tiempo actual con la previsión diaria y por horas.",
    airAbout: "Índices de calidad del aire, partículas finas e índice UV.",
    fullAbout: "Todo el panel de control de SkyLuma en una tarjeta: recomendaciones, tiempo y calidad del aire.",
    cardAbout: "Cuándo ventilar, secar la ropa fuera e ir en moto, y por qué.",
    dashboardAbout: "Recomendaciones, tiempo y calidad del aire de todas tus ubicaciones de SkyLuma.",
    noConfig: "Configuración no válida",
    badStyle: "card_style debe ser uno de estos valores: {styles}",
    badLocation: "device_id debe ser el ID de una ubicación de SkyLuma",
    badSwitch: "{option} debe ser true o false",
    dataBy: "Datos de {source}, {licence}",
    weatherBy: "Datos meteorológicos de {source}, {licence}",
    weatherProvidedBy: "Datos meteorológicos proporcionados por {source}, {licence}",
    weatherByEither: "Datos meteorológicos de {source}{licence} u OpenWeather",
    weatherByOther: "Datos meteorológicos proporcionados a través de SkyLuma",
    airFrom: "Calidad del aire de {source}",
    airFromBy: "Calidad del aire de {source} a través de {by}, {licence}",
    adapted: "Con adaptación de SkyLuma",
    credits: {
      openmeteo: "Datos meteorológicos de Open-Meteo.com",
      openweather: "Datos meteorológicos de OpenWeather",
      other: "Datos meteorológicos proporcionados a través de SkyLuma",
    },
  },
  fr: {
    tooCold: "Il faisait trop froid",
    lastTooCold: "La dernière fois, il faisait trop froid",
    chooseSensor: "Choisir un capteur",
    checkSensors: "Vérifier les capteurs intérieurs",
    more: "Historique et détails",
    needSensor: "Avec un capteur de PM2.5 intérieures, ou des capteurs de température et d’humidité, SkyLuma peut vous dire quand vos pièces ont besoin d’être aérées.",
    outlook: "Prévision concernant uniquement l’air extérieur. La recommandation ci-dessus tient aussi compte de vos pièces.",
    outdoorsNow: "Conditions actuelles dehors :",
    weighOutdoors: "La recommandation ci-dessus repose uniquement sur les PM2.5, la température et l’humidité. Tenez aussi compte des conditions extérieures.",
    offline: "L’affichage reviendra automatiquement dès que la source de données répondra.",
    ridingLimits: "Météo uniquement : l’état de la route et les alertes officielles ne sont pas connus.",
    noLocation: "Aucun lieu SkyLuma n’est configuré.",
    chooseLocation: "Il existe plusieurs lieux SkyLuma. Choisissez-en un dans les paramètres de cette carte.",
    goneLocation: "Le lieu SkyLuma choisi est introuvable. Il est peut-être désactivé ou supprimé. Réactivez-le ou choisissez-en un autre dans les paramètres de cette carte.",
    waiting: "La recommandation n’est pas encore disponible. Elle apparaîtra automatiquement.",
    nothingShown: "Rien à afficher. Activez un élément dans les paramètres de cette carte, ou activez les entités de ce lieu.",
    noAccess: "Votre compte utilisateur n’a pas accès à ce lieu SkyLuma.",
    noAccessAtAll: "Votre compte utilisateur n’a accès à aucun lieu SkyLuma.",
    nothingNow: "Rien n’est affiché pour ce lieu actuellement.",
    notYet: "Home Assistant démarre. Cette page sera complète une fois le démarrage terminé.",
    nothingHere: "Rien à afficher ici. Activez une recommandation dans les paramètres de ce tableau de bord, ou activez les entités de ce lieu.",
    namelessLocation: "Lieu SkyLuma",
    previewWaiting: "L’aperçu apparaîtra une fois vos lieux chargés.",
    previewNone: "Il n’y a aucun lieu SkyLuma pour un aperçu. Le tableau de bord affiche chaque lieu dès qu’il est configuré.",
    previewHidden: "Toutes les recommandations sont masquées. Le tableau de bord affiche toujours la météo et la qualité de l’air de chaque lieu.",
    previewDisabled: "Ces recommandations ne sont activées pour aucun lieu, il n’y a donc pas d’aperçu.",
    preview: "Aperçu : {place}",
    labels: {
      ventilation: "Aération",
      laundry: "Séchage du linge",
      riding: "Sortie à moto",
      compact: "Compact",
      tiles: "Tuiles",
      device_id: "Lieu",
      card_style: "Style de carte",
      current: "Météo actuelle",
      daily: "Prévisions par jour",
      hourly: "Prévisions par heure",
      european_aqi: "AQI européen",
      us_aqi: "AQI américain",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Indice UV",
      advice: "Recommandations",
      weather: "Météo",
      air: "Qualité de l’air",
      full: "Complète",
    },
    showAdvice: "Recommandations affichées",
    oneLocation: "Le lieu à afficher.",
    everyLocation: "Le lieu à afficher. Laissez vide pour les afficher tous.",
    needsEntity: "Affiché une fois cette entité activée.",
    pm25InAdvice: "La valeur extérieure, sous forme de tuile tant que la recommandation d’aération ne l’affiche pas.",
    weatherAbout: "La météo actuelle avec les prévisions par jour et par heure.",
    airAbout: "Indices de qualité de l’air, particules fines et indice UV.",
    fullAbout: "Tout le tableau de bord SkyLuma dans une carte : recommandations, météo et qualité de l’air.",
    cardAbout: "Quand aérer, sécher le linge dehors et rouler à moto, avec les raisons.",
    dashboardAbout: "Recommandations, météo et qualité de l’air pour tous vos lieux SkyLuma.",
    noConfig: "Configuration non valide",
    badStyle: "card_style doit être l’une de ces valeurs : {styles}",
    badLocation: "device_id doit être l’ID d’un lieu SkyLuma",
    badSwitch: "{option} doit être true ou false",
    dataBy: "Données fournies par {source}, {licence}",
    weatherBy: "Données météo fournies par {source}, {licence}",
    weatherProvidedBy: "Données météo fournies par {source}, {licence}",
    weatherByEither: "Données météo fournies par {source}{licence} ou OpenWeather",
    weatherByOther: "Données météo fournies via SkyLuma",
    airFrom: "Qualité de l’air de {source}",
    airFromBy: "Qualité de l’air de {source} via {by}, {licence}",
    adapted: "Adaptation par SkyLuma",
    credits: {
      openmeteo: "Données météo fournies par Open-Meteo.com",
      openweather: "Données météo fournies par OpenWeather",
      other: "Données météo fournies via SkyLuma",
    },
  },
  it: {
    tooCold: "Faceva troppo freddo",
    lastTooCold: "L’ultima volta faceva troppo freddo",
    chooseSensor: "Scegli un sensore",
    checkSensors: "Controlla i sensori interni",
    more: "Cronologia e dettagli",
    needSensor: "Con un sensore di PM2.5 interno, o con sensori di temperatura e umidità, SkyLuma può dirti quando le tue stanze hanno bisogno di essere arieggiate.",
    outlook: "Previsione della sola aria esterna. Il consiglio qui sopra tiene conto anche delle tue stanze.",
    outdoorsNow: "Condizioni attuali fuori:",
    weighOutdoors: "Il consiglio qui sopra si basa solo su PM2.5, temperatura e umidità. Tieni conto anche delle condizioni esterne.",
    offline: "Tornerà da solo quando la fonte dei dati risponderà.",
    ridingLimits: "Solo meteo: lo stato della strada e le allerte ufficiali non sono noti.",
    noLocation: "Nessun luogo SkyLuma è configurato.",
    chooseLocation: "Ci sono più luoghi SkyLuma. Scegline uno nelle impostazioni di questa scheda.",
    goneLocation: "Il luogo SkyLuma scelto non è stato trovato. Potrebbe essere disabilitato o rimosso. Riabilitalo o scegline un altro nelle impostazioni di questa scheda.",
    waiting: "Il consiglio non è ancora disponibile. Comparirà da solo.",
    nothingShown: "Niente da mostrare. Attiva qualcosa nelle impostazioni di questa scheda o abilita le entità di questo luogo.",
    noAccess: "Il tuo account utente non ha accesso a questo luogo SkyLuma.",
    noAccessAtAll: "Il tuo account utente non ha accesso ad alcun luogo SkyLuma.",
    nothingNow: "Al momento non viene mostrato nulla per questo luogo.",
    notYet: "Home Assistant è in fase di avvio. Questa pagina sarà completa ad avvio terminato.",
    nothingHere: "Niente da mostrare qui. Attiva un consiglio nelle impostazioni di questa plancia o abilita le entità di questo luogo.",
    namelessLocation: "Luogo SkyLuma",
    previewWaiting: "L’anteprima comparirà quando i tuoi luoghi saranno caricati.",
    previewNone: "Non c’è alcun luogo SkyLuma per un’anteprima. La plancia mostra ogni luogo non appena viene configurato.",
    previewHidden: "Tutti i consigli sono nascosti. La plancia mostra comunque il meteo e la qualità dell’aria di ogni luogo.",
    previewDisabled: "Nessun luogo ha questi consigli abilitati, quindi non c’è un’anteprima.",
    preview: "Anteprima: {place}",
    labels: {
      ventilation: "Ventilazione",
      laundry: "Asciugatura del bucato",
      riding: "Giro in moto",
      compact: "Compatto",
      tiles: "Riquadri",
      device_id: "Luogo",
      card_style: "Stile della scheda",
      current: "Meteo attuale",
      daily: "Previsioni giornaliere",
      hourly: "Previsioni orarie",
      european_aqi: "AQI europeo",
      us_aqi: "AQI statunitense",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Indice UV",
      advice: "Consigli",
      weather: "Meteo",
      air: "Qualità dell’aria",
      full: "Completa",
    },
    showAdvice: "Consigli mostrati",
    oneLocation: "Il luogo da mostrare.",
    everyLocation: "Il luogo da mostrare. Lascia vuoto per mostrarli tutti.",
    needsEntity: "Appare quando questa entità è abilitata.",
    pm25InAdvice: "Il valore esterno, come riquadro finché il consiglio di ventilazione non lo mostra.",
    weatherAbout: "Il meteo attuale con le previsioni giornaliere e orarie.",
    airAbout: "Indici di qualità dell’aria, polveri sottili e indice UV.",
    fullAbout: "Tutta la plancia SkyLuma in una scheda: consigli, meteo e qualità dell’aria.",
    cardAbout: "Quando arieggiare, asciugare il bucato fuori e andare in moto, con i motivi.",
    dashboardAbout: "Consigli, meteo e qualità dell’aria per tutti i tuoi luoghi SkyLuma.",
    noConfig: "Configurazione non valida",
    badStyle: "card_style deve essere uno di questi valori: {styles}",
    badLocation: "device_id deve essere l’ID di un luogo SkyLuma",
    badSwitch: "{option} deve essere true o false",
    dataBy: "Dati forniti da {source}, {licence}",
    weatherBy: "Dati meteo forniti da {source}, {licence}",
    weatherProvidedBy: "Dati meteo forniti da {source}, {licence}",
    weatherByEither: "Dati meteo forniti da {source}{licence} o OpenWeather",
    weatherByOther: "Dati meteo forniti tramite SkyLuma",
    airFrom: "Qualità dell’aria di {source}",
    airFromBy: "Qualità dell’aria di {source} tramite {by}, {licence}",
    adapted: "Adattamento di SkyLuma",
    credits: {
      openmeteo: "Dati meteo forniti da Open-Meteo.com",
      openweather: "Dati meteo forniti da OpenWeather",
      other: "Dati meteo forniti tramite SkyLuma",
    },
  },
  pt: {
    tooCold: "Esteve demasiado frio",
    lastTooCold: "Da última vez esteve demasiado frio",
    chooseSensor: "Escolher um sensor",
    checkSensors: "Verificar os sensores interiores",
    more: "Histórico e detalhes",
    needSensor: "Com um sensor interior de PM2.5, ou de temperatura e humidade, o SkyLuma pode indicar-lhe quando é preciso ventilar a sua casa.",
    outlook: "Previsão apenas do ar exterior. A recomendação acima também tem em conta o interior da sua casa.",
    outdoorsNow: "Condições no exterior agora:",
    weighOutdoors: "A recomendação acima baseia-se apenas no PM2.5, na temperatura e na humidade. Tenha também em conta as condições exteriores.",
    offline: "Volta automaticamente quando a fonte de dados responder.",
    ridingLimits: "Apenas o tempo: o estado da estrada e os avisos oficiais não são conhecidos.",
    noLocation: "Não há nenhuma localização do SkyLuma configurada.",
    chooseLocation: "Há várias localizações do SkyLuma. Escolha uma nas definições deste cartão.",
    goneLocation: "A localização do SkyLuma escolhida não foi encontrada. Pode estar desativada ou ter sido removida. Ative-a novamente ou escolha outra nas definições deste cartão.",
    waiting: "A recomendação ainda não está pronta. Aparece automaticamente.",
    nothingShown: "Não há nada para mostrar. Ative algo nas definições deste cartão ou ative as entidades desta localização.",
    noAccess: "A sua conta de utilizador não tem acesso a esta localização do SkyLuma.",
    noAccessAtAll: "A sua conta de utilizador não tem acesso a nenhuma localização do SkyLuma.",
    nothingNow: "De momento, não é mostrado nada para esta localização.",
    notYet: "O Home Assistant está a arrancar. Esta página ficará completa quando o arranque terminar.",
    nothingHere: "Não há nada para mostrar aqui. Ative uma recomendação nas definições deste painel ou ative as entidades desta localização.",
    namelessLocation: "Localização do SkyLuma",
    previewWaiting: "A pré-visualização aparece quando as suas localizações forem carregadas.",
    previewNone: "Não há nenhuma localização do SkyLuma para pré-visualizar. O painel mostra cada localização assim que for configurada.",
    previewHidden: "Todas as recomendações estão ocultas. O painel continua a mostrar o tempo e a qualidade do ar de cada localização.",
    previewDisabled: "Nenhuma localização tem estas recomendações ativadas, por isso não há pré-visualização.",
    preview: "Pré-visualização: {place}",
    labels: {
      ventilation: "Ventilação",
      laundry: "Secagem de roupa",
      riding: "Andar de moto",
      compact: "Compacto",
      tiles: "Mosaicos",
      device_id: "Localização",
      card_style: "Estilo do cartão",
      current: "Tempo atual",
      daily: "Previsão diária",
      hourly: "Previsão por hora",
      european_aqi: "AQI europeu",
      us_aqi: "AQI dos EUA",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Índice UV",
      advice: "Recomendações",
      weather: "Tempo",
      air: "Qualidade do ar",
      full: "Completo",
    },
    showAdvice: "Mostrar recomendações",
    oneLocation: "A localização a mostrar.",
    everyLocation: "A localização a mostrar. Deixe vazio para mostrar todas.",
    needsEntity: "Aparece quando esta entidade é ativada.",
    pm25InAdvice: "O valor exterior, como mosaico enquanto a recomendação de ventilação não o mostrar.",
    weatherAbout: "O tempo atual com a previsão diária e por hora.",
    airAbout: "Índices de qualidade do ar, partículas finas e índice UV.",
    fullAbout: "Todo o painel do SkyLuma num cartão: recomendações, tempo e qualidade do ar.",
    cardAbout: "Quando ventilar, secar a roupa lá fora e andar de moto, e porquê.",
    dashboardAbout: "Recomendações, tempo e qualidade do ar para todas as suas localizações do SkyLuma.",
    noConfig: "Configuração inválida",
    badStyle: "card_style tem de ser um destes valores: {styles}",
    badLocation: "device_id tem de ser o ID de uma localização do SkyLuma",
    badSwitch: "{option} tem de ser true ou false",
    dataBy: "Dados da {source}, {licence}",
    weatherBy: "Dados meteorológicos da {source}, {licence}",
    weatherProvidedBy: "Dados meteorológicos fornecidos pela {source}, {licence}",
    weatherByEither: "Dados meteorológicos da {source}{licence} ou da OpenWeather",
    weatherByOther: "Dados meteorológicos fornecidos através do SkyLuma",
    airFrom: "Qualidade do ar do {source}",
    airFromBy: "Qualidade do ar do {source} através da {by}, {licence}",
    adapted: "Com adaptação do SkyLuma",
    credits: {
      openmeteo: "Dados meteorológicos da Open-Meteo.com",
      openweather: "Dados meteorológicos da OpenWeather",
      other: "Dados meteorológicos fornecidos através do SkyLuma",
    },
  },
  nl: {
    tooCold: "Het was te koud",
    lastTooCold: "De vorige keer was het te koud",
    chooseSensor: "Kies een sensor",
    checkSensors: "Controleer binnensensoren",
    more: "Geschiedenis en details",
    needSensor: "Met een binnensensor voor PM2.5, of met sensoren voor temperatuur en luchtvochtigheid, kan SkyLuma aangeven wanneer je kamers geventileerd moeten worden.",
    outlook: "Verwachting voor alleen de buitenlucht. Het advies hierboven houdt ook rekening met je kamers.",
    outdoorsNow: "Nu buiten:",
    weighOutdoors: "Het advies hierboven kijkt alleen naar PM2.5, temperatuur en luchtvochtigheid. Houd ook rekening met de omstandigheden buiten.",
    offline: "Dit komt vanzelf terug zodra de gegevensbron antwoordt.",
    ridingLimits: "Alleen het weer: de toestand van de weg en officiële waarschuwingen zijn niet bekend.",
    noLocation: "Er is geen SkyLuma-locatie ingesteld.",
    chooseLocation: "Er zijn meerdere SkyLuma-locaties. Kies er een in de instellingen van deze kaart.",
    goneLocation: "De gekozen SkyLuma-locatie is niet gevonden. Misschien is die uitgeschakeld of verwijderd. Schakel de locatie weer in of kies een andere in de instellingen van deze kaart.",
    waiting: "Het advies is er nog niet. Het verschijnt vanzelf.",
    nothingShown: "Niets om te tonen. Schakel iets in bij de instellingen van deze kaart of schakel de entiteiten van deze locatie in.",
    noAccess: "Je gebruikersaccount heeft geen toegang tot deze SkyLuma-locatie.",
    noAccessAtAll: "Je gebruikersaccount heeft tot geen enkele SkyLuma-locatie toegang.",
    nothingNow: "Voor deze locatie wordt momenteel niets getoond.",
    notYet: "Home Assistant wordt gestart. Deze pagina is volledig zodra dat klaar is.",
    nothingHere: "Hier is niets om te tonen. Schakel een advies in bij de instellingen van dit dashboard of schakel de entiteiten van deze locatie in.",
    namelessLocation: "SkyLuma-locatie",
    previewWaiting: "Het voorbeeld verschijnt zodra je locaties zijn geladen.",
    previewNone: "Er is geen SkyLuma-locatie voor een voorbeeld. Het dashboard toont elke locatie zodra die is ingesteld.",
    previewHidden: "Alle adviezen zijn verborgen. Het dashboard toont nog steeds het weer en de luchtkwaliteit van elke locatie.",
    previewDisabled: "Deze adviezen zijn bij geen enkele locatie ingeschakeld, dus er is geen voorbeeld.",
    preview: "Voorbeeld: {place}",
    labels: {
      ventilation: "Ventileren",
      laundry: "Was drogen",
      riding: "Motorrijden",
      compact: "Compact",
      tiles: "Tegels",
      device_id: "Locatie",
      card_style: "Kaartstijl",
      current: "Huidig weer",
      daily: "Verwachting per dag",
      hourly: "Verwachting per uur",
      european_aqi: "Europese AQI",
      us_aqi: "Amerikaanse AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-index",
      advice: "Adviezen",
      weather: "Weer",
      air: "Luchtkwaliteit",
      full: "Compleet",
    },
    showAdvice: "Adviezen tonen",
    oneLocation: "De locatie die wordt getoond.",
    everyLocation: "De locatie die wordt getoond. Laat leeg voor alle locaties.",
    needsEntity: "Wordt getoond zodra deze entiteit is ingeschakeld.",
    pm25InAdvice: "De buitenwaarde, als tegel zolang het ventilatieadvies die niet toont.",
    weatherAbout: "Het huidige weer met de verwachting per dag en per uur.",
    airAbout: "Luchtkwaliteitsindexen, fijnstof en UV-index.",
    fullAbout: "Het hele SkyLuma-dashboard als één kaart: adviezen, weer en luchtkwaliteit.",
    cardAbout: "Wanneer het gunstig is om te ventileren, de was buiten te drogen en motor te rijden, met de redenen.",
    dashboardAbout: "Adviezen, weer en luchtkwaliteit voor al je SkyLuma-locaties.",
    noConfig: "Ongeldige configuratie",
    badStyle: "card_style moet een van deze waarden zijn: {styles}",
    badLocation: "device_id moet de ID van een SkyLuma-locatie zijn",
    badSwitch: "{option} moet true of false zijn",
    dataBy: "Gegevens van {source}, {licence}",
    weatherBy: "Weergegevens van {source}, {licence}",
    weatherProvidedBy: "Weergegevens geleverd door {source}, {licence}",
    weatherByEither: "Weergegevens van {source}{licence} of OpenWeather",
    weatherByOther: "Weergegevens geleverd via SkyLuma",
    airFrom: "Luchtkwaliteit van {source}",
    airFromBy: "Luchtkwaliteit van {source} via {by}, {licence}",
    adapted: "Bewerkt door SkyLuma",
    credits: {
      openmeteo: "Weergegevens van Open-Meteo.com",
      openweather: "Weergegevens van OpenWeather",
      other: "Weergegevens geleverd via SkyLuma",
    },
  },
  sv: {
    tooCold: "Det var för kallt",
    lastTooCold: "Förra gången var det för kallt",
    chooseSensor: "Välj en sensor",
    checkSensors: "Kontrollera inomhussensorerna",
    more: "Historik och detaljer",
    needSensor: "Med en sensor för PM2.5 inomhus, eller för temperatur och luftfuktighet, kan SkyLuma tala om när rummen behöver vädras.",
    outlook: "Prognosen gäller bara uteluften. Rekommendationen ovan tar även hänsyn till dina rum.",
    outdoorsNow: "Förhållanden ute nu:",
    weighOutdoors: "Rekommendationen ovan utgår bara från PM2.5, temperatur och luftfuktighet. Ta även hänsyn till förhållandena ute.",
    offline: "Det kommer tillbaka av sig självt när datakällan svarar.",
    ridingLimits: "Gäller bara vädret: vägens skick och officiella varningar är inte kända.",
    noLocation: "Ingen SkyLuma-plats har konfigurerats.",
    chooseLocation: "Det finns flera SkyLuma-platser. Välj en i kortets inställningar.",
    goneLocation: "Den valda SkyLuma-platsen hittades inte. Den kan vara inaktiverad eller borttagen. Aktivera den igen eller välj en annan i kortets inställningar.",
    waiting: "Rekommendationen är inte klar ännu. Den visas av sig själv.",
    nothingShown: "Det finns inget att visa. Slå på något i kortets inställningar eller aktivera platsens entiteter.",
    noAccess: "Ditt användarkonto har inte åtkomst till den här SkyLuma-platsen.",
    noAccessAtAll: "Ditt användarkonto har inte åtkomst till någon SkyLuma-plats.",
    nothingNow: "Just nu visas inget för den här platsen.",
    notYet: "Home Assistant startar. Sidan blir komplett när starten är klar.",
    nothingHere: "Det finns inget att visa här. Slå på en rekommendation i kontrollpanelens inställningar eller aktivera platsens entiteter.",
    namelessLocation: "SkyLuma-plats",
    previewWaiting: "Förhandsvisningen visas när dina platser har lästs in.",
    previewNone: "Det finns ingen SkyLuma-plats att förhandsvisa. Kontrollpanelen visar varje plats när den har konfigurerats.",
    previewHidden: "Alla rekommendationer är dolda. Kontrollpanelen visar fortfarande väder och luftkvalitet för varje plats.",
    previewDisabled: "De här rekommendationerna är inte aktiverade för någon plats, så det finns ingen förhandsvisning.",
    preview: "Förhandsvisning: {place}",
    labels: {
      ventilation: "Vädring",
      laundry: "Torkning av tvätt",
      riding: "Motorcykelkörning",
      compact: "Kompakt",
      tiles: "Brickor",
      device_id: "Plats",
      card_style: "Kortets stil",
      current: "Vädret nu",
      daily: "Prognos per dag",
      hourly: "Prognos per timme",
      european_aqi: "Europeiskt AQI",
      us_aqi: "Amerikanskt AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-index",
      advice: "Rekommendationer",
      weather: "Väder",
      air: "Luftkvalitet",
      full: "Komplett",
    },
    showAdvice: "Rekommendationer som visas",
    oneLocation: "Platsen som visas.",
    everyLocation: "Platsen som visas. Lämna tomt för alla.",
    needsEntity: "Visas när den här entiteten är aktiverad.",
    pm25InAdvice: "Utomhusvärdet, som en ruta så länge vädringsrekommendationen inte visar det.",
    weatherAbout: "Vädret nu med prognos per dag och per timme.",
    airAbout: "Luftkvalitetsindex, fina partiklar och UV-index.",
    fullAbout: "Hela SkyLumas kontrollpanel som ett kort: rekommendationer, väder och luftkvalitet.",
    cardAbout: "När du kan vädra, torka tvätt utomhus och köra motorcykel, och varför.",
    dashboardAbout: "Rekommendationer, väder och luftkvalitet för alla dina SkyLuma-platser.",
    noConfig: "Ogiltig konfiguration",
    badStyle: "card_style måste vara något av följande: {styles}",
    badLocation: "device_id måste vara ID för en SkyLuma-plats",
    badSwitch: "{option} måste vara true eller false",
    dataBy: "Data från {source}, {licence}",
    weatherBy: "Väderdata från {source}, {licence}",
    weatherProvidedBy: "Väderdata från {source}, {licence}",
    weatherByEither: "Väderdata från {source}{licence} eller OpenWeather",
    weatherByOther: "Väderdata via SkyLuma",
    airFrom: "Luftkvalitet från {source}",
    airFromBy: "Luftkvalitet från {source} via {by}, {licence}",
    adapted: "Bearbetning av SkyLuma",
    credits: {
      openmeteo: "Väderdata från Open-Meteo.com",
      openweather: "Väderdata från OpenWeather",
      other: "Väderdata via SkyLuma",
    },
  },
  da: {
    tooCold: "Det var for koldt",
    lastTooCold: "Sidste gang var det for koldt",
    chooseSensor: "Vælg en sensor",
    checkSensors: "Kontrollér de indendørs sensorer",
    more: "Historik og detaljer",
    needSensor: "Med en sensor for PM2.5 indendørs, eller for temperatur og luftfugtighed, kan SkyLuma fortælle, hvornår dine rum trænger til udluftning.",
    outlook: "Prognosen gælder kun udeluften. Anbefalingen ovenfor tager også hensyn til dine rum.",
    outdoorsNow: "Forhold ude nu:",
    weighOutdoors: "Anbefalingen ovenfor bygger kun på PM2.5, temperatur og luftfugtighed. Tag også hensyn til forholdene ude.",
    offline: "Det vender tilbage af sig selv, når datakilden svarer.",
    ridingLimits: "Gælder kun vejret: vejens tilstand og officielle varsler er ikke kendt.",
    noLocation: "Der er ikke konfigureret noget SkyLuma-sted.",
    chooseLocation: "Der er flere SkyLuma-steder. Vælg et i kortets indstillinger.",
    goneLocation: "Det valgte SkyLuma-sted blev ikke fundet. Det kan være deaktiveret eller fjernet. Aktivér det igen, eller vælg et andet i kortets indstillinger.",
    waiting: "Anbefalingen er ikke klar endnu. Den vises af sig selv.",
    nothingShown: "Der er intet at vise. Slå noget til i kortets indstillinger, eller aktivér stedets entiteter.",
    noAccess: "Din brugerkonto har ikke adgang til dette SkyLuma-sted.",
    noAccessAtAll: "Din brugerkonto har ikke adgang til noget SkyLuma-sted.",
    nothingNow: "Der vises i øjeblikket intet for dette sted.",
    notYet: "Home Assistant starter. Siden er komplet, når starten er fuldført.",
    nothingHere: "Der er intet at vise her. Slå en anbefaling til i betjeningspanelets indstillinger, eller aktivér stedets entiteter.",
    namelessLocation: "SkyLuma-sted",
    previewWaiting: "Forhåndsvisningen vises, når dine steder er indlæst.",
    previewNone: "Der er ikke noget SkyLuma-sted at forhåndsvise. Betjeningspanelet viser hvert sted, når det er konfigureret.",
    previewHidden: "Alle anbefalinger er skjult. Betjeningspanelet viser stadig vejr og luftkvalitet for hvert sted.",
    previewDisabled: "Disse anbefalinger er ikke aktiveret for noget sted, så der er ingen forhåndsvisning.",
    preview: "Forhåndsvisning: {place}",
    labels: {
      ventilation: "Udluftning",
      laundry: "Tørring af vasketøj",
      riding: "Motorcykelkørsel",
      compact: "Kompakt",
      tiles: "Fliser",
      device_id: "Sted",
      card_style: "Kortets stil",
      current: "Vejret nu",
      daily: "Prognose pr. dag",
      hourly: "Prognose pr. time",
      european_aqi: "Europæisk AQI",
      us_aqi: "Amerikansk AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-indeks",
      advice: "Anbefalinger",
      weather: "Vejr",
      air: "Luftkvalitet",
      full: "Komplet",
    },
    showAdvice: "Anbefalinger, der vises",
    oneLocation: "Stedet, der vises.",
    everyLocation: "Stedet, der vises. Lad feltet være tomt for at vise alle.",
    needsEntity: "Vises, når denne entitet er aktiveret.",
    pm25InAdvice: "Udendørsværdien, som et felt så længe udluftningsanbefalingen ikke viser den.",
    weatherAbout: "Vejret nu med prognose pr. dag og pr. time.",
    airAbout: "Luftkvalitetsindeks, fine partikler og UV-indeks.",
    fullAbout: "Hele SkyLumas betjeningspanel som ét kort: anbefalinger, vejr og luftkvalitet.",
    cardAbout: "Hvornår du kan lufte ud, tørre vasketøj udendørs og køre motorcykel, og hvorfor.",
    dashboardAbout: "Anbefalinger, vejr og luftkvalitet for alle dine SkyLuma-steder.",
    noConfig: "Ugyldig konfiguration",
    badStyle: "card_style skal være en af følgende: {styles}",
    badLocation: "device_id skal være ID’et for et SkyLuma-sted",
    badSwitch: "{option} skal være true eller false",
    dataBy: "Data fra {source}, {licence}",
    weatherBy: "Vejrdata fra {source}, {licence}",
    weatherProvidedBy: "Vejrdata fra {source}, {licence}",
    weatherByEither: "Vejrdata fra {source}{licence} eller OpenWeather",
    weatherByOther: "Vejrdata via SkyLuma",
    airFrom: "Luftkvalitet fra {source}",
    airFromBy: "Luftkvalitet fra {source} via {by}, {licence}",
    adapted: "Bearbejdning af SkyLuma",
    credits: {
      openmeteo: "Vejrdata fra Open-Meteo.com",
      openweather: "Vejrdata fra OpenWeather",
      other: "Vejrdata via SkyLuma",
    },
  },
  nb: {
    tooCold: "Det var for kaldt",
    lastTooCold: "Forrige gang var det for kaldt",
    chooseSensor: "Velg en sensor",
    checkSensors: "Sjekk sensorene inne",
    more: "Historikk og detaljer",
    needSensor: "Med en sensor for PM2.5 inne, eller for temperatur og luftfuktighet, kan SkyLuma si fra når rommene dine trenger lufting.",
    outlook: "Prognosen gjelder bare uteluften. Anbefalingen over tar også hensyn til rommene dine.",
    outdoorsNow: "Forhold ute nå:",
    weighOutdoors: "Anbefalingen over bygger bare på PM2.5, temperatur og luftfuktighet. Ta også hensyn til forholdene ute.",
    offline: "Det kommer tilbake av seg selv når datakilden svarer.",
    ridingLimits: "Gjelder bare været: veiens tilstand og offisielle varsler er ikke kjent.",
    noLocation: "Ingen SkyLuma-steder er satt opp.",
    chooseLocation: "Det finnes flere SkyLuma-steder. Velg ett i innstillingene for dette kortet.",
    goneLocation: "Det valgte SkyLuma-stedet ble ikke funnet. Det kan være deaktivert eller fjernet. Aktiver det igjen, eller velg et annet i innstillingene for dette kortet.",
    waiting: "Anbefalingen er ikke klar ennå. Den vises av seg selv.",
    nothingShown: "Ingenting å vise. Slå på noe i innstillingene for dette kortet, eller aktiver entitetene for dette stedet.",
    noAccess: "Brukerkontoen din har ikke tilgang til dette SkyLuma-stedet.",
    noAccessAtAll: "Brukerkontoen din har ikke tilgang til noe SkyLuma-sted.",
    nothingNow: "Ingenting vises for dette stedet akkurat nå.",
    notYet: "Home Assistant starter. Denne siden er komplett når oppstarten er ferdig.",
    nothingHere: "Ingenting å vise her. Slå på en anbefaling i innstillingene for dette dashbordet, eller aktiver entitetene for dette stedet.",
    namelessLocation: "SkyLuma-sted",
    previewWaiting: "Forhåndsvisningen kommer når stedene dine er lastet inn.",
    previewNone: "Det finnes ikke noe SkyLuma-sted å forhåndsvise. Dashbordet viser hvert sted så snart det er satt opp.",
    previewHidden: "Alle anbefalinger er skjult. Dashbordet viser fortsatt været og luftkvaliteten for hvert sted.",
    previewDisabled: "Ingen steder har disse anbefalingene aktivert, så det er ingen forhåndsvisning.",
    preview: "Forhåndsvisning: {place}",
    labels: {
      ventilation: "Lufting",
      laundry: "Klestørk",
      riding: "Motorsykkelkjøring",
      compact: "Kompakt",
      tiles: "Fliser",
      device_id: "Sted",
      card_style: "Kortstil",
      current: "Været nå",
      daily: "Varsel per dag",
      hourly: "Varsel per time",
      european_aqi: "Europeisk AQI",
      us_aqi: "Amerikansk AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-indeks",
      advice: "Anbefalinger",
      weather: "Vær",
      air: "Luftkvalitet",
      full: "Komplett",
    },
    showAdvice: "Vis anbefalinger",
    oneLocation: "Stedet som vises.",
    everyLocation: "Stedet som vises. La feltet stå tomt for å vise alle.",
    needsEntity: "Vises når denne entiteten er aktivert.",
    pm25InAdvice: "Utendørsverdien, som en flis så lenge lufteanbefalingen ikke viser den.",
    weatherAbout: "Været nå med varsel per dag og per time.",
    airAbout: "Luftkvalitetsindekser, svevestøv og UV-indeks.",
    fullAbout: "Hele SkyLuma-dashbordet som ett kort: anbefalinger, vær og luftkvalitet.",
    cardAbout: "Når det passer å lufte, tørke klær ute og kjøre motorsykkel, og hvorfor.",
    dashboardAbout: "Anbefalinger, vær og luftkvalitet for alle SkyLuma-stedene dine.",
    noConfig: "Ugyldig konfigurasjon",
    badStyle: "card_style må være en av: {styles}",
    badLocation: "device_id må være ID-en til et SkyLuma-sted",
    badSwitch: "{option} må være true eller false",
    dataBy: "Data fra {source}, {licence}",
    weatherBy: "Værdata fra {source}, {licence}",
    weatherProvidedBy: "Værdata levert av {source}, {licence}",
    weatherByEither: "Værdata fra {source}{licence} eller OpenWeather",
    weatherByOther: "Værdata levert gjennom SkyLuma",
    airFrom: "Luftkvalitet fra {source}",
    airFromBy: "Luftkvalitet fra {source} via {by}, {licence}",
    adapted: "Tilpasset av SkyLuma",
    credits: {
      openmeteo: "Værdata fra Open-Meteo.com",
      openweather: "Værdata fra OpenWeather",
      other: "Værdata levert gjennom SkyLuma",
    },
  },
  fi: {
    tooCold: "Oli liian kylmää",
    lastTooCold: "Viimeksi oli liian kylmää",
    chooseSensor: "Valitse anturi",
    checkSensors: "Tarkista sisäanturit",
    more: "Historia ja tiedot",
    needSensor: "Sisäilman PM2.5-anturin tai lämpötila- ja kosteusanturien avulla SkyLuma voi kertoa, milloin huoneesi tarvitsevat tuuletusta.",
    outlook: "Ennuste koskee vain ulkoilmaa. Yllä oleva suositus ottaa huomioon myös huoneesi.",
    outdoorsNow: "Olosuhteet ulkona nyt:",
    weighOutdoors: "Yllä oleva suositus perustuu vain PM2.5-arvoon, lämpötilaan ja kosteuteen. Ota huomioon myös ulko-olosuhteet.",
    offline: "Tiedot palaavat itsestään, kun tietolähde vastaa.",
    ridingLimits: "Koskee vain säätä: tien kunto ja viralliset varoitukset eivät ole tiedossa.",
    noLocation: "SkyLuma-sijaintia ei ole määritetty.",
    chooseLocation: "SkyLuma-sijainteja on useita. Valitse yksi tämän kortin asetuksissa.",
    goneLocation: "Valittua SkyLuma-sijaintia ei löytynyt. Se on ehkä poistettu tai poissa käytöstä. Ota se uudelleen käyttöön tai valitse toinen tämän kortin asetuksissa.",
    waiting: "Suositus ei ole vielä valmis. Se ilmestyy itsestään.",
    nothingShown: "Ei näytettävää. Ota jotain käyttöön tämän kortin asetuksissa tai ota tämän sijainnin entiteetit käyttöön.",
    noAccess: "Käyttäjätililläsi ei ole pääsyä tähän SkyLuma-sijaintiin.",
    noAccessAtAll: "Käyttäjätililläsi ei ole pääsyä mihinkään SkyLuma-sijaintiin.",
    nothingNow: "Tästä sijainnista ei näytetä juuri nyt mitään.",
    notYet: "Home Assistant käynnistyy. Tämä sivu täydentyy, kun käynnistys on valmis.",
    nothingHere: "Tässä ei ole näytettävää. Ota jokin suositus käyttöön tämän kojelaudan asetuksissa tai ota tämän sijainnin entiteetit käyttöön.",
    namelessLocation: "SkyLuma-sijainti",
    previewWaiting: "Esikatselu näkyy, kun sijaintisi on ladattu.",
    previewNone: "Esikatseltavaa SkyLuma-sijaintia ei ole. Kojelauta näyttää jokaisen sijainnin, kun se on määritetty.",
    previewHidden: "Kaikki suositukset on piilotettu. Kojelauta näyttää silti jokaisen sijainnin sään ja ilmanlaadun.",
    previewDisabled: "Nämä suositukset eivät ole käytössä missään sijainnissa, joten esikatselua ei ole.",
    preview: "Esikatselu: {place}",
    labels: {
      ventilation: "Tuuletus",
      laundry: "Pyykin kuivaus",
      riding: "Moottoripyöräily",
      compact: "Tiivis",
      tiles: "Laatat",
      device_id: "Sijainti",
      card_style: "Kortin tyyli",
      current: "Sää nyt",
      daily: "Päiväennuste",
      hourly: "Tuntiennuste",
      european_aqi: "Eurooppalainen AQI",
      us_aqi: "Yhdysvaltalainen AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV-indeksi",
      advice: "Suositukset",
      weather: "Sää",
      air: "Ilmanlaatu",
      full: "Kaikki",
    },
    showAdvice: "Näytettävät suositukset",
    oneLocation: "Näytettävä sijainti.",
    everyLocation: "Näytettävä sijainti. Jätä tyhjäksi, niin kaikki näytetään.",
    needsEntity: "Näkyy, kun tämä entiteetti on otettu käyttöön.",
    pm25InAdvice: "Ulkoilman arvo omana ruutunaan, kun tuuletussuositus ei näytä sitä.",
    weatherAbout: "Sää nyt sekä päivä- ja tuntiennuste.",
    airAbout: "Ilmanlaatuindeksit, pienhiukkaset ja UV-indeksi.",
    fullAbout: "Koko SkyLuman kojelauta yhtenä korttina: suositukset, sää ja ilmanlaatu.",
    cardAbout: "Milloin kannattaa tuulettaa, kuivata pyykkiä ulkona ja ajaa moottoripyörällä, ja miksi.",
    dashboardAbout: "Suositukset, sää ja ilmanlaatu kaikista SkyLuma-sijainneistasi.",
    noConfig: "Virheelliset asetukset",
    badStyle: "card_style-arvon on oltava jokin näistä: {styles}",
    badLocation: "device_id-arvon on oltava SkyLuma-sijainnin tunnus",
    badSwitch: "Asetuksen {option} arvon on oltava true tai false",
    dataBy: "Tiedot: {source}, {licence}",
    weatherBy: "Säätiedot: {source}, {licence}",
    weatherProvidedBy: "Säätiedot toimittaa {source}, {licence}",
    weatherByEither: "Säätiedot: {source}{licence} tai OpenWeather",
    weatherByOther: "Säätiedot SkyLuman kautta",
    airFrom: "Ilmanlaatu: {source}",
    airFromBy: "Ilmanlaatu: {source}, välittäjä {by}, {licence}",
    adapted: "Muokannut SkyLuma",
    credits: {
      openmeteo: "Säätiedot: Open-Meteo.com",
      openweather: "Säätiedot: OpenWeather",
      other: "Säätiedot SkyLuman kautta",
    },
  },
  pl: {
    tooCold: "Było za zimno",
    lastTooCold: "Ostatnim razem było za zimno",
    chooseSensor: "Wybierz czujnik",
    checkSensors: "Sprawdź czujniki w pomieszczeniu",
    more: "Historia i szczegóły",
    needSensor: "Z czujnikiem PM2.5 w pomieszczeniu albo z czujnikami temperatury i wilgotności SkyLuma może podpowiadać, kiedy twoje pomieszczenia wymagają wietrzenia.",
    outlook: "Prognoza dotyczy tylko powietrza na zewnątrz. Powyższe zalecenie uwzględnia też twoje pomieszczenia.",
    outdoorsNow: "Warunki na zewnątrz teraz:",
    weighOutdoors: "Powyższe zalecenie opiera się tylko na PM2.5, temperaturze i wilgotności. Weź pod uwagę także warunki na zewnątrz.",
    offline: "Wróci samo, gdy źródło danych odpowie.",
    ridingLimits: "Tylko pogoda: stan drogi i oficjalne ostrzeżenia nie są znane.",
    noLocation: "Nie skonfigurowano żadnej lokalizacji SkyLuma.",
    chooseLocation: "Istnieje kilka lokalizacji SkyLuma. Wybierz jedną w ustawieniach tej karty.",
    goneLocation: "Nie znaleziono wybranej lokalizacji SkyLuma. Mogła zostać wyłączona lub usunięta. Włącz ją ponownie albo wybierz inną w ustawieniach tej karty.",
    waiting: "Zalecenia jeszcze nie ma. Pojawi się samo.",
    nothingShown: "Nie ma nic do pokazania. Włącz coś w ustawieniach tej karty albo włącz encje tej lokalizacji.",
    noAccess: "Twoje konto użytkownika nie ma dostępu do tej lokalizacji SkyLuma.",
    noAccessAtAll: "Twoje konto użytkownika nie ma dostępu do żadnej lokalizacji SkyLuma.",
    nothingNow: "Dla tej lokalizacji nic się teraz nie wyświetla.",
    notYet: "Home Assistant się uruchamia. Ta strona będzie kompletna, gdy uruchamianie się zakończy.",
    nothingHere: "Nie ma tu nic do pokazania. Włącz zalecenie w ustawieniach tego panelu albo włącz encje tej lokalizacji.",
    namelessLocation: "Lokalizacja SkyLuma",
    previewWaiting: "Podgląd pojawi się po wczytaniu twoich lokalizacji.",
    previewNone: "Nie ma lokalizacji SkyLuma do podglądu. Panel pokazuje każdą lokalizację po jej skonfigurowaniu.",
    previewHidden: "Wszystkie zalecenia są ukryte. Panel nadal pokazuje pogodę i jakość powietrza w każdej lokalizacji.",
    previewDisabled: "W żadnej lokalizacji te zalecenia nie są włączone, więc nie ma podglądu.",
    preview: "Podgląd: {place}",
    labels: {
      ventilation: "Wietrzenie",
      laundry: "Suszenie prania",
      riding: "Jazda motocyklem",
      compact: "Kompaktowy",
      tiles: "Kafelki",
      device_id: "Lokalizacja",
      card_style: "Styl karty",
      current: "Pogoda teraz",
      daily: "Prognoza dzienna",
      hourly: "Prognoza godzinowa",
      european_aqi: "Europejski AQI",
      us_aqi: "Amerykański AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Indeks UV",
      advice: "Zalecenia",
      weather: "Pogoda",
      air: "Jakość powietrza",
      full: "Całość",
    },
    showAdvice: "Pokazywane zalecenia",
    oneLocation: "Pokazywana lokalizacja.",
    everyLocation: "Pokazywana lokalizacja. Zostaw puste, aby pokazać wszystkie.",
    needsEntity: "Widoczne po włączeniu tej encji.",
    pm25InAdvice: "Wartość na zewnątrz, jako kafelek, gdy nie pokazuje jej zalecenie wietrzenia.",
    weatherAbout: "Pogoda teraz z prognozą dzienną i godzinową.",
    airAbout: "Indeksy jakości powietrza, pyły zawieszone i indeks UV.",
    fullAbout: "Cały panel SkyLuma jako jedna karta: zalecenia, pogoda i jakość powietrza.",
    cardAbout: "Kiedy wietrzyć, suszyć pranie na zewnątrz i jeździć motocyklem, wraz z powodami.",
    dashboardAbout: "Zalecenia, pogoda i jakość powietrza dla wszystkich twoich lokalizacji SkyLuma.",
    noConfig: "Nieprawidłowa konfiguracja",
    badStyle: "card_style musi mieć jedną z wartości: {styles}",
    badLocation: "device_id musi być identyfikatorem lokalizacji SkyLuma",
    badSwitch: "{option} musi mieć wartość true lub false",
    dataBy: "Dane: {source}, {licence}",
    weatherBy: "Dane pogodowe: {source}, {licence}",
    weatherProvidedBy: "Dane pogodowe: {source}, {licence}",
    weatherByEither: "Dane pogodowe: {source}{licence} lub OpenWeather",
    weatherByOther: "Dane pogodowe za pośrednictwem SkyLuma",
    airFrom: "Jakość powietrza: {source}",
    airFromBy: "Jakość powietrza: {source} za pośrednictwem {by}, {licence}",
    adapted: "Adaptacja: SkyLuma",
    credits: {
      openmeteo: "Dane pogodowe: Open-Meteo.com",
      openweather: "Dane pogodowe: OpenWeather",
      other: "Dane pogodowe za pośrednictwem SkyLuma",
    },
  },
  ro: {
    tooCold: "A fost prea frig",
    lastTooCold: "Ultima dată a fost prea frig",
    chooseSensor: "Alege un senzor",
    checkSensors: "Verifică senzorii de interior",
    more: "Istoric și detalii",
    needSensor: "Cu un senzor de interior pentru PM2.5 sau pentru temperatură și umiditate, SkyLuma îți poate spune când au nevoie de aerisire camerele tale.",
    outlook: "Prognoză numai pentru aerul de afară. Recomandarea de mai sus ține cont și de camerele tale.",
    outdoorsNow: "Condiții exterioare acum:",
    weighOutdoors: "Recomandarea de mai sus se bazează numai pe PM2.5, temperatură și umiditate. Ține cont și de condițiile de afară.",
    offline: "Revine de la sine când sursa de date răspunde.",
    ridingLimits: "Numai vremea: starea drumului și avertizările oficiale nu sunt cunoscute.",
    noLocation: "Nu este configurată nicio locație SkyLuma.",
    chooseLocation: "Există mai multe locații SkyLuma. Alege una în setările acestui card.",
    goneLocation: "Locația SkyLuma aleasă nu a fost găsită. Poate fi dezactivată sau eliminată. Activeaz-o din nou sau alege alta în setările acestui card.",
    waiting: "Recomandarea nu este încă disponibilă. Va apărea de la sine.",
    nothingShown: "Nimic de afișat. Activează ceva în setările acestui card sau activează entitățile acestei locații.",
    noAccess: "Contul tău de utilizator nu are acces la această locație SkyLuma.",
    noAccessAtAll: "Contul tău de utilizator nu are acces la nicio locație SkyLuma.",
    nothingNow: "Momentan nu se afișează nimic pentru această locație.",
    notYet: "Home Assistant pornește. Această pagină va fi completă după pornire.",
    nothingHere: "Nimic de afișat aici. Activează o recomandare în setările acestui tablou de bord sau activează entitățile acestei locații.",
    namelessLocation: "Locație SkyLuma",
    previewWaiting: "Previzualizarea apare după ce se încarcă locațiile tale.",
    previewNone: "Nu există nicio locație SkyLuma pentru previzualizare. Tabloul de bord afișează fiecare locație după ce este configurată.",
    previewHidden: "Toate recomandările sunt ascunse. Tabloul de bord afișează în continuare vremea și calitatea aerului pentru fiecare locație.",
    previewDisabled: "Aceste recomandări nu sunt activate în nicio locație, așa că nu există previzualizare.",
    preview: "Previzualizare: {place}",
    labels: {
      ventilation: "Aerisire",
      laundry: "Uscarea rufelor",
      riding: "Mers cu motocicleta",
      compact: "Compact",
      tiles: "Dale",
      device_id: "Locație",
      card_style: "Stilul cardului",
      current: "Vremea acum",
      daily: "Prognoză pe zile",
      hourly: "Prognoză pe ore",
      european_aqi: "AQI european",
      us_aqi: "AQI american",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "Indice UV",
      advice: "Recomandări",
      weather: "Vreme",
      air: "Calitatea aerului",
      full: "Complet",
    },
    showAdvice: "Recomandări afișate",
    oneLocation: "Locația afișată.",
    everyLocation: "Locația afișată. Lasă gol pentru a le afișa pe toate.",
    needsEntity: "Apare când această entitate este activată.",
    pm25InAdvice: "Valoarea de afară, ca dală cât timp recomandarea de aerisire nu o arată.",
    weatherAbout: "Vremea acum, cu prognoza pe zile și pe ore.",
    airAbout: "Indici de calitate a aerului, particule fine și indice UV.",
    fullAbout: "Tot tabloul de bord SkyLuma într-un singur card: recomandări, vreme și calitatea aerului.",
    cardAbout: "Când să aerisești, să usuci rufele afară și să mergi cu motocicleta, și de ce.",
    dashboardAbout: "Recomandări, vreme și calitatea aerului pentru toate locațiile tale SkyLuma.",
    noConfig: "Configurație nevalidă",
    badStyle: "card_style trebuie să fie una dintre valorile: {styles}",
    badLocation: "device_id trebuie să fie ID-ul unei locații SkyLuma",
    badSwitch: "{option} trebuie să fie true sau false",
    dataBy: "Date de la {source}, {licence}",
    weatherBy: "Date meteo de la {source}, {licence}",
    weatherProvidedBy: "Date meteo furnizate de {source}, {licence}",
    weatherByEither: "Date meteo de la {source}{licence} sau OpenWeather",
    weatherByOther: "Date meteo furnizate prin SkyLuma",
    airFrom: "Calitatea aerului de la {source}",
    airFromBy: "Calitatea aerului de la {source} prin {by}, {licence}",
    adapted: "Prelucrare de către SkyLuma",
    credits: {
      openmeteo: "Date meteo de la Open-Meteo.com",
      openweather: "Date meteo de la OpenWeather",
      other: "Date meteo furnizate prin SkyLuma",
    },
  },
  bg: {
    tooCold: "Беше твърде студено",
    lastTooCold: "Последния път беше твърде студено",
    chooseSensor: "Изберете сензор",
    checkSensors: "Проверете сензорите в помещението",
    more: "История и подробности",
    needSensor: "Със сензор за PM2.5 в помещението или със сензори за температура и влажност SkyLuma може да ви казва кога стаите ви имат нужда от проветряване.",
    outlook: "Прогнозата е само за въздуха навън. Препоръката по-горе взема предвид и стаите ви.",
    outdoorsNow: "Условия навън сега:",
    weighOutdoors: "Препоръката по-горе се основава само на PM2.5, температурата и влажността. Вземете предвид и условията навън.",
    offline: "Ще се появи отново автоматично, когато източникът на данни отговори.",
    ridingLimits: "Само за времето: състоянието на пътя и официалните предупреждения не са известни.",
    noLocation: "Не е добавено местоположение в SkyLuma.",
    chooseLocation: "Има няколко местоположения в SkyLuma. Изберете едно от настройките на тази карта.",
    goneLocation: "Избраното местоположение в SkyLuma не е намерено. Може да е деактивирано или премахнато. Активирайте го отново или изберете друго от настройките на тази карта.",
    waiting: "Препоръката още не е готова. Ще се появи автоматично.",
    nothingShown: "Няма какво да се покаже. Включете нещо в настройките на тази карта или активирайте обектите на това местоположение.",
    noAccess: "Потребителският ви профил няма достъп до това местоположение в SkyLuma.",
    noAccessAtAll: "Потребителският ви профил няма достъп до нито едно местоположение в SkyLuma.",
    nothingNow: "В момента не се показва нищо за това местоположение.",
    notYet: "Home Assistant стартира. Тази страница ще бъде пълна, когато стартирането приключи.",
    nothingHere: "Тук няма какво да се покаже. Включете препоръка в настройките на това табло или активирайте обектите на това местоположение.",
    namelessLocation: "Местоположение в SkyLuma",
    previewWaiting: "Прегледът ще се появи, когато местоположенията ви се заредят.",
    previewNone: "Няма местоположение в SkyLuma за преглед. Таблото показва всяко местоположение, след като бъде добавено.",
    previewHidden: "Всички препоръки са скрити. Таблото продължава да показва времето и качеството на въздуха за всяко местоположение.",
    previewDisabled: "Тези препоръки не са активирани за нито едно местоположение, затова няма преглед.",
    preview: "Преглед: {place}",
    labels: {
      ventilation: "Проветряване",
      laundry: "Сушене на пране",
      riding: "Каране на мотоциклет",
      compact: "Компактен",
      tiles: "Плочки",
      device_id: "Местоположение",
      card_style: "Стил на картата",
      current: "Времето сега",
      daily: "Прогноза по дни",
      hourly: "Прогноза по часове",
      european_aqi: "Европейски AQI",
      us_aqi: "Американски AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV индекс",
      advice: "Препоръки",
      weather: "Време",
      air: "Качество на въздуха",
      full: "Всичко",
    },
    showAdvice: "Показвани препоръки",
    oneLocation: "Местоположението, което се показва.",
    everyLocation: "Местоположението, което се показва. Оставете празно за всички.",
    needsEntity: "Показва се, когато този обект е активиран.",
    pm25InAdvice: "Външната стойност като плочка, докато препоръката за проветряване не я показва.",
    weatherAbout: "Времето сега с прогноза по дни и по часове.",
    airAbout: "Индекси за качество на въздуха, фини прахови частици и UV индекс.",
    fullAbout: "Цялото табло на SkyLuma в една карта: препоръки, време и качество на въздуха.",
    cardAbout: "Кога да проветрявате, да сушите пране навън и да карате мотоциклет, и защо.",
    dashboardAbout: "Препоръки, време и качество на въздуха за всичките ви местоположения в SkyLuma.",
    noConfig: "Невалидна конфигурация",
    badStyle: "card_style трябва да е една от стойностите: {styles}",
    badLocation: "device_id трябва да е ID на местоположение в SkyLuma",
    badSwitch: "{option} трябва да е true или false",
    dataBy: "Данни от {source}, {licence}",
    weatherBy: "Данни за времето от {source}, {licence}",
    weatherProvidedBy: "Данни за времето от {source}, {licence}",
    weatherByEither: "Данни за времето от {source}{licence} или OpenWeather",
    weatherByOther: "Данни за времето, предоставени чрез SkyLuma",
    airFrom: "Качество на въздуха от {source}",
    airFromBy: "Качество на въздуха от {source} чрез {by}, {licence}",
    adapted: "Адаптация: SkyLuma",
    credits: {
      openmeteo: "Данни за времето от Open-Meteo.com",
      openweather: "Данни за времето от OpenWeather",
      other: "Данни за времето, предоставени чрез SkyLuma",
    },
  },
  tr: {
    tooCold: "Çok soğuktu",
    lastTooCold: "Geçen sefer çok soğuktu",
    chooseSensor: "Sensör seçin",
    checkSensors: "İç ortam sensörlerini denetleyin",
    more: "Geçmiş ve ayrıntılar",
    needSensor: "Bir iç ortam PM2.5 sensörü veya sıcaklık ve nem sensörleri olduğunda SkyLuma, odalarınızın ne zaman havalandırılması gerektiğini söyleyebilir.",
    outlook: "Yalnızca dış havanın tahmini. Yukarıdaki öneri odalarınızı da dikkate alır.",
    outdoorsNow: "Şu an dışarıda:",
    weighOutdoors: "Yukarıdaki öneri yalnızca PM2.5, sıcaklık ve neme dayanır. Dış ortam koşullarını da dikkate alın.",
    offline: "Veri kaynağı yanıt verdiğinde kendiliğinden geri gelir.",
    ridingLimits: "Yalnızca hava durumu: yolun durumu ve resmî uyarılar bilinmiyor.",
    noLocation: "Ayarlanmış bir SkyLuma konumu yok.",
    chooseLocation: "Birden fazla SkyLuma konumu var. Bu kartın ayarlarından birini seçin.",
    goneLocation: "Seçilen SkyLuma konumu bulunamadı. Devre dışı bırakılmış veya kaldırılmış olabilir. Yeniden etkinleştirin veya bu kartın ayarlarından başka bir konum seçin.",
    waiting: "Öneri henüz hazır değil. Kendiliğinden görünecek.",
    nothingShown: "Gösterilecek bir şey yok. Bu kartın ayarlarından bir öneriyi açın veya bu konumun varlıklarını etkinleştirin.",
    noAccess: "Kullanıcı hesabınızın bu SkyLuma konumuna erişimi yok.",
    noAccessAtAll: "Kullanıcı hesabınızın hiçbir SkyLuma konumuna erişimi yok.",
    nothingNow: "Bu konum için şu anda bir şey gösterilmiyor.",
    notYet: "Home Assistant başlatılıyor. Başlatma bitince bu sayfa tamamlanır.",
    nothingHere: "Burada gösterilecek bir şey yok. Bu kontrol panelinin ayarlarından bir öneriyi açın veya bu konumun varlıklarını etkinleştirin.",
    namelessLocation: "SkyLuma konumu",
    previewWaiting: "Ön izleme, konumlarınız yüklendiğinde görünür.",
    previewNone: "Ön izleme için SkyLuma konumu yok. Kontrol paneli, her konumu ayarlandıktan sonra gösterir.",
    previewHidden: "Bütün öneriler gizli. Kontrol paneli yine de her konumun hava durumunu ve hava kalitesini gösterir.",
    previewDisabled: "Bu öneriler hiçbir konumda etkin değil, bu yüzden ön izleme yok.",
    preview: "Ön izleme: {place}",
    labels: {
      ventilation: "Havalandırma",
      laundry: "Çamaşır kurutma",
      riding: "Motosiklet sürüşü",
      compact: "Kompakt",
      tiles: "Kutucuklar",
      device_id: "Konum",
      card_style: "Kart stili",
      current: "Şu anki hava",
      daily: "Günlük tahmin",
      hourly: "Saatlik tahmin",
      european_aqi: "Avrupa AQI",
      us_aqi: "ABD AQI",
      pm25: "PM2.5",
      pm10: "PM10",
      uv_index: "UV indeksi",
      advice: "Öneriler",
      weather: "Hava Durumu",
      air: "Hava Kalitesi",
      full: "Tümü",
    },
    showAdvice: "Gösterilen öneriler",
    oneLocation: "Gösterilecek konum.",
    everyLocation: "Gösterilecek konum. Hepsi için boş bırakın.",
    needsEntity: "Bu varlık etkinleştirildiğinde gösterilir.",
    pm25InAdvice: "Dış ortam değeri; havalandırma önerisi bunu göstermediğinde kutucuk olarak görünür.",
    weatherAbout: "Şu anki hava ile günlük ve saatlik tahmin.",
    airAbout: "Hava kalitesi endeksleri, ince partiküller ve UV indeksi.",
    fullAbout: "SkyLuma kontrol panelinin tamamı tek kartta: öneriler, hava durumu ve hava kalitesi.",
    cardAbout: "Havalandırmak, dışarıda çamaşır kurutmak ve motosiklet sürmek için uygun zamanlar, nedenleriyle.",
    dashboardAbout: "Bütün SkyLuma konumlarınız için öneriler, hava durumu ve hava kalitesi.",
    noConfig: "Geçersiz yapılandırma",
    badStyle: "card_style şunlardan biri olmalı: {styles}",
    badLocation: "device_id, bir SkyLuma konumunun kimliği olmalı",
    badSwitch: "{option}, true veya false olmalı",
    dataBy: "Veriler: {source}, {licence}",
    weatherBy: "Hava durumu verileri: {source}, {licence}",
    weatherProvidedBy: "Hava durumu verilerini sağlayan: {source}, {licence}",
    weatherByEither: "Hava durumu verileri: {source}{licence} veya OpenWeather",
    weatherByOther: "Hava durumu verileri SkyLuma aracılığıyla sağlanıyor",
    airFrom: "Hava kalitesi: {source}",
    airFromBy: "Hava kalitesi: {source}, {by} aracılığıyla, {licence}",
    adapted: "SkyLuma tarafından uyarlandı",
    credits: {
      openmeteo: "Hava durumu verileri: Open-Meteo.com",
      openweather: "Hava durumu verileri: OpenWeather",
      other: "Hava durumu verileri SkyLuma aracılığıyla",
    },
  },
};
let TEXT = TEXTS.en;

/**
 * Chooses the words for the language of the user, one for the whole page.
 *
 * Without `hass`, as when Home Assistant lists the cards, it is the language
 * Home Assistant gave the page.
 */
function speak(hass) {
  const code = String(hass?.language ?? globalThis.document?.documentElement?.lang ?? "").split("-")[0];
  // Norwegian is Bokmål here, as in the integration's own texts.
  const language = code === "nn" || code === "no" ? "nb" : code;
  const own = Object.hasOwn(TEXTS, language) ? TEXTS[language] : {};
  TEXT = { ...TEXTS.en, ...own, labels: { ...TEXTS.en.labels, ...own.labels } };
  return TEXT;
}

/** Puts values into the places a text has for them. */
const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, name) => values[name]);

const GREEN = "#2e9e4f";
const RED = "#db4437";
const AMBER = "#d98200";
const BLUE = "#0288d1";
const GREY = "#808080";
const UNKNOWN_LOOK = [GREY, "help"];

// Every kind of advice by its role: the name of its switch in the
// configuration, and the colour and icon of each state. A state that is not
// here, also one that is added later, gets the grey question mark.
export const ADVICE = {
  ventilation_recommendation: {
    option: "ventilation",
    looks: {
      ventilate: [GREEN, "windowOpen"],
      do_not_ventilate: [RED, "windowClosed"],
      no_action_needed: [BLUE, "checkCircle"],
      no_recommendation: [AMBER, "windowOpen"],
      insufficient_data: UNKNOWN_LOOK,
    },
  },
  laundry_drying: {
    option: "laundry",
    looks: {
      favourable: [GREEN, "shirt"],
      less_favourable: [AMBER, "shirtOutline"],
      unfavourable: [RED, "hanger"],
    },
  },
  motorcycle_riding: {
    option: "riding",
    looks: {
      favourable: [GREEN, "motorbike"],
      less_favourable: [AMBER, "motorbike"],
      unfavourable: [RED, "motorbikeOff"],
    },
  },
};
const VENTILATION = "ventilation_recommendation";
// The outdoor air alone. It stands in for the advice while no indoor sensor is
// chosen, and has an icon of its own because it is no call to open a window.
const CONDITIONS = "ventilation_conditions";
const CONDITIONS_LOOKS = {
  favourable: [GREEN, "windy"],
  less_favourable: [AMBER, "windy"],
  unfavourable: [RED, "windy"],
};

// The weather sources by the provider the ventilation advice names, and by how
// the attribution of every other entity begins, in the language of Home
// Assistant, which need not be the user's. The last one is any other provider.
// A sentence that is not here is shown as it is.
export const WEATHER_SOURCES = ["openmeteo", "openweather", "other"].map((provider) => ({
  provider,
  sentences: Object.values(TEXTS).map(({ credits }) => credits?.[provider]).filter(Boolean),
}));

export const STYLES = ["compact", "tiles"];
const DEFAULT_STYLE = "compact";

const known = (value) => value !== null && value !== undefined && value !== "";

/** The enabled entities of all SkyLuma locations. The registry may not be there yet. */
const ownEntities = (hass) =>
  Object.values(hass.entities ?? {}).filter((entry) => entry?.platform === "skyluma" && entry.device_id);

/** The devices that are SkyLuma locations. */
export function findLocations(hass) {
  return [...new Set(ownEntities(hass).map((entry) => entry.device_id))];
}

/** The entity IDs of a location by role. The role is the translation key. */
export function findRoles(hass, deviceId) {
  const roles = {};
  for (const entry of ownEntities(hass)) {
    if (entry.device_id === deviceId && entry.translation_key) roles[entry.translation_key] = entry.entity_id;
  }
  return roles;
}

const isLimited = (hass) => hass.user?.is_admin === false;
const isStarted = (hass) => hass.config?.state === "RUNNING" && Boolean(hass.states);

/**
 * Whether the user may not see an entity.
 *
 * Everybody gets the whole registry, but only the states they may read. Once
 * Home Assistant runs, every enabled entity has a state, "unavailable" at
 * least. So one without a state is late before that, and out of reach after.
 */
const isDenied = (hass, entityId) => isLimited(hass) && isStarted(hass) && !hass.states[entityId];

/** Why there is nothing: only an administrator can change it. */
const nothing = (hass, forAdmin) => (isLimited(hass) ? TEXT.nothingNow : forAdmin);

/** Whether the configuration, of a card or a dashboard, has an advice switched on. */
const isWanted = (config, role) => config[ADVICE[role].option] !== false;

/**
 * What the user calls a location.
 *
 * The integration puts its own name before that of the location, for the lists
 * of all devices. Here it is clear without it. A name given to the device is
 * shown as it is.
 */
const nameOf = (hass, deviceId) => {
  const device = hass.devices?.[deviceId];
  return device?.name_by_user || (device?.name ?? "").replace(/^SkyLuma (?=\S)/, "");
};

/**
 * The location a card is for, or why there is none.
 *
 * The only location needs no choice. A location that was chosen and is gone is
 * never replaced by another one without being asked.
 */
export function resolveLocation(hass, config) {
  const locations = findLocations(hass);
  if (config.device_id) {
    return locations.includes(config.device_id)
      ? { deviceId: config.device_id }
      : { problem: locations.length ? TEXT.goneLocation : TEXT.noLocation };
  }
  if (locations.length === 1) return { deviceId: locations[0] };
  return { problem: locations.length ? TEXT.chooseLocation : TEXT.noLocation };
}

export function checkConfig(config) {
  if (!config || typeof config !== "object") throw new Error(speak().noConfig);
  // The editor leaves an emptied field out, or empty.
  if (known(config.card_style) && !STYLES.includes(config.card_style)) {
    throw new Error(fill(speak().badStyle, { styles: STYLES.join(", ") }));
  }
  if (known(config.device_id) && typeof config.device_id !== "string") {
    throw new Error(speak().badLocation);
  }
  for (const option of [...Object.values(ADVICE).map((one) => one.option), "show_name"]) {
    if (known(config[option]) && typeof config[option] !== "boolean") {
      throw new Error(fill(speak().badSwitch, { option }));
    }
  }
}

/**
 * Indoor and outdoor PM2.5 side by side, or null.
 *
 * Both values, or, while the advice waits for data, the one there is beside
 * the integration's word for why the other cannot be used.
 */
function compareAir(hass, state) {
  const values = state.attributes;
  const sides = ["indoor_pm25", "outdoor_pm25"].map((key) => ({
    label: hass.formatEntityAttributeName(state, key),
    value: known(values[key]) ? hass.formatEntityAttributeValue(state, key) : null,
    note: known(values[key])
      ? known(values[`${key}_kind`])
        ? hass.formatEntityAttributeValue(state, `${key}_kind`)
        : ""
      : known(values[`${key}_status`])
        ? hass.formatEntityAttributeValue(state, `${key}_status`)
        : "",
  }));
  const present = sides.filter((side) => side.value !== null).length;
  return present === 2 || (present === 1 && state.state === "insufficient_data") ? sides : null;
}

/** What can be said or done about the feedback, from the Feedback sensor alone. */
function describeFeedback(hass, states) {
  const feedback = states.feedback_status;
  // The button is always available; only the sensor says if a rating counts.
  if (feedback?.state === "active" || feedback?.state === "previous") {
    if (!states.too_cold || states.too_cold.state === "unavailable") return null;
    return {
      press: states.too_cold.entity_id,
      about: feedback.attributes.recommended_at,
      text: feedback.state === "active" ? TEXT.tooCold : TEXT.lastTooCold,
    };
  }
  if (feedback?.state !== "already_rated") return null;
  const said = hass.formatEntityState(feedback);
  const { ratings, ratings_needed: needed } = feedback.attributes;
  // The rating that raises the minimum starts the count again.
  const minimum = states.min_outdoor_temperature;
  if (ratings === 0 && minimum) {
    const name = hass.formatEntityName(minimum, { type: "entity" });
    return { rated: `${said} · ${name}: ${hass.formatEntityState(minimum)}` };
  }
  return { rated: ratings ? `${said} · ${ratings}/${needed}` : said };
}

/**
 * Whether a look at the sensors helps, and which. Only an administrator can
 * change them. The integration tells one that was never chosen from one that
 * is silent, too old or gone.
 */
function describeSensors(hass, ventilation) {
  const problem = ventilation?.attributes.indoor_sensor_problem;
  if (!known(problem) || !hass.user?.is_admin) return null;
  return problem === "not_configured" ? TEXT.chooseSensor : TEXT.checkSensors;
}

/**
 * Whose data the card shows: `air` when there is any air quality, and
 * `weather` with its source, or null.
 *
 * What is shown decides, not which entities are enabled: the ventilation
 * advice holds outdoor values without an attribution. It does name the
 * provider of the weather. Where that is not told, because the entity is
 * disabled or its state is an older one, any other entity of the location that
 * credits the source is asked.
 */
function describeCredits(states, shown) {
  const has = (role) => shown.includes(role) && known(states[role].attributes.attribution);
  const outdoors = (key) =>
    shown.includes(VENTILATION) &&
    (known(states[VENTILATION].attributes[key]) || states[VENTILATION].attributes[`${key}_status`] === "stale");
  const air = outdoors("outdoor_pm25") || has("motorcycle_riding");
  if (!outdoors("outdoor_temperature") && !has("laundry_drying") && !has("motorcycle_riding")) {
    return { air, weather: null };
  }
  const provider = states[VENTILATION]?.attributes.weather_provider;
  // No weather is in use, only its age is told. An older state lacks the attribute.
  if (provider === null) return { air, weather: null };
  if (known(provider)) {
    return { air, weather: WEATHER_SOURCES.find((one) => one.provider === provider) ?? WEATHER_SOURCES.at(-1) };
  }
  const named = Object.values(states)
    .map((state) => state.attributes.attribution)
    .filter(known);
  const source = WEATHER_SOURCES.find(({ sentences }) => named.some((one) => sentences.some((begin) => one.startsWith(begin))));
  const own = ["laundry_drying", "outdoor_temperature", "motorcycle_riding"]
    .map((role) => states[role]?.attributes.attribution)
    .find(known);
  return { air, weather: source ?? (own ? { sentence: own } : { unnamed: true }) };
}

/** What an activity says about today and tomorrow. */
const describeDays = (hass, state) =>
  ["today_summary", "tomorrow_summary"]
    .filter((key) => state.state !== "unavailable" && known(state.attributes[key]))
    .map((key) => ({ label: hass.formatEntityAttributeName(state, key), text: state.attributes[key] }));

function describeAdvice(hass, role, state, looks = ADVICE[role].looks) {
  const values = state.attributes;
  const [color, icon] = looks[state.state] ?? UNKNOWN_LOOK;
  const unavailable = state.state === "unavailable";
  const days = describeDays(hass, state);
  return {
    role,
    entityId: state.entity_id,
    color,
    icon,
    unavailable,
    name: hass.formatEntityName(state, { type: "entity" }),
    // An activity without enough data is "unknown", which the integration
    // has better words for as the state of the present hour.
    said:
      state.state === "unknown" && role !== VENTILATION
        ? hass.formatEntityAttributeValue(state, "current_conditions", "unknown")
        : hass.formatEntityState(state),
    reason: unavailable ? "" : (values.summary ?? ""),
    // While now is a good time, the reason already says until when to start.
    next: state.state === "favourable" ? null : (days[0] ?? null),
    days,
    explanation: unavailable ? TEXT.offline : (values.explanation ?? ""),
    limits: role === "motorcycle_riding" ? TEXT.ridingLimits : "",
    air: role === VENTILATION && !unavailable ? compareAir(hass, state) : null,
  };
}

/**
 * The ventilation advice with the forecast of the outdoor air.
 *
 * Without an indoor sensor there never is any advice, so the outdoor air is
 * shown in its place. With one, also while it is silent, the advice stays as it
 * is and the forecast is among its details.
 *
 * The advice does not know storms, wind, rain or other pollutants. When it says
 * to ventilate and the outdoor air is not favourable, the card says both and
 * the advice loses its green. The two states decide that, no value does.
 */
function describeVentilation(hass, advice, outdoors) {
  const item = describeAdvice(hass, VENTILATION, advice);
  if (!outdoors || outdoors.state === "unavailable" || item.unavailable) return item;
  if (advice.state === "insufficient_data" && advice.attributes.indoor_sensor_problem === "not_configured") {
    return {
      ...describeAdvice(hass, CONDITIONS, outdoors, CONDITIONS_LOOKS),
      role: VENTILATION,
      outdoors: true,
      sensors: describeSensors(hass, advice),
    };
  }
  const outlook = describeDays(hass, outdoors);
  if (advice.state !== "ventilate" || !["less_favourable", "unfavourable"].includes(outdoors.state)) {
    return { ...item, outlook };
  }
  const { summary, explanation } = outdoors.attributes;
  const caution = {
    color: CONDITIONS_LOOKS[outdoors.state][0],
    text: [hass.formatEntityState(outdoors), summary].filter(known).join(" · "),
    explanation: explanation ?? "",
  };
  return { ...item, color: AMBER, outlook, caution };
}

/** Everything both styles show, or `{ problem }`. */
export function describe(hass, config) {
  speak(hass);
  if (!hass.entities || !hass.devices) return { problem: TEXT.waiting };
  const { deviceId, problem } = resolveLocation(hass, config);
  if (problem) return { problem };

  const states = {};
  const roles = findRoles(hass, deviceId);
  for (const [role, entityId] of Object.entries(roles)) {
    if (hass.states[entityId]) states[role] = hass.states[entityId];
  }
  const wanted = Object.keys(ADVICE).filter((role) => isWanted(config, role) && roles[role]);
  const shown = wanted.filter((role) => states[role]);
  // While Home Assistant starts, an entity is known before it has a state.
  if (!shown.length) {
    const denied = (role) => isDenied(hass, roles[role]);
    const advice = Object.keys(ADVICE).filter((role) => roles[role]);
    if (advice.length && advice.every(denied)) return { problem: TEXT.noAccess };
    if (!wanted.length) return { problem: nothing(hass, TEXT.nothingShown) };
    // What is switched off here may be just what the user can see.
    return { problem: wanted.every(denied) ? TEXT.nothingNow : TEXT.waiting };
  }

  // The ready-made dashboard has the name as a heading above.
  const place = config.show_name === false ? "" : nameOf(hass, deviceId);
  const advice = shown.map((role) =>
    role === VENTILATION
      ? describeVentilation(hass, states[role], states[CONDITIONS])
      : describeAdvice(hass, role, states[role]),
  );
  if (advice.every((item) => item.unavailable)) {
    return { place, offline: { said: advice[0].said, text: TEXT.offline }, advice: [] };
  }

  const ventilation = shown.includes(VENTILATION) ? states[VENTILATION] : null;
  return {
    place,
    offline: null,
    advice,
    feedback: ventilation ? describeFeedback(hass, states) : null,
    // Without a sensor the way to choose one is among the details.
    sensors: advice.some((item) => item.outdoors) ? null : describeSensors(hass, ventilation),
    credits: { ...describeCredits(states, shown), dark: Boolean(hass.themes?.darkMode) },
  };
}

/* ---------- From the description to HTML ---------- */

const ENTITIES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const esc = (text) => String(text ?? "").replace(/[&<>"']/g, (one) => ENTITIES[one]);
const icon = (name) =>
  `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="${ICONS[name]}"/></svg>`;

/** Text in which a time or a number is not parted from the word beside it. */
const prose = (text) =>
  esc(text)
    .replace(/ (?=\d{1,2}:\d{2})/g, "\u00a0")
    .replace(/(\d) (?=°|%|[^\s·]+\/|mm\b|mph\b)/g, "$1\u00a0");
/** The same for a line made of parts: it breaks between them if it can. */
const parts = (text) =>
  String(text)
    .split(" · ")
    .map((part, at, all) => `<span class="part">${prose(part)}${at < all.length - 1 ? "\u00a0·" : ""}</span>`)
    .join(" ");

const line = (kind, text) => (text ? `<span class="${kind}">${parts(text)}</span>` : "");
const day = ({ label, text }) => `<b>${esc(label)}<span class="sr">: </span></b><span>${parts(text)}</span>`;

const renderPlace = ({ place }) => (place ? `<div class="place">${esc(place)}</div>` : "");

/** What speaks against the advice outdoors, also while the details are closed. */
const renderCaution = (caution) =>
  caution
    ? `<span class="caution" style="--tone:${caution.color}">${icon("alert")}<span><b>${TEXT.outdoorsNow} </b>${parts(caution.text)}</span></span> `
    : "";

/** The part that opens and closes, the same in both styles. */
function renderHead(item, open) {
  const main = item.role === VENTILATION;
  const title = main
    ? `${item.outdoors ? `<span class="what">${esc(item.name)}<span class="sr">: </span></span>` : ""}<span class="title">${esc(item.said)}</span>`
    : `<span class="title"><span>${esc(item.name)}<span class="sr">: </span></span><span class="state">${esc(item.said)}</span></span>`;
  return `<button type="button" class="head" data-key="${item.role}" data-toggle="${item.role}"
      aria-expanded="${open}" aria-controls="more-${item.role}">
    <span class="round">${icon(item.icon)}</span>
    <span class="text">${title} ${renderCaution(item.caution)}${line("reason", item.reason)}
      ${item.next ? `<span class="when">${day(item.next)}</span>` : ""}</span>
    <span class="chevron">${icon("chevron")}</span>
  </button>`;
}

const renderSensors = (text) =>
  `<button type="button" class="action" data-key="sensors" data-go="/config/integrations/integration/skyluma">${icon("cog")}${esc(text)}</button>`;

const renderDays = (days) => (days.length ? `<ul>${days.map((one) => `<li>${day(one)}</li>`).join("")}</ul>` : "");

function renderMore(item, open) {
  const days = renderDays(item.days);
  return `<div class="more" id="more-${item.role}" ${open ? "" : "hidden"}>
    ${item.explanation ? `<p>${prose(item.explanation)}</p>` : ""}${days}
    ${item.limits ? `<p>${esc(item.limits)}</p>` : ""}
    ${item.caution ? `<p>${esc(TEXT.weighOutdoors)}</p><p>${prose(item.caution.explanation)}</p>` : ""}
    ${item.outlook?.length ? `${item.caution ? "" : `<p>${esc(TEXT.outlook)}</p>`}${renderDays(item.outlook)}` : ""}
    ${item.sensors ? `<p>${esc(TEXT.needSensor)}</p>${renderSensors(item.sensors)}` : ""}
    <button type="button" class="link" data-key="info-${item.role}" data-info="${esc(item.entityId)}">${TEXT.more}</button>
  </div>`;
}

function renderAir(sides, tag) {
  if (!sides) return "";
  const cells = sides.map(
    ({ label, value, note }) => `<${tag} class="side"><div class="label">${esc(label)}</div>
      <div>${value === null ? "" : `<span class="value">${esc(value)}</span> μg/m³ `}<span class="note">${esc(note)}</span></div></${tag}>`,
  );
  return cells.join("");
}

/** A rating that still counts and the way to the sensors do not exclude each other. */
function renderActions({ feedback, sensors }, busy) {
  const rating = feedback?.press
    ? `<button type="button" class="action" data-key="rate" data-press="${esc(feedback.press)}" data-about="${esc(feedback.about)}" aria-disabled="${busy}">${icon("snowflake")}${esc(feedback.text)}</button>`
    : feedback
      ? `<div class="rated">${icon("check")}${esc(feedback.rated)}</div>`
      : "";
  return rating + (sensors ? renderSensors(sensors) : "");
}

function renderOffline({ said, text }) {
  return `<div class="main" style="--tone:${GREY}"><div class="head"><span class="round">${icon("cloudOff")}</span>
    <span class="text"><span class="title">${esc(said)}</span>${line("reason", text)}</span></div></div>`;
}

const link = (href, text) => `<a data-key="${text}" href="${href}" target="_blank" rel="noreferrer">${text}</a>`;
/** What the credits link to, by how a link is written. */
const linkSources = (link) => ({
  openMeteo: link("https://open-meteo.com/", "Open-Meteo.com"),
  licence: link("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0"),
  openWeather: link("https://openweathermap.org/", "OpenWeather"),
  odbl: link("https://opendatacommons.org/licenses/odbl/", "ODbL"),
  cams: link("https://atmosphere.copernicus.eu/", "Copernicus CAMS"),
});
const IN_HTML = linkSources(link);
const IN_MARKDOWN = linkSources((href, text) => `[${text}](${href})`);
/** OpenWeather's logo, unread because its name is beside it. */
const openWeatherLogo = (dark, attributes = "") =>
  `<img ${attributes}src="/skyluma_card/openweather-logo${dark ? "-negative" : ""}.png" width="91" height="40" alt="">`;

/** Each source with its licence, each said once: the parts of a credit in the card and beside native cards. */
function nameSources({ air, weather }, { openMeteo, licence, openWeather, odbl, cams }) {
  const provider = weather?.provider;
  if (air && provider === "openmeteo") {
    return [fill(TEXT.dataBy, { source: openMeteo, licence }), fill(TEXT.airFrom, { source: cams })];
  }
  const said = [];
  if (provider === "openmeteo") said.push(fill(TEXT.weatherBy, { source: openMeteo, licence }));
  else if (provider === "openweather") said.push(fill(TEXT.weatherProvidedBy, { source: openWeather, licence: odbl }));
  else if (weather?.unnamed) said.push(fill(TEXT.weatherByEither, { source: openMeteo, licence: air ? "" : ` (${licence})` }));
  else if (weather) said.push(esc(weather.sentence ?? TEXT.weatherByOther));
  if (air) said.push(fill(TEXT.airFromBy, { source: cams, by: openMeteo, licence }));
  return said;
}

/**
 * The credit of the card, with that the data was changed.
 *
 * OpenWeather asks for its logo as well. The name is in the line, so the logo
 * is not read aloud.
 */
function renderCredits({ dark, ...shown }) {
  const said = nameSources(shown, IN_HTML);
  if (!said.length) return "";
  const logo = shown.weather?.provider === "openweather" ? openWeatherLogo(dark, 'class="logo" ') : "";
  return `<div class="credits">${logo}${said.map((one) => `<span class="part">${one}\u00a0·</span>`).join(" ")} <span class="part">${TEXT.adapted}</span></div>`;
}

/** The two styles differ in how the same parts are put together, not in the parts. */
const LAYOUTS = {
  compact(view, open, busy) {
    const parts = view.advice.map((item) => {
      const main = item.role === VENTILATION;
      const air = item.air ? `<div class="air">${renderAir(item.air, "div")}</div>` : "";
      return `<div class="${main ? "main" : "row"}" style="--tone:${item.color}">
        ${renderHead(item, open.has(item.role))}${air}${renderMore(item, open.has(item.role))}${main ? renderActions(view, busy) : ""}</div>`;
    });
    return `<ha-card>${renderPlace(view)}
      ${view.offline ? renderOffline(view.offline) : parts.join("")}${renderCredits(view.credits ?? {})}</ha-card>`;
  },

  tiles(view, open, busy) {
    const parts = view.advice.map((item) => {
      const main = item.role === VENTILATION;
      const air = item.air ? `<div class="air">${renderAir(item.air, "ha-card")}</div>` : "";
      return `<ha-card class="${main ? "main" : "row"}" style="--tone:${item.color}">
        ${renderHead(item, open.has(item.role))}${renderMore(item, open.has(item.role))}${main ? renderActions(view, busy) : ""}</ha-card>${air}`;
    });
    return `${renderPlace(view)}
      <div class="grid">${view.offline ? `<ha-card class="wide">${renderOffline(view.offline)}</ha-card>` : parts.join("")}</div>
      ${renderCredits(view.credits ?? {})}`;
  },
};

export function render(view, style, open = new Set(), busy = false) {
  if (view.problem) return `<ha-card><p class="problem">${esc(view.problem)}</p></ha-card>`;
  return LAYOUTS[style](view, open, busy);
}

// Tones are mixed with the theme's own text and card colours, so they get
// darker on a light theme and lighter on a dark one.
const CSS = `
  :host { display: block; container-type: inline-size; color: var(--primary-text-color); }
  * { box-sizing: border-box; }
  ha-card { overflow: hidden; }
  [hidden] { display: none !important; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  button { font: inherit; color: inherit; background: none; border: 0; margin: 0; padding: 0; text-align: start; cursor: pointer; -webkit-tap-highlight-color: transparent; }
  :focus-visible { outline: 2px solid var(--primary-text-color); outline-offset: -3px; border-radius: 12px; }
  svg { display: block; width: 24px; height: 24px; flex: none; }
  p { margin: 0; }
  .problem { padding: 16px; line-height: 1.4; }

  .head { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 56px; }
  .round { flex: none; display: grid; place-items: center; width: 40px; height: 40px; border-radius: 50%;
    color: color-mix(in srgb, var(--tone) 78%, var(--primary-text-color)); background: color-mix(in srgb, var(--tone) 16%, transparent); }
  .main .round { width: 48px; height: 48px; color: #fff; background: color-mix(in srgb, var(--tone) 88%, #000); }
  .main .round svg { width: 28px; height: 28px; }
  .text { flex: 1; min-width: 0; overflow-wrap: anywhere; text-wrap: pretty; }
  .title { display: flex; flex-wrap: wrap; justify-content: space-between; column-gap: 12px; font-size: 15px; line-height: 1.45; font-weight: 500; }
  .what { display: block; font-size: 14px; line-height: 1.45; }
  .main .title { font-size: 22px; line-height: 1.25; font-weight: 600; }
  .state { display: inline-flex; align-items: center; gap: 6px; font-weight: 400; font-size: 14px; }
  .state::before { content: ""; flex: none; width: 9px; height: 9px; border-radius: 50%; background: color-mix(in srgb, var(--tone) 78%, var(--primary-text-color)); }
  .reason, .when { display: block; font-size: 14px; line-height: 1.45; color: var(--secondary-text-color); }
  .main .reason { font-size: 15px; margin-top: 2px; color: var(--primary-text-color); }
  .caution { display: flex; gap: 8px; margin: 6px 0; padding: 6px 10px; border-radius: 8px; font-size: 14px; line-height: 1.45;
    background: color-mix(in srgb, var(--tone) 18%, var(--ha-card-background, var(--card-background-color, #fff))); }
  .caution svg { width: 20px; height: 20px; color: color-mix(in srgb, var(--tone) 78%, var(--primary-text-color)); }
  .caution b { font-weight: 600; }
  .part { display: inline-block; max-width: 100%; }
  .when b { margin-inline-end: 8px; }
  .when .part { display: inline; }
  .more ul { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 4px 12px; }
  .more li { display: grid; grid-template-columns: subgrid; grid-column: 1 / -1; }
  /* Opened, both days are below. */
  [aria-expanded="true"] .when { display: none; }
  .when b, .more b { font-weight: 500; color: var(--primary-text-color); }
  .chevron { color: var(--secondary-text-color); transition: transform 0.15s; }
  [aria-expanded="true"] .chevron { transform: rotate(180deg); }
  @media (prefers-reduced-motion: reduce) { .chevron { transition: none; } }

  .air { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(96px, 100%), 1fr)); gap: 8px; }
  .side { min-width: 0; padding: 8px 12px; overflow-wrap: anywhere; font-size: 14px; line-height: 1.4; }
  .label, .note { color: var(--secondary-text-color); }
  .value { font-size: 20px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .label, .side .note { font-size: 13px; }

  .more { font-size: 14px; line-height: 1.5; overflow-wrap: anywhere; }
  .more p + p, .more ul, .more ul + p { margin: 8px 0 0; }
  .more ul { padding: 0; list-style: none; }
  .link { min-height: 44px; font-weight: 500; text-decoration: underline; text-underline-offset: 3px; }
  .action { display: flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 8px 16px; border-radius: 22px;
    font-size: 15px; font-weight: 500; line-height: 1.3; background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid color-mix(in srgb, var(--primary-text-color) 55%, transparent); }
  .action:focus-visible { border-radius: 22px; }
  .action:hover { background: color-mix(in srgb, var(--primary-text-color) 6%, var(--ha-card-background, var(--card-background-color, #fff))); }
  .action[aria-disabled="true"] { opacity: 0.6; cursor: progress; }
  .main .action + .action { margin-top: -6px; }
  .action svg, .rated svg { width: 20px; height: 20px; }
  .rated { display: flex; align-items: center; gap: 8px; font-size: 14px; line-height: 1.4; }
  .credits { font-size: 12px; line-height: 1.4; color: var(--secondary-text-color); }
  .credits .logo { display: block; margin-bottom: 6px; }
  .credits a { color: inherit; white-space: nowrap; }

  .place { overflow-wrap: anywhere; }
  .compact .place { padding: 12px 16px 0; font-size: 14px; color: var(--secondary-text-color); }
  .compact .main { display: flow-root; margin: 12px; border-radius: 14px;
    background: color-mix(in srgb, var(--tone) 13%, var(--ha-card-background, var(--card-background-color, #fff))); }
  .compact .main .head { padding: 14px; }
  .compact .air { margin: 0 14px 14px; }
  .compact .side { border-radius: 10px; background: var(--ha-card-background, var(--card-background-color, #fff)); }
  .compact .row { margin: 0 12px; border-top: 1px solid var(--divider-color); }
  .compact .main + .row, .compact .place + .row, .compact .row:first-child { border-top: 0; }
  .compact .row .head { padding: 10px 4px; }
  .compact .more { padding: 0 14px 10px; }
  .compact .row .more { padding: 0 4px 8px; }
  .compact .action, .tiles .action { width: calc(100% - 28px); margin: 0 14px 14px; }
  .compact .more .action, .tiles .more .action { width: 100%; margin: 10px 0 0; }
  .compact .rated, .tiles .rated { margin: 0 14px 14px; }
  .compact .credits { padding: 10px 16px 14px; }

  .tiles .place { padding: 0 4px 8px; font-size: 16px; font-weight: 500; }
  .tiles .grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; align-items: start; }
  .tiles .head { padding: 10px 12px; }
  .tiles .main .head { padding: 14px; }
  .tiles .more { padding: 0 14px 8px; }
  .tiles .credits { padding: 8px 4px 0; }
  /* Large text on a small screen: the words get the whole width. */
  @container (max-width: 271px) {
    .head { flex-wrap: wrap; justify-content: space-between; }
    .text { flex-basis: 100%; order: 1; }
    .main .title { font-size: 19px; }
    .more ul, .more li { display: block; }
  }
  @container (min-width: 520px) {
    .tiles .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .tiles .grid > .main, .tiles .grid > .air, .tiles .grid > .wide, .tiles .grid > .row:only-child { grid-column: 1 / -1; }
  }
`;

/* ---------- The whole page: as a dashboard, a view or one card ---------- */

const DASHBOARD = "skyluma";
// What can be hidden beside the advice, by its name in the configuration.
const WEATHER = ["current", "daily", "hourly"];
// Shown if they are enabled, and PM2.5 only while the ventilation advice does not show it.
const AIR = { european_aqi: "european_aqi", us_aqi: "us_aqi", outdoor_pm25: "pm25", outdoor_pm10: "pm10", uv_index: "uv_index" };
const AIR_ROLES = Object.keys(AIR);
/** What each group of the page has, by the names of the switches. */
export const GROUPS = {
  advice: Object.values(ADVICE).map(({ option }) => option),
  weather: WEATHER,
  air: Object.values(AIR),
};
// The UV index begins with its category, because its unit repeats the name and
// large text would cut the category off.
const TILE_CONTENT = { european_aqi: ["state", "category"], us_aqi: ["state", "category"], uv_index: ["category", "state"] };
const THREE_COLUMNS = { condition: "view_columns", min: 3 };
const FEWER_COLUMNS = { condition: "view_columns", max: 2 };

const hasDetail = (config, option) => config[option] !== false;

function checkPage(config) {
  checkConfig(config);
  for (const option of [...GROUPS.weather, ...GROUPS.air]) {
    if (known(config[option]) && typeof config[option] !== "boolean") {
      throw new Error(fill(speak().badSwitch, { option }));
    }
  }
}

const grid = (cards) => ({ type: "grid", cards });
const note = (content) => ({ type: "markdown", content });

/** The first location that was set up comes first; a new name moves nothing. */
function inOrder(hass, locations) {
  const since = (deviceId) => hass.devices?.[deviceId]?.created_at ?? Number.MAX_VALUE;
  return [...locations].sort((one, other) => since(one) - since(other));
}

/** The card of a location below a heading, with the settings of the page. */
function adviceCard(deviceId, config) {
  const hidden = Object.keys(ADVICE).filter((role) => !isWanted(config, role));
  return {
    type: "custom:skyluma-card",
    device_id: deviceId,
    card_style: config.card_style || DEFAULT_STYLE,
    show_name: false,
    ...Object.fromEntries(hidden.map((role) => [ADVICE[role].option, false])),
  };
}

/**
 * The credit for native cards whose source the SkyLuma card does not name
 * because it does not show the advice that holds it.
 *
 * It reads like the one in the card. Which sources it names, and whether the data
 * was changed on the way, follows from the `attribution` of the entities. The
 * weather's begins with the provider and goes on with that of the UV index, which
 * the weather card does not show.
 *
 * `weather` and `air` are the entities that show it, of which the first with a value is
 * asked, and `unless` the advice that may name it, as describeCredits() does:
 * ventilation while it has a value from it, the others while they have an
 * attribution. The weather counts as shown until it is unavailable, because its
 * card has values also while the condition is unknown. One that is missing must
 * be `none`: Home Assistant renders strictly, and an undefined one would take
 * the whole text with it. Without anything to credit it is empty, and
 * `text_only` leaves no box around that.
 * `show_empty: false` must not be used: it takes the empty card off the page,
 * where it no longer follows its template, so the credit would never return.
 *
 * Each provider asks for a link and its licence, OpenWeather for its logo too.
 */
function creditCard({ weather, air }, dark) {
  const ask = (source) => {
    if (!source) return "none";
    const { entities, unless = [], shown = "select('has_value')" } = source;
    const ids = entities.map((id) => `'${id}'`).join(", ");
    const credit = `[${ids}] | ${shown} | map('state_attr', 'attribution') | list | first | default(none)`;
    const silent = unless.map(({ entity, key }) =>
      key
        ? `state_attr('${entity}', '${key}') is none and state_attr('${entity}', '${key}_status') != 'stale'`
        : `state_attr('${entity}', 'attribution') is none`,
    );
    return silent.length ? `((${credit}) if ${silent.join(" and ")} else none)` : `(${credit})`;
  };
  // Every answer is written here, and the template only chooses one.
  const texts = {};
  for (const provider of ["", ...(weather ? WEATHER_SOURCES.map((one) => one.provider) : [])]) {
    for (const withAir of air ? ["", " air"] : [""]) {
      const said = nameSources({ air: Boolean(withAir), weather: provider ? { provider } : null }, IN_MARKDOWN);
      texts[provider + withAir] = said.join("\u00a0· ");
    }
  }
  const content =
    `{% set weather = ${ask(weather)} or '' %}{% set air = ${ask(air)} or '' %}` +
    "{% set source = weather.split('. ') | first %}" +
    "{% set provider = 'openmeteo' if 'Open-Meteo' in source else 'openweather' if 'OpenWeather' in source else 'other' if source else '' %}" +
    `{% set texts = ${JSON.stringify(texts)} %}{{ texts[provider ~ (' air' if air else '')] }}` +
    `{% if 'SkyLuma' in weather ~ air %}\u00a0· ${TEXT.adapted}{% endif %}` +
    (weather ? `{% if provider == 'openweather' %}\n\n${openWeatherLogo(dark)}{% endif %}` : "");
  return { ...note(content), text_only: true };
}

// The locations this page showed when Home Assistant last ran, so the user may see them.
const permitted = new Set();

/**
 * Whether a location can be named to the user.
 *
 * Until Home Assistant runs, one without any state may be late or out of
 * reach. Until then it is without its name and without native cards, which
 * would name it as well. The dashboard is written anew as soon as it runs.
 */
const isUncertain = (hass, deviceId) =>
  isLimited(hass) &&
  !isStarted(hass) &&
  !permitted.has(deviceId) &&
  !ownEntities(hass).some((entry) => entry.device_id === deviceId && hass.states?.[entry.entity_id]);

/** Such a location: its card, which has the name and the advice once they come. */
function buildUncertain(hass, deviceId, config) {
  const roles = findRoles(hass, deviceId);
  const { show_name: _, ...card } = adviceCard(deviceId, config);
  return grid([Object.keys(ADVICE).some((role) => roles[role] && isWanted(config, role)) ? card : note(TEXT.notYet)]);
}

const isDark = (hass) => Boolean(hass.themes?.darkMode);

/**
 * Whether the credit beside a weather card shows OpenWeather's logo now, by the
 * same conditions as the template of creditCard().
 */
export function showsLogo(hass, { weather, unless }) {
  const state = hass.states?.[weather];
  if (!state || state.state === "unavailable" || !state.attributes?.attribution?.includes("OpenWeather")) return false;
  return unless.every(({ entity, key }) => {
    const values = hass.states[entity]?.attributes ?? {};
    return (values[key] ?? null) === null && values[`${key}_status`] !== "stale";
  });
}

/** Whether the ventilation advice shows outdoor PM2.5 now, beside that indoors. */
function showsOutdoorAir(hass, roles) {
  const advice = hass.states?.[roles[VENTILATION]];
  return Boolean(advice && describeVentilation(hass, advice, hass.states[roles[CONDITIONS]]).air);
}

/**
 * The same as a condition of Home Assistant, for what is shown only while the
 * advice does not have outdoor PM2.5. It follows compareAir() and, where the
 * outdoor air is shown in place of the advice, describeVentilation().
 */
function whileNotInAdvice(roles) {
  const has = (key) => `state_attr(advice, '${key}') is not none`;
  const replaced = roles[CONDITIONS]
    ? ` and not (state_attr(advice, 'indoor_sensor_problem') == 'not_configured' and not is_state('${roles[CONDITIONS]}', 'unavailable'))`
    : "";
  return {
    condition: "template",
    value_template:
      `{% set advice = '${roles[VENTILATION]}' %}` +
      `{% set indoor = ${has("indoor_pm25")} %}{% set outdoor = ${has("outdoor_pm25")} %}` +
      `{{ not ((indoor and outdoor) or (is_state(advice, 'insufficient_data') and (indoor or outdoor)${replaced})) }}`,
  };
}

/** The sections of one location: the advice, then the weather and the air. */
function buildLocation(hass, deviceId, config, page) {
  const own = ownEntities(hass).filter((entry) => entry.device_id === deviceId);
  const seen = own.filter((entry) => !isDenied(hass, entry.entity_id));
  const roles = Object.fromEntries(seen.map((entry) => [entry.translation_key, entry.entity_id]));
  const [now, days, hours] = WEATHER.map((option) => hasDetail(config, option));
  // The weather entity has the name of the location and so no translation key.
  const weather =
    now || days || hours ? seen.find((entry) => entry.entity_id.startsWith("weather."))?.entity_id : undefined;
  const shows = (role) => Boolean(roles[role]) && isWanted(config, role);
  // PM2.5 is there once: in the ventilation advice while that compares it with
  // indoors, or else as a tile. A card is drawn again with every new value and
  // leaves the tile out. A dashboard is not, so there the tile has a condition.
  const canBeInAdvice = (role) => role === "outdoor_pm25" && shows(VENTILATION);
  const air = AIR_ROLES.filter(
    (role) =>
      roles[role] && hasDetail(config, AIR[role]) && !(canBeInAdvice(role) && page.inCard && showsOutdoorAir(hass, roles)),
  );
  const hasCondition = (role) => canBeInAdvice(role) && !page.inCard;

  // As high as its content: the fixed height cuts large text off, and leaves a
  // gap while there is no weather.
  const forecast = {
    type: "weather-forecast",
    entity: weather,
    name: nameOf(hass, deviceId) || TEXT.namelessLocation,
    show_forecast: true,
    grid_options: { rows: "auto" },
  };
  const weatherCards = [];
  if (weather && (now || days)) {
    weatherCards.push({ ...forecast, show_current: now, show_forecast: days, forecast_type: "daily" });
  }
  if (weather && hours) {
    weatherCards.push({
      ...forecast,
      show_current: false,
      forecast_type: "hourly",
      // One card is enough to say that there is no weather.
      ...(weatherCards.length ? { visibility: [{ condition: "state", entity: weather, state_not: "unavailable" }] } : {}),
    });
  }
  const airCards = air.map((role) => ({
    type: "tile",
    entity: roles[role],
    name: { type: "entity" },
    state_content: TILE_CONTENT[role] ?? "state",
    grid_options: { columns: 12 },
    ...(hasCondition(role) ? { visibility: [whileNotInAdvice(roles)] } : {}),
  }));

  const ventilation = (key) => (shows(VENTILATION) ? [{ entity: roles[VENTILATION], key }] : []);
  const riding = shows("motorcycle_riding") ? roles.motorcycle_riding : null;
  const sources = {};
  // Laundry and riding are without an attribution only while there is no weather.
  if (weather && !shows("laundry_drying") && !riding) {
    const unless = ventilation("outdoor_temperature");
    sources.weather = { entities: [weather], unless, shown: "reject('is_state', 'unavailable')" };
    page.credited.push({ weather, unless });
  }
  // Riding needs the weather too, and without it names no source of the air either.
  if (air.length) {
    const unless = [...ventilation("outdoor_pm25"), ...(riding ? [{ entity: riding }] : [])];
    sources.air = { entities: air.map((role) => roles[role]), unless };
  }
  if (sources.weather || sources.air) {
    (air.length ? airCards : weatherCards).push({
      ...creditCard(sources, page.dark),
      // With a result riding has an attribution, so there is nothing to ask.
      ...(riding ? { visibility: [{ condition: "state", entity: riding, state: ["unknown", "unavailable"] }] } : {}),
    });
  }

  const sections = Object.keys(ADVICE).some(shows) ? [[adviceCard(deviceId, config)]] : [];
  // A tile that comes and goes gets no column for itself alone.
  const hasColumn = !air.every(hasCondition);
  if (weather && hasColumn) {
    // The air has a column of its own where there are three, or else it
    // follows the weather, so that no column stays half empty.
    sections.push([...weatherCards, ...airCards.map((card) => ({ ...card, visibility: [...(card.visibility ?? []), FEWER_COLUMNS] }))]);
    return [...sections.map(grid), { ...grid(airCards), visibility: [THREE_COLUMNS] }];
  }
  if (weather || air.length) sections.push([...weatherCards, ...airCards]);
  if (!sections.length) {
    // Out of reach is a location of which the user may see nothing that can be shown.
    const showable = own.filter(
      ({ entity_id: id, translation_key: role }) =>
        id.startsWith("weather.") || AIR_ROLES.includes(role) || Object.hasOwn(ADVICE, role ?? ""),
    );
    if ((showable.length ? showable : own).some((entry) => seen.includes(entry))) {
      sections.push([note(nothing(hass, page.inCard ? TEXT.nothingShown : TEXT.nothingHere))]);
    }
  }
  const grids = sections.map(grid);
  // Nor does it leave an empty section behind.
  if (!weather && air.length && !hasColumn) grids.at(-1).visibility = [whileNotInAdvice(roles)];
  return grids;
}

/**
 * The sections of every location, or of the one that was chosen, each with the
 * device they are for. From the registries and, for a user with limited
 * access, from which entities have a state.
 *
 * `page` says for which theme it is, whether it is inside a card and which
 * group is the only one there, and is told where the weather is credited.
 */
function buildLocations(hass, config, page) {
  speak(hass);
  checkPage(config);
  const chosen = config.device_id || undefined;
  const found = findLocations(hass).filter((deviceId) => !chosen || deviceId === chosen);
  // The card says that the registries are not there yet, that there is no
  // location or that the chosen one is gone.
  if (!hass.entities || !hass.devices || !found.length) {
    return [{ sections: [grid([{ type: "custom:skyluma-card", ...(chosen ? { device_id: chosen } : {}) }])] }];
  }

  const locations = inOrder(hass, found)
    .map((deviceId) =>
      isUncertain(hass, deviceId)
        ? { deviceId, uncertain: true, sections: [buildUncertain(hass, deviceId, config)] }
        : { deviceId, sections: buildLocation(hass, deviceId, config, page) },
    )
    .filter(({ sections }) => sections.length);
  if (isStarted(hass)) {
    if (!chosen) permitted.clear();
    locations.forEach(({ deviceId }) => permitted.add(deviceId));
  }
  if (!locations.length) return [{ sections: [grid([note(chosen ? TEXT.noAccess : TEXT.noAccessAtAll)])] }];
  return locations.map(({ deviceId, uncertain, sections }) => {
    // The card of the weather has the name of the location in it.
    const isNamed = page.only === "weather" && sections.some(({ cards }) => cards.some((card) => card.show_current));
    if (uncertain || isNamed || config.show_name === false) return { deviceId, sections };
    const heading = {
      ...grid([
        {
          type: "heading",
          heading: nameOf(hass, deviceId) || TEXT.namelessLocation,
          heading_style: page.only ? "subtitle" : "title",
          icon: "mdi:map-marker-outline",
        },
      ]),
      // As wide as the view, so that every location starts on a row of its own.
      column_span: 3,
      // Where one location ends and the next begins.
      ...(locations.length > 1 && !page.only ? { background: true } : {}),
    };
    return { deviceId, sections: [heading, ...sections] };
  });
}

const newPage = (hass) => ({ dark: isDark(hass), credited: [] });

/**
 * A view for all locations or the chosen one. Its title and address are those
 * of the view it is in, so they are not given here.
 */
export function buildView(hass, config, page = newPage(hass)) {
  return {
    type: "sections",
    max_columns: 3,
    sections: buildLocations(hass, config, page).flatMap(({ sections }) => sections),
  };
}

/**
 * The configuration of the whole dashboard.
 *
 * All locations are on one view. Home Assistant keeps an open view by its
 * position: with a view for each, one that is removed would leave the next
 * location in its place.
 */
export function buildDashboard(hass, config, page = newPage(hass)) {
  const { device_id: _one, show_name: _name, ...all } = config ?? {};
  return { views: [{ title: "SkyLuma", path: DASHBOARD, ...buildView(hass, config && all, page) }] };
}

/** A location to show as an example, if possible one that has any of these roles. */
function findExample(hass, roles) {
  const locations = inOrder(hass, findLocations(hass)).filter((deviceId) => !isUncertain(hass, deviceId));
  return locations.find((deviceId) => roles.some((role) => findRoles(hass, deviceId)[role])) ?? locations[0];
}

const exampleText = (hass, deviceId) => fill(TEXT.preview, { place: nameOf(hass, deviceId) || TEXT.namelessLocation });

/** Whether what has these conditions is shown: those that buildLocation() gives. */
export const isVisible = (hass, columns, { visibility = [] }) =>
  visibility.every(({ condition, min = 0, max = Infinity, entity, state, state_not: not }) => {
    if (condition === "view_columns") return columns >= min && columns <= max;
    const now = hass.states[entity]?.state ?? "unavailable";
    return state ? [state].flat().includes(now) : ![not].flat().includes(now);
  });

// As in Home Assistant's own sections, so that the card looks like the view.
const COLUMN = { least: 320, most: 500, gap: 32, count: 3 };
export const columnsIn = (width) =>
  Math.min(Math.max(Math.floor((width + COLUMN.gap) / (COLUMN.least + COLUMN.gap)), 1), COLUMN.count);

// The list of cards centres each picture beside the tallest one of its row, and
// is about 300 pixels wide. So that they begin at the same height, an example
// stays at the top, and what is long is drawn smaller. The list has room for one
// column, so the whole page leaves out what the other cards show better.
const EXAMPLE_CSS = `
  :host([example]) { align-self: flex-start; }
  .example { margin: 0 4px 8px; text-align: center; font-size: 14px; line-height: 1.4; color: var(--secondary-text-color); }
  :host([example]) .small { zoom: 0.75; }
`;
const EXAMPLE_PAGE = { hourly: false, us_aqi: false, pm10: false, uv_index: false };

const PAGE_CSS = `
  :host { display: block; }
  :host([panel]) { padding: 24px 32px; }
  :host([panel]) #page { --ha-card-border-radius: var(--restore-card-border-radius);
    --ha-card-border-width: var(--restore-card-border-width); --ha-card-box-shadow: var(--restore-card-box-shadow); }
  @media (max-width: 600px) { :host([panel]) { padding: 16px 8px; } }
  #page { display: grid; grid-template-columns: repeat(var(--columns, 1), minmax(0, 1fr)); gap: 24px ${COLUMN.gap}px; align-items: start;
    max-width: calc(var(--columns, 1) * ${COLUMN.most + COLUMN.gap}px - ${COLUMN.gap}px); margin: 0 auto; }
  #page.spread { max-width: none; }
  [hidden] { display: none; }
  section { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
  section.wide { grid-column: 1 / -1; }
  .spread section { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); align-items: start; }
  .spread .note { grid-column: 1 / -1; }
  .note { zoom: 0.88; --primary-text-color: var(--secondary-text-color); --primary-color: var(--secondary-text-color); }
  section.apart { padding: 8px; border-radius: var(--ha-section-border-radius, 16px);
    background: color-mix(in srgb, var(--ha-section-background-color, var(--secondary-background-color)) 50%, transparent); }
`;

const EDITOR_CSS = `
  :host { display: block; container-type: inline-size; color: var(--primary-text-color); }
  fieldset { border: 0; min-width: 0; margin: 0 0 16px; padding: 0; display: flex; flex-wrap: wrap; gap: 8px; }
  legend { padding: 0 0 8px; font-weight: 500; }
  label { flex: 1 1 100%; display: flex; align-items: center; gap: 12px; min-height: 48px; box-sizing: border-box; padding: 8px 16px;
    border: 1px solid var(--divider-color); border-radius: 12px; cursor: pointer; }
  label:has(:checked) { border-color: var(--primary-color); background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
  label:has(:focus-visible) { outline: 2px solid var(--primary-text-color); outline-offset: 2px; }
  #styles label { flex-basis: 120px; }
  @container (min-width: 600px) { #shown label { flex-basis: 0; } }
  input { flex: none; width: 20px; height: 20px; margin: 0; accent-color: var(--primary-color); }
  label:has([role="switch"]) { justify-content: space-between; }
  [role="switch"] { appearance: none; position: relative; width: 40px; height: 24px; border: 2px solid var(--secondary-text-color); border-radius: 12px; cursor: pointer; outline: none; }
  [role="switch"]::before { content: ""; position: absolute; inset-block: 4px; inset-inline-start: 4px; width: 12px; border-radius: 50%; background: var(--secondary-text-color); }
  [role="switch"]:checked { border-color: var(--primary-color); background: var(--primary-color); }
  [role="switch"]:checked::before { inset-inline: auto 4px; background: var(--card-background-color, #fff); }
  @media (forced-colors: active) { [role="switch"]:checked, [role="switch"]::before { background: CanvasText; } [role="switch"]:checked::before { background: Canvas; } }
  #about { margin: 0 0 8px; line-height: 1.4; color: var(--secondary-text-color); }
  #preview { max-width: 420px; margin: 0 auto; }
  [hidden] { display: none; }
`;

/* ---------- From the HTML to the page ---------- */

const ELEMENT = 1;
/** Whether an element on the page can become the next one. What a button is about is a part of what it is. */
const isSame = (shown, next) =>
  shown.nodeName === next.nodeName &&
  (next.nodeType !== ELEMENT ||
    ["class", "id", "data-key", "data-about"].every((name) => shown.getAttribute(name) === next.getAttribute(name)));

/**
 * Turns what is on the page into `next` and leaves every element that stays.
 *
 * A browser sends no click for a button that is replaced while it is held down,
 * and values can arrive at any moment.
 */
function update(shown, next) {
  let at = shown.firstChild;
  for (const wanted of [...next.childNodes]) {
    let found = at;
    // Elements that are gone are passed over, but never for the sake of a text.
    while (found && wanted.nodeType === ELEMENT && !isSame(found, wanted)) found = found.nextSibling;
    if (!found || !isSame(found, wanted)) {
      shown.insertBefore(wanted, at);
      continue;
    }
    while (at !== found) {
      const gone = at;
      at = at.nextSibling;
      gone.remove();
    }
    at = found.nextSibling;
    if (wanted.nodeType !== ELEMENT) {
      if (found.data !== wanted.data) found.data = wanted.data;
      continue;
    }
    for (const { name } of [...found.attributes]) if (!wanted.hasAttribute(name)) found.removeAttribute(name);
    for (const { name, value } of wanted.attributes) if (found.getAttribute(name) !== value) found.setAttribute(name, value);
    update(found, wanted);
  }
  while (at) {
    const gone = at;
    at = at.nextSibling;
    gone.remove();
  }
}

/** Puts these elements into `parent`, and moves none that is in its place. */
function arrange(parent, elements) {
  for (const one of [...parent.childNodes]) if (!elements.includes(one)) one.remove();
  elements.forEach((one, at) => {
    if (parent.childNodes[at] !== one) parent.insertBefore(one, parent.childNodes[at] ?? null);
  });
}

/* ---------- The elements ---------- */

// Outside a browser, as in the tests of the functions above, there is no element.
if (typeof HTMLElement !== "undefined" && !customElements.get("skyluma-card")) {
  /** Knows whether anything of SkyLuma has changed since the last look. */
  class Watching extends HTMLElement {
    _changed() {
      const { entities, devices, states, user, themes, language, config, formatEntityState } = this._hass;
      if (!this._own || this._entities !== entities) {
        this._entities = entities;
        this._own = Object.values(entities ?? {})
          .filter((entry) => entry.platform === "skyluma")
          .map((entry) => entry.entity_id);
      }
      // The formatters are new functions after a change of the language or the
      // number format, and once the translations have arrived.
      const seen = [entities, devices, user, themes, language, config?.state, formatEntityState, ...this._own.map((id) => states[id])];
      const same = this._seen?.length === seen.length && seen.every((one, at) => one === this._seen[at]);
      this._seen = seen;
      return !same;
    }
  }

  /** Whether nobody can use the card where it is, as in the list of cards to add. */
  const isOnlyLookedAt = (element) => Boolean(element.closest("[inert]"));

  const locationField = (required) => ({ name: "device_id", required, selector: { device: { integration: "skyluma" } } });
  const styleField = (labels) => ({
    name: "card_style",
    required: true,
    selector: { select: { mode: "dropdown", options: STYLES.map((value) => ({ value, label: labels[value] })) } },
  });
  const switchField = (name) => ({ name, default: true, selector: { boolean: {} } });

  class SkyLumaCard extends Watching {
    constructor() {
      super();
      this._open = new Set();
      this._busy = false;
      this.attachShadow({ mode: "open" });
      // The status line stays in place while the rest is drawn anew, because
      // only a change inside an existing one is read aloud.
      this.shadowRoot.innerHTML = `<style>${CSS}${EXAMPLE_CSS}</style><div id="view"></div><div id="said" class="sr" role="status"></div>`;
      this._view = this.shadowRoot.getElementById("view");
      this._said = this.shadowRoot.getElementById("said");
      this._view.addEventListener("click", (event) => this._clicked(event));
      this._view.addEventListener("pointerdown", (event) => {
        this._held = event.target.closest("button")?.dataset.about;
      });
      this._view.addEventListener("pointercancel", () => {
        this._held = undefined;
      });
    }

    static getConfigForm() {
      const { labels, oneLocation } = speak();
      return {
        schema: [
          locationField(true),
          styleField(labels),
          ...Object.values(ADVICE).map(({ option }) => switchField(option)),
        ],
        computeLabel: ({ name }) => labels[name],
        // Without a choice Home Assistant shows "Select a device" in place of the label.
        computeHelper: ({ name }) => (name === "device_id" ? oneLocation : undefined),
        assertConfig: checkConfig,
      };
    }

    static getStubConfig(hass) {
      const locations = findLocations(hass);
      return { ...(locations.length === 1 ? { device_id: locations[0] } : {}), card_style: DEFAULT_STYLE };
    }

    setConfig(config) {
      checkConfig(config);
      this._config = config;
      this._draw();
    }

    set hass(hass) {
      this._hass = hass;
      if (this._changed()) this._draw();
    }

    getCardSize() {
      return 6;
    }

    getGridOptions() {
      return { columns: 12, min_columns: 6 };
    }

    connectedCallback() {
      this._isExample = isOnlyLookedAt(this);
      this.toggleAttribute("example", this._isExample);
      this._draw();
    }

    /** Whether the card is on a dashboard that is being edited, or beside its settings. */
    set preview(preview) {
      if (this._isPreview === Boolean(preview)) return;
      this._isPreview = Boolean(preview);
      this._draw();
    }

    /**
     * One of several locations while none is chosen, to show what the card looks
     * like. On a dashboard in use the card asks for a location instead.
     */
    _findExample() {
      const { _hass: hass, _config: config } = this;
      if (config.device_id || !(this._isExample || this._isPreview) || findLocations(hass).length < 2) return undefined;
      return findExample(hass, Object.keys(ADVICE).filter((role) => isWanted(config, role)));
    }

    _draw() {
      if (!this._hass || !this._config) return;
      const example = this._findExample();
      const view = describe(this._hass, example ? { ...this._config, device_id: example, show_name: false } : this._config);
      const style = this._config.card_style || DEFAULT_STYLE;
      // In the list of cards there is nothing to choose yet.
      const ask = this._isExample ? "" : `. ${esc(TEXT.chooseLocation)}`;
      const about = example ? `<p class="example">${esc(exampleText(this._hass, example))}${ask}</p>` : "";
      // A rating here would be one of a location nobody chose.
      this._view.inert = Boolean(example);
      const html = `${about}<div class="small">${render(view, style, this._open, this._busy)}</div>`;
      if (this._rated && view.feedback?.rated) {
        this._rated = false;
        this._said.textContent = view.feedback.rated;
      }
      if (html === this._html && style === this._view.className) return;
      const focus = this.shadowRoot.activeElement?.dataset.key ?? this._focus;
      this._html = html;
      this._view.className = style;
      const next = document.createElement("template");
      next.innerHTML = html;
      update(this._view, next.content);
      this._focus = this.shadowRoot.activeElement ? undefined : focus;
      if (this._focus) this._restoreFocus();
    }

    /**
     * Gives the focus back when what had it was replaced, or else to the advice.
     *
     * The page stays where it is: somebody who tapped an advice and scrolled on
     * must not be taken back to it by the next value of a sensor.
     */
    async _restoreFocus() {
      // What is in a new ha-card cannot have the focus before that is drawn.
      const drawing = (this._drawing = {});
      await Promise.all([...this._view.querySelectorAll("ha-card")].map((card) => card.updateComplete));
      // Drawn again meanwhile: that drawing gives the focus back.
      if (drawing !== this._drawing) return;
      const key = this._focus;
      this._focus = undefined;
      // Something else was given the focus meanwhile.
      if (document.activeElement && document.activeElement !== document.body) return;
      const find = (key) => this._view.querySelector(`[data-key="${key}"]`);
      (find(key) ?? find(VENTILATION))?.focus({ preventScroll: true });
    }

    /** In place, so that the focus and the position on the page stay. */
    _toggle(role) {
      const open = !this._open.delete(role);
      if (open) this._open.add(role);
      this._view.querySelector(`[data-key="${role}"]`).setAttribute("aria-expanded", open);
      this._view.querySelector(`#more-${role}`).hidden = !open;
      this._html = undefined;
    }

    _clicked(event) {
      const held = this._held;
      this._held = undefined;
      const button = event.target.closest("button");
      if (!button) return;
      const { toggle, info, go, press, about } = button.dataset;
      if (toggle) {
        this._toggle(toggle);
      } else if (info) {
        this.dispatchEvent(
          new CustomEvent("hass-more-info", { bubbles: true, composed: true, detail: { entityId: info } }),
        );
      } else if (go) {
        history.pushState(null, "", go);
        window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      } else if (press) {
        // A touch clicks what is under the finger at the end, which can be about
        // another recommendation than at the beginning. A key has no detail.
        if (event.detail && held !== undefined && held !== about) return;
        this._rate(press, about);
      }
    }

    async _rate(entityId, about) {
      if (this._busy) return;
      this._busy = true;
      this._said.textContent = "";
      this._draw();
      try {
        // Whichever comes first, the answer or the new state of the sensor.
        this._rated = true;
        // Names what is rated: another recommendation can begin before this arrives.
        await this._hass.callService("skyluma", "rate_too_cold", { entity_id: entityId, recommended_at: about });
      } catch {
        // Home Assistant shows and reads out why it was refused.
        this._rated = false;
      } finally {
        this._busy = false;
        this._draw();
      }
    }
  }

  /**
   * The page of the ready-made dashboard, or one group of it, as a card for any
   * dashboard.
   *
   * It shows what the dashboard shows, with the same cards of Home Assistant,
   * in as many columns as its own width allows. A card is made once and stays
   * while it is shown, because a new one would close what was opened and
   * subscribe to its forecast again.
   */
  class PageCard extends Watching {
    /** The groups that this card has. */
    static groups = Object.keys(GROUPS);

    constructor() {
      super();
      this._cards = new Map();
      this._sections = new Map();
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `<style>${PAGE_CSS}${EXAMPLE_CSS}</style><p id="example" class="example" hidden></p><div id="page"></div>`;
      this._page = this.shadowRoot.getElementById("page");
      this._example = this.shadowRoot.getElementById("example");
      // The only group, which is spread over the whole width.
      const { groups } = this.constructor;
      this._only = groups.length === 1 ? groups[0] : undefined;
      // The tiles of the air are few, and the only ones that fit as they are.
      this._page.className = [this._only && "spread", this._only !== "air" && "small"].filter(Boolean).join(" ");
    }

    static getConfigForm() {
      const { labels, everyLocation, needsEntity, pm25InAdvice } = speak();
      // Without the advice beside it the switch needs no explanation.
      const helpers = { device_id: everyLocation, us_aqi: needsEntity, ...(this.groups.includes("advice") ? { pm25: pm25InAdvice } : {}) };
      const switches = (group) => GROUPS[group].map(switchField);
      return {
        schema: [
          locationField(false),
          ...(this.groups.length === 1
            ? switches(this.groups[0])
            : [
                styleField(labels),
                ...this.groups.map((group) => ({
                  type: "expandable",
                  name: "",
                  flatten: true,
                  title: labels[group],
                  schema: switches(group),
                })),
              ]),
        ],
        computeLabel: ({ name }) => labels[name],
        computeHelper: ({ name }) => helpers[name],
        assertConfig: checkPage,
      };
    }

    static getStubConfig(hass) {
      const locations = findLocations(hass);
      return this.groups.length === 1
        ? { ...(locations.length === 1 ? { device_id: locations[0] } : {}) }
        : { card_style: DEFAULT_STYLE };
    }

    setConfig(config) {
      checkPage(config);
      const hidden = Object.keys(GROUPS).filter((group) => !this.constructor.groups.includes(group));
      const none = hidden.flatMap((group) => GROUPS[group]).map((option) => [option, false]);
      this._config = { ...config, ...Object.fromEntries(none) };
      this._draw();
    }

    set hass(hass) {
      this._hass = hass;
      for (const { element } of this._cards.values()) element.hass = hass;
      if (this._changed()) this._draw();
    }

    /** Alone on a view of the type Panel, where Home Assistant takes the frames of cards away. */
    set layout(layout) {
      this.toggleAttribute("panel", layout === "panel");
    }

    connectedCallback() {
      this._observer ??= new ResizeObserver(([{ contentRect }]) => this._fit(contentRect.width));
      this._observer.observe(this);
      this._isExample = isOnlyLookedAt(this);
      this.toggleAttribute("example", this._isExample);
    }

    disconnectedCallback() {
      this._observer.disconnect();
    }

    getCardSize() {
      return this._only ? 6 : 18;
    }

    getGridOptions() {
      return { columns: this._only ? 12 : "full", min_columns: 6 };
    }

    _fit(width) {
      // Without a width it is not on the screen.
      if (!width) return;
      const columns = columnsIn(width);
      if (columns === this._columns) return;
      this._columns = columns;
      this._draw();
    }

    /** The configuration with, among several locations, one as an example where nobody uses the card. */
    _shown() {
      const { _hass: hass } = this;
      const config = this._isExample && !this._only ? { ...EXAMPLE_PAGE, ...this._config } : this._config;
      speak(hass);
      const example =
        this._isExample && !config.device_id && findLocations(hass).length > 1 ? findExample(hass, []) : undefined;
      this._example.hidden = !example;
      if (!example) return config;
      this._example.textContent = exampleText(hass, example);
      return { ...config, device_id: example, show_name: false };
    }

    _draw() {
      if (!this._hass || !this._config || !this._columns) return;
      if (!this._create) {
        this._loading ??= window.loadCardHelpers().then(({ createCardElement }) => {
          this._create = createCardElement;
          this._draw();
        });
        return;
      }
      const page = { ...newPage(this._hass), inCard: true, only: this._only };
      let widest = 1;
      const cards = new Map();
      const sections = new Map();
      const shown = (one) => isVisible(this._hass, this._columns, one);
      for (const { deviceId = "", sections: own } of buildLocations(this._hass, this._shown(), page)) {
        let beside = 0;
        own.forEach((section, at) => {
          const inside = section.cards.filter(shown);
          if (!inside.length || !shown(section)) return;
          const key = `${deviceId}/${at}`;
          const element = this._sections.get(key) ?? document.createElement("section");
          element.className = `${section.column_span ? "wide" : ""}${section.background ? " apart" : ""}`;
          sections.set(key, element);
          arrange(element, inside.map((card) => this._card(deviceId, card, cards)));
          if (!section.column_span) beside += 1;
        });
        widest = Math.max(widest, beside);
      }
      this._cards = cards;
      this._sections = sections;
      // No empty column where less is shown than there is room for.
      this._page.style.setProperty("--columns", Math.min(this._columns, widest));
      arrange(this._page, [...sections.values()]);
    }

    /** The element of a card, the one there is if possible. */
    _card(deviceId, { visibility: _when, grid_options: _size, ...config }, cards) {
      const key = [deviceId, config.type, config.entity, config.forecast_type].join("/");
      const settings = JSON.stringify(config);
      let card = this._cards.get(key);
      if (card && card.settings !== settings && config.type === "custom:skyluma-card" && card.element.setConfig) {
        // Keeps what is opened.
        card.element.setConfig(config);
        card.settings = settings;
      } else if (card?.settings !== settings) {
        const element = this._create(config);
        element.hass = this._hass;
        element.className = config.type === "markdown" ? "note" : "";
        // Home Assistant loads some cards late, and says when.
        element.addEventListener("ll-upgrade", (event) => {
          event.stopPropagation();
          element.hass = this._hass;
        });
        element.addEventListener("ll-rebuild", (event) => {
          event.stopPropagation();
          if (this._cards.get(key)?.element !== element) return;
          this._cards.delete(key);
          this._draw();
        });
        card = { element, settings };
      }
      cards.set(key, card);
      return card.element;
    }
  }

  class WeatherCard extends PageCard {
    static groups = ["weather"];
  }

  class AirCard extends PageCard {
    static groups = ["air"];
  }

  /** The settings of the dashboard, with the card of a real location below. */
  class SkyLumaDashboardEditor extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      const { labels, showAdvice } = speak();
      const choices = STYLES.map(
        (value) => `<label><input type="radio" name="style" id="${value}" value="${value}">${labels[value]}</label>`,
      );
      const switches = Object.values(ADVICE).map(
        ({ option }) => `<label>${labels[option]}<input type="checkbox" role="switch" id="${option}" value="${option}"></label>`,
      );
      this.shadowRoot.innerHTML = `<style>${EDITOR_CSS}</style>
        <fieldset id="styles"><legend>${labels.card_style}</legend>${choices.join("")}</fieldset>
        <fieldset id="shown"><legend>${showAdvice}</legend>${switches.join("")}</fieldset>
        <p id="about" role="status"></p><div id="preview" inert></div>`;
      this._part("styles").addEventListener("change", ({ target }) => this._choose({ card_style: target.value }));
      // Only what is switched off is stored, as in a dashboard without these settings.
      this._part("shown").addEventListener("change", ({ target }) =>
        this._choose({ [target.value]: target.checked ? undefined : false }),
      );
    }

    _part(id) {
      return this.shadowRoot.getElementById(id);
    }

    _choose(changes) {
      const config = Object.fromEntries(
        Object.entries({ ...this._config, ...changes }).filter(([, value]) => value !== undefined),
      );
      this.setConfig(config);
      this.dispatchEvent(new CustomEvent("config-changed", { bubbles: true, composed: true, detail: { config } }));
    }

    setConfig(config) {
      checkConfig(config);
      this._config = config;
      this._show();
    }

    set hass(hass) {
      this._hass = hass;
      this._show();
    }

    /** The location of the preview, or why there is none. Any will do: only the settings are chosen here. */
    _find() {
      const hass = this._hass;
      if (!hass.entities || !hass.devices) return { about: TEXT.previewWaiting };
      const locations = inOrder(hass, findLocations(hass));
      if (!locations.length) return { about: TEXT.previewNone };
      const wanted = Object.keys(ADVICE).filter((role) => isWanted(this._config, role));
      if (!wanted.length) return { about: TEXT.previewHidden };
      const location = locations.find((deviceId) => {
        const roles = findRoles(hass, deviceId);
        return wanted.some((role) => roles[role]);
      });
      if (!location) return { about: TEXT.previewDisabled };
      return { location, about: fill(TEXT.preview, { place: nameOf(hass, location) || TEXT.namelessLocation }) };
    }

    _show() {
      if (!this._hass || !this._config) return;
      this._part(this._config.card_style || DEFAULT_STYLE).checked = true;
      for (const [role, { option }] of Object.entries(ADVICE)) this._part(option).checked = isWanted(this._config, role);

      speak(this._hass);
      const { location, about } = this._find();
      // Read aloud when it changes, and only then.
      if (this._part("about").textContent !== about) this._part("about").textContent = about;
      this._part("preview").hidden = !location;
      if (!location) return;
      if (!this._card) {
        this._card = document.createElement("skyluma-card");
        this._part("preview").append(this._card);
      }
      const config = adviceCard(location, this._config);
      const settings = JSON.stringify(config);
      if (settings !== this._settings) this._card.setConfig(config);
      this._settings = settings;
      this._card.hass = this._hass;
    }
  }

  // What was generated last, by the configuration it is for.
  const generated = new WeakMap();

  /** What Home Assistant calls a strategy: it writes a view or a dashboard on every load. */
  class SkyLumaView extends HTMLElement {
    static build = buildView;

    static async generate(config, hass) {
      const page = newPage(hass);
      const written = this.build(hass, config, page);
      generated.set(config, { ...page, text: JSON.stringify(written), logoRefreshRequested: false });
      return written;
    }

    /**
     * Only when it would be another one, because drawing it anew
     * closes what was opened. The registries change for every integration.
     *
     * The logo in a credit is that of the theme. Another theme matters only
     * while a logo is shown, which can also begin later, with other weather. It
     * may have changed while the page was loading, so `before` is not asked. It is
     * said once each time: Home Assistant begins to wait again each time.
     */
    static shouldRegenerate(config, before, now) {
      // This file came later than Home Assistant waits for it: it shows an
      // error, which this replaces.
      const last = generated.get(config);
      if (!last) return true;
      const hasWrongLogo = isDark(now) !== last.dark && last.credited.some((one) => showsLogo(now, one));
      if (hasWrongLogo && !last.logoRefreshRequested) {
        last.logoRefreshRequested = true;
        return true;
      }
      if (["entities", "devices", "language"].every((one) => before[one] === now[one])) return false;
      return JSON.stringify(this.build(now, config, { dark: last.dark, credited: [] })) !== last.text;
    }
  }

  class SkyLumaDashboard extends SkyLumaView {
    static build = buildDashboard;

    // The settings are asked for before the dashboard is created.
    static configRequired = true;

    static getConfigElement() {
      return document.createElement("skyluma-dashboard-editor");
    }

    static getCreateSuggestions() {
      return { title: "SkyLuma", icon: "mdi:window-open-variant" };
    }
  }

  customElements.define("skyluma-card", SkyLumaCard);
  customElements.define("skyluma-dashboard-editor", SkyLumaDashboardEditor);
  customElements.define("skyluma-weather-card", WeatherCard);
  customElements.define("skyluma-air-quality-card", AirCard);
  customElements.define("skyluma-full-card", PageCard);
  customElements.define(`ll-strategy-dashboard-${DASHBOARD}`, SkyLumaDashboard);
  customElements.define(`ll-strategy-view-${DASHBOARD}`, SkyLumaView);
  window.customStrategies = window.customStrategies || [];
  window.customStrategies.push({
    type: DASHBOARD,
    strategyType: "dashboard",
    name: "SkyLuma",
    get description() {
      return speak().dashboardAbout;
    },
    documentationURL: "https://github.com/IoannisArmamentos/skyluma-ha/blob/main/docs/skyluma-dashboard.md",
  });
  window.customCards = window.customCards || [];
  const isWeather = (entry) => entry.entity_id.startsWith("weather.");
  const isAdvice = (entry) => Object.hasOwn(ADVICE, entry.translation_key ?? "");
  const DOCS = "https://github.com/IoannisArmamentos/skyluma-ha/blob/main/docs";
  for (const [type, label, about, documentationURL, suits, settings] of [
    ["skyluma-card", "advice", "cardAbout", `${DOCS}/card.md`, isAdvice, { card_style: DEFAULT_STYLE }],
    ["skyluma-weather-card", "weather", "weatherAbout", `${DOCS}/cards.md#weather`, isWeather, {}],
    ["skyluma-air-quality-card", "air", "airAbout", `${DOCS}/cards.md#air-quality`, (entry) => Object.hasOwn(AIR, entry.translation_key ?? ""), {}],
    ["skyluma-full-card", "full", "fullAbout", `${DOCS}/cards.md#full`, (entry) => isWeather(entry) || isAdvice(entry), { card_style: DEFAULT_STYLE }],
  ]) {
    window.customCards.push({
      type,
      // Asked for when the cards are listed, by when the page has its language.
      get name() {
        return `SkyLuma ${speak().labels[label]}`;
      },
      get description() {
        return speak()[about];
      },
      documentationURL,
      preview: true,
      getEntitySuggestion: (hass, entityId) => {
        const entry = hass.entities[entityId];
        return entry?.platform === "skyluma" && entry.device_id && suits(entry)
          ? { config: { type: `custom:${type}`, device_id: entry.device_id, ...settings } }
          : null;
      },
    });
  }
}

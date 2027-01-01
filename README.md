# SkyLuma for Home Assistant

SkyLuma turns the weather and air-quality forecast into three kinds of advice:

- **Ventilation**: when opening the windows helps, comparing the air in your room
  with the air outside.
- **Laundry drying**: whether conditions are good for drying laundry outside and when to hang it out.
- **Motorcycle riding**: whether the weather is good for a ride now or likely to improve later.

![The SkyLuma card in its two styles, Compact on the left and Tiles on the right. Both advise to ventilate briefly, because indoor PM2.5 is 38 and outdoor PM2.5 is 8 μg/m³, and rate laundry drying and motorcycle riding as favourable](docs/images/card.png)

*The SkyLuma card has two styles with the same content: Compact, on the left, is one card.
Tiles, on the right, has a card for each kind of advice.*

- **It tells you why.** Tap a recommendation to see what SkyLuma checked, which
  limits it used and which readings were missing.
- **It learns from you.** If the room felt too cold after you opened the windows,
  tap **It was too cold**. After you [rate three separate recommendations](#adaptive-feedback)
  this way, SkyLuma raises the minimum outdoor temperature by 1 °C.
- **Decisions are local.** Home Assistant runs the rules. SkyLuma never sends
  indoor readings or feedback to your forecast provider. You need no account
  or API key for Open-Meteo Direct or the default SkyLuma server.
- **You stay in control.** SkyLuma never opens a window or switches a device.

**You need** Home Assistant 2026.12 or newer. An indoor PM2.5 sensor, or a temperature
and a humidity sensor, is needed only for the [ventilation
recommendation](#ventilation). SkyLuma speaks [16 languages](docs/card.md#language):
Bulgarian, Danish, Dutch, English, Finnish, French, German, Greek, Italian, Norwegian,
Polish, Portuguese, Romanian, Spanish, Swedish and Turkish.

<!-- ha-marketplace:exclude-start -->
[![Open SkyLuma in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=IoannisArmamentos&repository=skyluma-ha&category=integration)

[Installation instructions](#installation)
<!-- ha-marketplace:exclude-end -->

> [!WARNING]
> **SkyLuma is not a smoke or fire alarm.** Do not rely on it to warn you of
> smoke, fire or gas. It gives advice from forecasts and from sensor readings
> that can be up to two hours old. Use certified alarms for your safety.

## What you get

### Ventilation

With an indoor PM2.5 (fine dust) sensor, SkyLuma suggests opening the windows briefly
when the air inside is polluted, the air outside is clean and it is neither too cold
nor too hot. With indoor temperature and humidity sensors it can also suggest it when the
[room is too humid](docs/recommendation.md#humidity) and the air outside is drier. That is
off until you turn it on. You can change the limits.

[Ventilation recommendation and feedback](docs/recommendation.md) has every state,
limit and rule.

Without an indoor sensor you still see whether the outdoor air suits ventilating, now
and over the next two days: the [ventilation conditions](docs/ventilation-conditions.md).
They cannot tell whether your rooms need it.

### Adaptive feedback

When ventilating left the room too cold, press **It was too cold**. Three ratings on separate
recommendations raise the minimum outdoor temperature by 1 °C, up to 40 °C.
You can reset it at any time.
[Feedback](docs/recommendation.md#feedback) has the rules.

![The SkyLuma card in dark mode with the reasons for ventilating open, before and after a rating. Before, the outdoor temperature must be at least 12 °C; after it, at least 13 °C, raised by feedback](docs/images/card-details.png)

*Before and after pressing **It was too cold**. This was the third rating, so the minimum
rose from 12 to 13 °C, and the explanation says why. It takes ratings on three different
recommendations; rating the same one again does not count.*

### Laundry and motorcycle riding

Both work from the forecast alone. A dry hour followed by rain is not a good time for
laundry, so SkyLuma looks at the next four hours, and at the next hour for a ride. Each
names the best times of the coming two days.

The riding advice judges the weather only. It does not know whether the road is wet or
icy, and *Favourable* never means that riding is safe.
[Laundry drying](docs/laundry.md) and [Motorcycle riding](docs/motorcycle.md) list the
limits.

### Weather and air quality

Each location is one device with 46 entities, 27 of them in use from the start: a weather
entity with hourly and daily forecasts, sensors such as PM2.5, PM10, the European
air quality index and the UV index, and the status of the data source. Pollen, further
pollutants and more can be enabled. [Entities](docs/entities.md) lists them all.

### Dashboards

![The SkyLuma dashboard with two locations, Home and Cabin. Each has the advice, the weather forecast, and tiles for the air quality and the UV index](docs/images/skyluma-dashboard.png)

SkyLuma adds nothing to your dashboards by itself. After you have [added your first
location](#configuration), load the Home Assistant page again and choose:

| You want | Do this |
| --- | --- |
| **A dashboard for SkyLuma**, in the picture | **Settings → Dashboards → Add dashboard**, then **SkyLuma** under **Community dashboards**, **Next** and **Create**. [More](docs/skyluma-dashboard.md) |
| **SkyLuma on a dashboard you have** | Edit it, choose **Add card → By card** and search for **SkyLuma**. There are [four cards](docs/cards.md): Recommendations, Weather, Air Quality, and Full with all of it. |
| **A SkyLuma tab** in a dashboard you have | Add a view of the type **Panel (single card)** with the card **SkyLuma Full**. [More](docs/cards.md#full) |
| **Only Home Assistant's own cards** | Paste the [example dashboard](docs/dashboard.md). |

The SkyLuma dashboard can also be [the one Home Assistant opens
with](docs/skyluma-dashboard.md#opening-home-assistant-with-it).

### Notifications

Three blueprints send [notifications](docs/notifications.md) to a phone with the
Home Assistant app:

| Notification | Import |
| --- | --- |
| **Ventilation recommendation**, with a **Too cold** button while the minimum temperature can still rise | [![Import the blueprint: ventilation recommendation](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fventilation_recommendation.yaml) |
| **Good times outdoors**: the good times for laundry and riding, once a day | [![Import the blueprint: good times outdoors](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fgood_times_outdoors.yaml) |
| **Bring the laundry in** before rain, snow or a storm reaches it | [![Import the blueprint: bring the laundry in](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fbring_laundry_in.yaml) |

[Notifications](docs/notifications.md) explains how to set each one up. It also
has [triggers for other values](docs/notifications.md#other-things-worth-a-notification),
such as poor air quality or high pollen levels.

<!-- ha-marketplace:exclude-start -->
## Installation

### Marketplace

Open **Settings → Marketplace**. If SkyLuma is not listed, an administrator
can use **Add from link** with
`https://github.com/IoannisArmamentos/skyluma-ha`. Choose **Integration**
if prompted. Adding a custom repository requires a GitHub connection.

Open **SkyLuma**, choose **Install** and restart Home Assistant if prompted.

### Manual

Download the source of the [latest release](https://github.com/IoannisArmamentos/skyluma-ha/releases),
copy its `custom_components/skyluma` folder into the `custom_components` folder
of your Home Assistant configuration and restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Configuration

The Marketplace may open the setup by itself after the installation.
Otherwise go to **Settings → Devices & services → Add integration** and
search for **SkyLuma**.

| Option | Description |
| --- | --- |
| Data source | Asked first: **Open-Meteo Direct** or **SkyLuma Server**. Nothing is chosen for you: see [Data source](#data-source). |
| Name | What you call the place, such as the city. Your dashboards show it. For your home or a zone it can stay empty; the name in Home Assistant is used then. |
| Location | Where to get outdoor data for. Defaults to your home location. |
| SkyLuma server | Asked only if you chose a server. Defaults to `https://skyluma.app`. Leave it unless you have another server that speaks the same API. |

The next step offers indoor sensors. All are optional: leave the fields empty
to skip them and select sensors later.

| Sensor | What it adds |
| --- | --- |
| Indoor PM2.5 | Recommends ventilation when indoor PM2.5 (fine dust) is high and the outdoor air is clean. Works without the other sensors. |
| Indoor temperature | Judges more precisely when it is too hot outside to ventilate. Gives no recommendations by itself. |
| Indoor relative humidity | Together with indoor temperature: can recommend ventilation when indoor humidity is high, with or without a PM2.5 sensor. Off unless you turn it on. |

If you select both temperature and humidity, a last step offers humidity-based
ventilation. The switch is off, and 60 % is suggested as the limit. Humidity
leads to no recommendation unless you turn it on.

- **Configure** on the integration's entry selects the indoor sensors and sets
  the limits. It can be changed at any time; the integration reloads itself.
- **Reconfigure** changes the name, the location or the data source. Entities, their
  IDs, sensors, limits and what was learned from feedback stay as they are.
- Add the integration again for a further location. Each location has its own
  entities and learns from feedback on its own.
- SkyLuma does not look up the city: that would send your place to another service.
  Locations from earlier versions keep names such as "Home" or "Location 2" until you
  [change them](docs/cards.md#location-names).
- To remove the integration, delete its entry. What was learned from feedback
  is deleted with it.

The setup ends on the page of the device. That page is for settings: your forecast and
advice are on a [dashboard](#dashboards), which you add once.

If a selected sensor is removed, disabled or replaced by another entity, a
notice under **Settings → Repairs** says what to do.

## Updating

For a Marketplace installation, use **Settings → Updates**. For a manual
installation, replace the `custom_components/skyluma` folder with the one from
the new release. Restart Home Assistant and reload the dashboard.
Your settings, learned values and existing entity IDs are preserved.

**Upgrading from 0.5.0 or older?** For translated notification titles and buttons,
[re-import the SkyLuma blueprints you use](docs/notifications.md#in-your-language).
Existing automations keep working. If your templates match English words in
summaries or explanations, switch to entity states instead. Restart Home
Assistant after changing its system language.

## Data source

- **Open-Meteo Direct.** Home Assistant requests weather and air quality directly
  from Open-Meteo, which receives your IP address and rounded location.
  The free API is for non-commercial use under [Open-Meteo's terms](https://open-meteo.com/en/terms).
- **SkyLuma Server.** The server you choose receives your IP address and rounded
  location. The default server, `skyluma.app`, uses Cloudflare, which also sees
  both. Weather comes from Open-Meteo or OpenWeather, depending on the server.
  Air quality comes from Open-Meteo. The default server is a shared service
  with no guarantee of availability.

The rules are the same with both. SkyLuma never changes the source on its own. It asks for the
weather every 30 minutes and for the air quality every hour. During an outage
the last answer stays in use, the air quality for two hours and the weather for six.
[Data source](docs/data-source.md) has the details, with the addresses Home Assistant
must be able to reach.

## Privacy

- **Sent to the data source:** the location you configured, rounded to two decimals (about
  1 km). As with any web request, it also sees your IP address.
- **Indoor readings and feedback** stay out of forecast requests. SkyLuma runs
  its rules in Home Assistant and stores the learned temperature there.
- **Optional phone notifications** can include an indoor reading and a location
  name. See [how phone notifications are delivered](docs/notifications.md#notification-privacy).
- **No telemetry or analytics.** SkyLuma only contacts your chosen source for forecast data.
- **Diagnostics.** In the file you download, SkyLuma hides your location but includes
  indoor readings, timestamps and feedback. Home Assistant adds details of its own, such as
  your time zone and a list of your custom integrations. Review the file before sharing it.

See [what the integration sends](docs/data-source.md#what-is-sent-and-to-whom)
and [what the diagnostics file contains](docs/data-source.md#the-diagnostics-download).

## Limitations

- **Outdoor values are model output, not measurements.** They are forecasts
  and estimates for an area of several kilometres, not readings at your
  address. A street, a neighbour's chimney or a valley can differ. Only your
  own indoor sensor is a physical measurement; each outdoor sensor says in its
  `data_kind` attribute whether it shows a `forecast` or an `estimate`.
- **Pollen** is available only inside the area of the European CAMS model.
  Elsewhere the pollen sensors stay *Unknown*.
- **The ventilation recommendation looks at PM2.5, temperature and, if you
  set a limit, humidity.** Wind, rain, CO₂, noise and security are not
  considered. The SkyLuma card adds a warning when storms, wind, rain or other
  pollutants speak against it. It does not detect or prevent mould.
- **The ventilation conditions judge the outdoor air only.** Whether a room needs
  ventilating takes an indoor sensor.
- **Laundry drying uses fixed rules of thumb.** Its limits cannot be changed,
  and it does not consider pollen.
- **Motorcycle riding judges the weather at one place.** Road conditions,
  traffic, the weather along a route and official warnings are not known to it.
- **Only "too cold" is learned**, and it only raises the minimum temperature.
- **With an older self-hosted SkyLuma server a shower can show one hour late**
  in the weather condition; the rain amounts and probabilities are in the right
  hour. `skyluma.app` and Open-Meteo Direct are not affected.
- **No official weather warnings.** Home Assistant has its own integrations
  for them, such as [MeteoAlarm](https://www.home-assistant.io/integrations/meteoalarm/).
- **Sixteen languages**, and English for any other ([list](docs/card.md#language)). The
  translations have not all been checked by native speakers; corrections are welcome. States,
  attribute labels and the card's own words follow your profile; entity names,
  explanations and short summaries follow the language of Home Assistant
  itself. Home Assistant cannot translate the form of a blueprint,
  so those are in English.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| The recommendation reads *Insufficient data* | Its `reasons` attribute names the missing value. Check outdoor PM2.5 and temperature. If you selected an indoor PM2.5 sensor, check its latest reading. Otherwise check the [humidity limit and required readings](docs/recommendation.md#humidity). An indoor sensor that sends only changes can stay silent for more than two hours, for example at night in steady, clean air; see [Sensors that report rarely](docs/recommendation.md#sensors-that-report-rarely). |
| The summary often says *Humidity not checked* | Home Assistant has received no report from the humidity or temperature sensor for two hours. The advice returns with its next report; see [Sensors that report rarely](docs/recommendation.md#sensors-that-report-rarely). |
| Setup says the source cannot be checked | The form gives the time when the same source and location can be tried again. Check that Home Assistant can reach the source you chose. |
| Entities are *Unavailable* | Look at **Service status** and the two connection sensors; `retry_at` tells when the source is asked next. See [Is the data source being reached?](docs/entities.md#is-the-data-source-being-reached) |
| A sensor is *Unknown* | The forecast has no value for it at this place. Its `value_status` attribute says why. |
| **Too cold** answers with a message | The **Feedback** sensor says what can be rated at the moment. |
| SkyLuma is not among the cards or dashboards, or its card reads *Configuration error* | Load the page again after adding the first location. After installing or updating SkyLuma, restart Home Assistant first. |
| After a restart or an update of Home Assistant, SkyLuma shows an error instead of its cards | Load the page again once Home Assistant has started. See [why this happens](docs/skyluma-dashboard.md#after-a-restart-or-an-update-of-home-assistant). |
| After the setup there is only a page with a long list of entities | That is the device page. Add a [dashboard or a card](#dashboards). |
| A heading reads *Home* or *Location 2* | Give the location a [name of its own](docs/cards.md#location-names). |
| The Marketplace shows no icon for SkyLuma | Home Assistant loads these icons from its own server and remembers for a while that one was missing. The icon appears by itself, at the latest after you install SkyLuma and restart. |
| The example dashboard shows "Entity not found" | The view uses the entity IDs of a location named "Home". See [Entity IDs](docs/dashboard.md#entity-ids). |

For a bug report, [open an issue](https://github.com/IoannisArmamentos/skyluma-ha/issues/new/choose).
For a security problem, follow the [security policy](SECURITY.md) instead.
The diagnostics download from the integration's entry helps, but attaching
it is optional: issues are public, and the file contains indoor readings and
feedback data (see [Privacy](#privacy)), so review it first.

## Attribution

- Weather: [Open-Meteo](https://open-meteo.com/), licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Weather from a SkyLuma server that uses OpenWeather: weather data provided by
  [OpenWeather](https://openweathermap.org/), licensed under the
  [Open Database Licence (ODbL)](https://opendatacommons.org/licenses/odbl/).
  Its logo in the dashboard card belongs to OpenWeather and is
  [not covered by this project's licence](custom_components/skyluma/www/NOTICE.md).
- Air quality, UV index and pollen: the Copernicus Atmosphere Monitoring
  Service (CAMS) forecast, provided through Open-Meteo under CC BY 4.0.
  Contains modified Copernicus Atmosphere Monitoring Service information of the
  current year, because the forecast is always a present one.
  Neither the European Commission nor ECMWF is responsible for any use that may
  be made of the information it contains.

Categories, the leading pollutant and pollen levels are worked out from the
forecast by the server or, with Open-Meteo Direct, by the integration.

The weather entity and every outdoor sensor name their source in their
`attribution` attribute. For Open-Meteo's data from a SkyLuma server, which
reshapes it on the way, it adds "adapted by SkyLuma". The SkyLuma card always
adds that, because it turns the data into advice. The SkyLuma dashboard and
the [example dashboard](docs/dashboard.md) show the sources with links to the
providers and their licences. The integration is not affiliated with Open-Meteo, Copernicus or Home
Assistant.

## Documentation

- [Entities](docs/entities.md)
- [Ventilation recommendation and feedback](docs/recommendation.md)
- [Ventilation conditions](docs/ventilation-conditions.md)
- [Laundry drying](docs/laundry.md)
- [Motorcycle riding](docs/motorcycle.md)
- [SkyLuma dashboard](docs/skyluma-dashboard.md)
- [SkyLuma cards](docs/cards.md)
- [SkyLuma Recommendations card](docs/card.md)
- [Example dashboard](docs/dashboard.md)
- [Notifications](docs/notifications.md)
- [Data source](docs/data-source.md)
- [Architecture](docs/architecture.md)
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)

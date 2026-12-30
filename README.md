# SkyLuma for Home Assistant

SkyLuma shows the weather and air quality for your locations. See when the
outdoor air is good for ventilation, when to hang laundry outside and when
the weather looks suitable for a motorcycle ride.

For advice about a room, connect an indoor PM2.5 sensor or enable humidity
advice with indoor temperature and humidity sensors. SkyLuma processes
indoor readings and your feedback in Home Assistant.

The forecasts come from Open-Meteo, asked directly, or through a SkyLuma
server, which can use OpenWeather for the weather. You
[choose the source](#data-source) for each location.

Requires **Home Assistant 2026.12 or newer**. Available in
[16 languages](docs/card.md#language).

<!-- ha-marketplace:exclude-start -->
[![Open SkyLuma in the Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=IoannisArmamentos&repository=skyluma-ha&category=integration)

[Installation instructions](#installation)
<!-- ha-marketplace:exclude-end -->

![The SkyLuma dashboard with two locations](docs/images/skyluma-dashboard.png)

> [!WARNING]
> **SkyLuma is not a smoke or fire alarm.** Do not rely on it to warn you of
> smoke, fire or gas. It gives advice from forecasts and from sensor readings
> that can be up to two hours old. Use certified alarms for your safety.

## The SkyLuma dashboard

The picture shows the dashboard that comes with the integration: the advice, the
weather and the air quality of all your locations. There is no YAML to copy.

1. Install SkyLuma and [add your first location](#configuration).
2. Load the Home Assistant page again, or close and reopen the app.
3. Go to **Settings → Dashboards → Add dashboard** and choose **SkyLuma** under
   **Community dashboards**.
4. Choose the card style and which recommendations to show, then **Next** and
   **Create**.

[SkyLuma dashboard](docs/skyluma-dashboard.md) explains its settings and what to do
if it does not appear.

## What you get

- **A weather entity** with the present conditions and hourly and daily
  forecasts, for Home Assistant's weather cards and for automations.
- **Outdoor sensors**: PM2.5, PM10, temperature, humidity, pressure, wind speed
  and gusts, apparent temperature, chance of precipitation, the European air
  quality index and the UV index. Nineteen further sensors (other pollutants,
  pollen, dew point, visibility and more) are there to enable if you want them.
- **A ventilation recommendation** that compares indoor readings with
  outdoor conditions and explains why it suggests opening the windows or waiting.
- **Ventilation conditions**: whether the outdoor air suits ventilating, now and
  over the next two days, without any sensor of your own.
- **Laundry drying**: whether laundry hung out now would dry, and the best
  time in the forecast to hang it out, from the hourly forecast.
- **Motorcycle riding**: whether the forecast weather suits riding now, and when
  it does next, from the same forecast.
- **Feedback**: a **Too cold** button that raises the lowest outdoor
  temperature for ventilating.
- **Status entities** that tell whether the data source answers and how old
  the data is.

Each location is one device with 46 entities, 27 of them in use from the start.
[Entities](docs/entities.md) lists them all with their states and attributes.

The integration advises only. It never opens a window or switches a device.

### Ventilation recommendation

With an indoor PM2.5 sensor and the default limits, SkyLuma suggests opening
the windows briefly when indoor PM2.5 is at least 25 μg/m³, outdoor PM2.5 is
at most 15 μg/m³ and the outdoor temperature is suitable. It advises against
opening them when outdoor PM2.5 reaches 25 μg/m³ or the temperature falls
below the minimum (initially 12 °C). [Heat](docs/recommendation.md#heat) can
also prevent a recommendation.

You can also turn on [humidity advice](docs/recommendation.md#humidity) with
indoor temperature and humidity sensors. This works even if you have no
indoor PM2.5 sensor. If you have selected one, SkyLuma needs a usable
reading from it before it can give any ventilation advice.

Three **Too cold** ratings on separate recommendations raise the minimum
outdoor temperature by 1 °C. You can reset it to the value you configured.
See [all states, limits and feedback rules](docs/recommendation.md).

### Ventilation conditions

The **Ventilation conditions** sensor rates the outdoor air alone, so it works
without an indoor sensor. It never says that your rooms need ventilating.

| State | When |
| --- | --- |
| Favourable | Outdoor PM2.5 is 15 μg/m³ or less, it is neither too cold nor hot outside, and nothing below applies. |
| Less favourable | PM2.5 between 15 and 25 μg/m³, colder than your minimum (12 °C), 30 °C or more, poor air, strong gusts or heavy rain. |
| Unfavourable | PM2.5 of 25 μg/m³ or more, 35 °C or more, very poor air, gusts from 61 km/h (17 m/s) or a thunderstorm. |
| Unknown | Outdoor PM2.5 or the temperature is missing or too old. |

It names the favourable times of today and tomorrow. On a day without one it names
the least bad two hours, marked as less favourable and with the reason. The
recommendation above does not depend on it.
[Ventilation conditions](docs/ventilation-conditions.md) has the details.

### Laundry drying

The **Laundry drying** sensor rates hanging laundry out *now*: the next four
hours of the forecast, not the present hour alone. A dry, sunny hour followed
by rain is therefore *Unfavourable*, and the attribute `current_conditions`
tells the two apart.

| State | When |
| --- | --- |
| Favourable | The next four hours are dry, light, mild, not too humid and neither calm nor windy. |
| Less favourable | Laundry can go out but dries slowly: cool or humid air, little sun or wind, or some chance of rain. |
| Unfavourable | Rain, very humid air, frost, snow, a thunderstorm or darkness within those hours, or it is too late in the day. |
| Unknown | The forecast lacks the data to judge those hours. |

The sensor also names the best time in the forecast of about 48 hours, at
least four hours long and between 06:00 and 22:00. It needs no sensor of your
own and makes no request. [Laundry drying](docs/laundry.md) has the exact
limits, the attributes and examples for dashboards and automations.

### Motorcycle riding

The **Motorcycle riding** sensor rates the weather for a ride of an hour that
starts *now*. It judges the weather only: it does not know whether the road is
wet or icy, and *Favourable* never means that riding is safe.

| State | When |
| --- | --- |
| Favourable | No rain worth mentioning, gusts below 50 km/h (14 m/s), 8 °C or more, clear view, daylight. |
| Less favourable | Some rain now or in the hours before, gusts from 50 km/h (14 m/s), wind from 32 km/h (9 m/s) while the gust is unknown, cold or hot, reduced visibility, poor air or darkness. |
| Unfavourable | 2 mm of rain or more in an hour, gusts from 61 km/h (17 m/s), a thunderstorm, snow, freezing rain, precipitation in near-freezing air, dense fog or very poor air. |
| Unknown | The forecast lacks the data to judge the next hour. |

[Motorcycle riding](docs/motorcycle.md) has all limits with their sources, the
attributes and examples for automations.

### Indoor sensors

Weather, outdoor air quality and the ventilation conditions need nothing but a
location. The ventilation recommendation
normally needs **one indoor PM2.5 sensor** that is already an entity in Home Assistant,
from any integration, with the device class PM2.5 and a unit of μg/m³ or mg/m³.
A reading counts for two hours. Most sensors report far more often; one that
stays silent longer gives *Insufficient data* until its next report. A sensor
that sends only changes can be silent that long in steady, clean air: see
[Sensors that report rarely](docs/recommendation.md#sensors-that-report-rarely).

Indoor temperature and humidity sensors are optional. Together they add the
indoor absolute humidity to the details. If you turn on humidity-based
ventilation, during setup or later, SkyLuma also recommends ventilating when
indoor humidity is high and the outdoor air holds clearly less moisture, with
or without a PM2.5 sensor. This is off until you turn it on; see
[Humidity](docs/recommendation.md#humidity).

## Requirements

- Home Assistant 2026.12 or newer.
- Internet access from Home Assistant to the data source you choose:
  `api.open-meteo.com` and `air-quality-api.open-meteo.com`, or `skyluma.app`.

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
- **Reconfigure** changes the location or the data source. It says which
  source is in use and asks again. Entities, their IDs, sensors, limits and
  what was learned from feedback stay as they are.
- Add the integration again for a further location. Each location has its own
  entities and learns from feedback on its own.
- A location is named after your home, the zone it lies in, or "Location".
  Coordinates are never used as a name.
- To remove the integration, delete its entry. What was learned from feedback
  is deleted with it.

If a selected sensor is removed, disabled or replaced by another entity, a
notice under **Settings → Repairs** says what to do.

### Dashboard and notifications

- [SkyLuma dashboard](docs/skyluma-dashboard.md): all your locations, ready made.
  The steps are [above](#the-skyluma-dashboard).
- [SkyLuma card](docs/card.md): the advice in one card for a dashboard of your
  own, with the reasons, the PM2.5 indoors and outdoors and the feedback button.
  Choose **Add card** on a dashboard and search for **SkyLuma**.
- [Example dashboard](docs/dashboard.md), built from Home Assistant's own cards:
  two views to paste once. The first
  shows each advice as one coloured tile, such as "Ventilate now", "Hang
  laundry out now" or "Good weather for riding", with the forecast and the air quality beside it. A tap
  opens the second, with the explanations, the limits and your feedback.

Three blueprints send [notifications](docs/notifications.md) to a phone with the
Home Assistant app:

| Notification | Import |
| --- | --- |
| **Ventilation recommendation**, with a **Too cold** button while the minimum temperature can still rise | [![Import the blueprint: ventilation recommendation](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fventilation_recommendation.yaml) |
| **Good times outdoors**: the good times for laundry and riding, once a day | [![Import the blueprint: good times outdoors](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fgood_times_outdoors.yaml) |
| **Bring the laundry in** before rain, snow or a storm reaches it | [![Import the blueprint: bring the laundry in](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fbring_laundry_in.yaml) |

[Notifications](docs/notifications.md) explains how to set each one up. It also
has [triggers for other values](docs/notifications.md#other-things-worth-a-notification),
such as poor air or much pollen.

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

Choose a source for each location. Both use the same decision rules.
Forecasts and the available weather fields can differ by provider.
The [weather entity](docs/entities.md#weather) identifies its provider.

| | Open-Meteo Direct | SkyLuma Server |
| --- | --- | --- |
| Who Home Assistant asks | Open-Meteo’s public API | Your chosen server, by default `https://skyluma.app` |
| Weather provider | Open-Meteo | Open-Meteo or OpenWeather, depending on the server |
| Air quality | Open-Meteo | Open-Meteo through the server |
| Who sees your network address and the rounded location | Open-Meteo | The server and, for `skyluma.app`, Cloudflare |
| Account or API key for forecast data | None | None for the default server |

- **Open-Meteo Direct** needs no SkyLuma server at all. Open-Meteo's free API
  is offered for non-commercial use and limits how much one network address
  may ask; its [terms](https://open-meteo.com/en/terms) apply to you directly.
- **SkyLuma Server** is a small shared service without a promise of
  availability. Its users share the request limits of the providers behind it.
- The integration never changes the source on its own. If the chosen source
  does not answer, it waits and asks the same source again.

**How often it is asked.** Weather every 30 minutes and air quality every
hour, per location, from either source. These intervals are fixed. The
`homeassistant.update_entity` action fetches the weather at most every 30
seconds and air quality not within 30 minutes of the last request for it; it
is rarely needed.

**Limits.** A source that is busy or has reached a limit may refuse requests
for a while and say when to come back (`Retry-After`). After a failed
request the integration waits 30 minutes, or as long as the source asks if
that is longer, at most 24 hours.
Reloading the integration does not get data sooner.

**When the source cannot be reached.**

- The last answer stays in use while it may: air quality for two hours,
  weather for six. After that the affected entities become *Unavailable*
  rather than showing old values.
- The recommendation reads *Insufficient data* once outdoor PM2.5 or the
  outdoor temperature can no longer be used.
- Your own sensors, the learned temperature, the feedback count and all
  settings are local and unaffected.
- **Service status** shows *Working*, *Partly working* or *No usable data*.
  Its `problems` attribute names what is wrong. Data returns on the next
  successful request. A provider’s `Retry-After` can extend the usual
  30-minute retry interval to as much as 24 hours.

## Privacy

- **Sent to the data source:** the configured location, rounded to two
  decimals (about 1 km), in read-only requests. Nothing else about you or your
  home.
- **Not sent:** readings of your indoor sensors, feedback, the learned
  temperature and its log. They are read from and stored in Home Assistant
  only. Pressing a button sends nothing.
- **What the other side sees anyway:** as with any web request, the IP
  address your Home Assistant connects from.
  - *Open-Meteo Direct:* Open-Meteo receives the requests. Nothing is sent to
    `skyluma.app`.
  - *SkyLuma Server:* the server receives them, and requests to `skyluma.app`
    pass through Cloudflare, so Cloudflare sees them as well. Upstream
    providers receive requests from the server with the server’s IP address.

  What any of them logs and for how long is outside the integration's
  control; see their own privacy statements.
- **Client name:** each request carries `User-Agent: SkyLuma-HA/<version>`, so
  that a service can tell this integration from other clients. It is the
  integration's name and version, set by the integration itself: no
  installation, account or device identifier, and not a login.
- Your Home Assistant contacts only the chosen source. The integration has no
  telemetry or analytics.
- **The diagnostics download** is a file you create yourself; the
  integration sends it nowhere. The location, the name of the entry and the
  address of a server other than the default are redacted, and it holds no
  entity IDs of your sensors. It does contain the latest readings of your
  indoor sensors with their times, the outdoor values, the recommendation
  with its explanation, the configured and learned minimum temperature, the
  rating count, the latest change and the times of the latest
  recommendation. Read it before you post it in public and remove what you
  do not want to share.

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
| SkyLuma is not among the cards or dashboards, or its card reads *Configuration error* | Load the page again after adding the first location. After installing or updating, restart Home Assistant first. |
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
- [Notifications](docs/notifications.md)
- [SkyLuma dashboard](docs/skyluma-dashboard.md)
- [SkyLuma card](docs/card.md)
- [Example dashboard](docs/dashboard.md)
- [Architecture](docs/architecture.md)
- [Contributing](CONTRIBUTING.md)

## License

[MIT](LICENSE)

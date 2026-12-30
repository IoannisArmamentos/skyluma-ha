# Entities

What the integration adds for each location, what each entity shows and what
its states mean. For installation and a first overview see the
[README](../README.md); the recommendation and feedback entities are
described in [Ventilation recommendation and feedback](recommendation.md),
the outdoor air for ventilating in [Ventilation conditions](ventilation-conditions.md),
the laundry sensor in [Laundry drying](laundry.md) and the riding sensor in
[Motorcycle riding](motorcycle.md).

## Overview

Adding a location creates one service device with 46 entities, 27 of them in
use from the start. You find them under **Settings → Devices & services →
SkyLuma**.

| On the device page | Entities |
| --- | --- |
| Sensors | The [weather entity](#weather), named like the device; Outdoor PM2.5, PM10, temperature, humidity and pressure; Wind speed; Wind gusts; Ventilation recommendation; Ventilation reason; Ventilation conditions; Laundry drying; Motorcycle riding; Feedback; Minimum outdoor temperature |
| Controls | Too cold |
| Configuration | Reset learned temperature |
| Diagnostic | Service status; Weather connection; Air quality connection; Weather last update; Air quality last update; Too cold ratings |

Four [further sensors](#more-sensors) are in use as well, and nineteen more
are disabled until you enable them. The selected indoor sensors get no
entities of their own.

All outdoor values are model output for an area of several kilometres, not
measurements at your address. Each outdoor sensor says so in its `data_kind`
attribute: `forecast` for the forecast hour that contains the present (air
quality always; weather when the last answer is more than an hour old) and
`estimate` for the weather provider's value for the present. `valid_from` gives
the time the value stands for.

## Weather

Each location has one weather entity, `weather.skyluma_<location>`. It works
with the built-in weather forecast card, tiles and the entity's own dialog,
and needs no indoor sensor.

| Shown | Where it comes from |
| --- | --- |
| Condition, temperature, apparent temperature, humidity, pressure, wind speed, gusts and direction | The source's current conditions, the same values the outdoor sensors show |
| Dew point, visibility | The forecast for the start of the present hour; there is no current value for them |
| UV index | The air-quality forecast: the value at the start of the present hour |
| Hourly forecast | As many hours as the source sends, normally 48 |
| Daily forecast | As many days as the source sends, normally 7 with today |

- **Forecasts** are read with the `weather.get_forecasts` action or followed
  by a card; they are not attributes of the entity. Reading one never sends a
  request: it is cut from the answer already here, and hours and days that
  have passed are left out.
- **An hour** in the forecast is the hour that starts at its time. Its rain
  amount, rain probability and gust are those of that whole hour; the
  temperature, the wind, the UV index and the condition are those at its
  start.
- **With an older self-hosted SkyLuma server a shower can show one hour late in
  the condition.** `skyluma.app` and Open-Meteo Direct are not affected.
  Open-Meteo's code describes rain or snow of the hour before, and they put it on
  the hour it belongs to. A self-hosted server from before that correction
  passes it on unmoved, so the first hour
  of rain may look cloudy and the first dry hour rainy; the amounts and
  probabilities are in the right hour either way.
- **A day** is a calendar day at the location, also when your Home Assistant
  is in another time zone. Its time is noon of that day there. Temperature is
  the day's highest, with the lowest beside it; wind and gust are the day's
  strongest; rain is the day's total.
- **Day and night** follow sunrise and sunset at the location, from the
  source's answer, not the sun at your home. If it holds no sun times for a
  moment, a clear sky has no condition there rather than a guessed one.
- **Units**: the source sends metric values. Home Assistant converts them to
  your unit system, and you can choose other units for the entity in its
  settings.
- **Freshness** follows the sensors: the current conditions stand for an
  hour, then the forecast hour that contains the present, and after six hours
  without an answer the entity is unavailable. The UV index is used for two
  hours after the last air-quality answer. Weather goes on when air quality
  fails, and the other way round.

Not shown, because it is not among the data: cloud cover, and the ozone
column (the ozone shown is a concentration at ground level, another quantity).
There is no twice-daily forecast.

Home Assistant's cards show the hours of an hourly forecast in your own time
zone, not the location's. For a location whose date differs from yours at the
moment, the built-in forecast card has no "today" to take the day's highest
and lowest from and shows the first forecast day's rain beside the current
temperature instead.

Home Assistant has fifteen weather conditions, fewer than the providers.
Freezing rain and freezing drizzle are shown as *rainy*: there is no condition
for ice, and none is invented. Open-Meteo's thunderstorm without hail is *lightning*,
with hail *hail*. A code this version does not know gives no condition; the
values are shown all the same.

What a SkyLuma server sends depends on the weather provider it uses. With
Open-Meteo Direct the first column applies:

| | Open-Meteo | OpenWeather |
| --- | --- | --- |
| Condition from | WMO weather code | OpenWeather condition ID, or its picture when the ID is missing |
| Daily wind and gust | Yes | No |
| Daily forecast | 7 days | As many as the server sends |
| Attribution | Open-Meteo, CC BY 4.0 | OpenWeather |

The entity's `attribution` names the provider, and Open-Meteo and CAMS for the
UV index when one is shown. Everything is model output for an area of
several kilometres, not a measurement at your address.

## More sensors

Everything here is read from the two forecasts the integration fetches
anyway. Enabling a sensor never causes a request, and none of these values
takes part in the ventilation recommendation or in **Service status**.

Enabled on a new location:

| Sensor | Value | Attributes |
| --- | --- | --- |
| Apparent temperature | What the temperature feels like, in your unit | |
| Precipitation probability | Chance of precipitation in the present hour, % | |
| European AQI | European Air Quality Index, a number without a unit | `category`: `good`, `fair`, `moderate`, `poor`, `very_poor`, `extremely_poor`; `main_pollutant`, when one pollutant clearly leads: `pm2_5`, `pm10`, `nitrogen_dioxide`, `ozone`, `sulphur_dioxide` |
| UV index | UV index with clouds | `category`: `low`, `moderate`, `high`, `very_high`, `extreme` |

Disabled until you enable them (**Settings → Devices & services → SkyLuma →
the location's device → the line that counts the disabled entities**):

| Sensor | Value |
| --- | --- |
| US AQI | United States Air Quality Index; `category`: `good`, `moderate`, `unhealthy_for_sensitive_groups`, `unhealthy`, `very_unhealthy`, `hazardous` |
| Nitrogen dioxide, Ozone, Sulphur dioxide, Carbon monoxide, Dust | Concentration near the ground, μg/m³ |
| UV index clear sky | UV index if the sky were clear |
| Dew point, Visibility | At the start of the present hour |
| Wind direction | Degrees, where the wind comes from |
| Solar radiation | Mean over the present hour, W/m² |
| Precipitation | Total of the present hour, mm. It starts anew every hour, so it has no long-term statistics |
| Alder, Birch, Grass, Mugwort, Olive, Ragweed pollen | Grains per m³ in the present hour; `level` is today's level (not for olive) |
| Pollen level | Today's level: *None*, *Low*, *Moderate*, *High*, *Very high*, with the level of each type as an attribute. See [Pollen level](#pollen-level) for when it is told |

**Units.** Apparent temperature and dew point follow the unit system of the
instance at once when it is changed. Visibility and precipitation follow
Home Assistant's rule for sensors: they keep the unit they have until you
let Home Assistant update the units of existing entities when you change the
unit system, or choose a unit on the sensor's settings page. A unit you
chose yourself is kept through every such change.

### When there is no value

| Situation | State | `value_status` |
| --- | --- | --- |
| The forecast has a value, zero included | the value | `reported` |
| The forecast has no value here | *Unknown* | `not_reported` |
| The forecast has something that is no usable value | *Unknown* | `invalid` |
| The forecast says it has none for this place or from this provider | *Unknown* | `not_supported` |
| There is no forecast that may still be used | *Unavailable* | |

**Zero is a value.** A `0` is always a number the forecast gave: pollen `0`
inside the area of the pollen model and outside the season is the model's
forecast of no pollen, and it is `reported`. The integration never makes a
zero of its own, and a value that is missing is never shown as zero.

**Not supported is not zero.** Pollen exists only inside the area of the
European CAMS model, which does not even cover all of Europe. Elsewhere the
forecast has no pollen values at all and says so; the pollen sensors then
stay *Unknown* with `not_supported`. That is no fault: **Service status**
stays *Working*. The same goes for solar radiation with a weather provider
that has none. `not_supported` is what the forecast says about itself, not
something worked out from the coordinates, and a value that is there is
shown whatever the forecast says of its coverage. This is why the pollen
sensors are disabled everywhere at first.

**Which time counts.** `valid_from` is the time a value is *for*: the start
of the forecast hour, or of the day for a pollen level; for an estimate of
the present it is the arrival of the answer. Whether a value may still be
shown is judged by something else, the age of the answer it is from: two
hours for air quality, UV and pollen, counted from the older of the time
the forecast was obtained and the time the answer arrived; six hours from
its arrival for the weather. These are the limits the recommendation
uses; the further sensors have none of their own. After that the sensors
are *Unavailable*, even where the answer still has an hour for the present.

### Pollen level

The level of the day is the highest level among alder, birch, grass, mugwort
and ragweed. Olive has no level and never counts. Because a missing type
could be the highest, the level is only told when it is certain:

| Today's levels | Pollen level | `value_status` |
| --- | --- | --- |
| All five are there | the highest of them | `reported` |
| At least one is *Very high*, whatever the others are | *Very high* | `reported` |
| Otherwise, one of them is something that is no level | *Unknown* | `invalid` |
| Otherwise, one of them is not there | *Unknown* | `not_reported` |
| None is there, and the forecast says it has no pollen here | *Unknown* | `not_supported` |

So *None* always means that all five types are forecast at none. The
attributes with the level of each type, and each pollen sensor's own value
and `level`, are told as far as they are known in every one of these cases.

A pollen level is SkyLuma's: the MeteoSwiss classes applied to the model's
mean of the day. It is a model estimate, not a measurement and not an
official pollen warning. A level belongs to a calendar day at the location
and changes at midnight there.

The air-quality index categories are the ones a SkyLuma server sends; with
Open-Meteo Direct the integration works them out by the same rules. Each
sensor's `attribution` names its source: Open-Meteo (CC BY 4.0) and CAMS for air quality, UV and pollen, the weather
provider for the rest.

## Is the data source being reached?

Weather and air quality are two separate requests, and one can fail while the
other works. The diagnostic entities keep the following apart:

| Question | Where to look |
| --- | --- |
| Is anything wrong at all? | **Service status**: *Working*, *Partly working* or *No usable data*. Its `problems` attribute names what is wrong: `weather_request_failed` or `air_quality_request_failed` after a failed request, and `weather_data_…` or `air_quality_data_…` with `stale`, `missing` or `invalid` while the outdoor temperature or PM2.5 cannot be used. |
| Did the last request succeed? | **Weather connection** and **Air quality connection**. They change only when a request is made: an endpoint that is waiting for its next regular request stays as it was. |
| When did an answer last arrive? | **Weather last update** and **Air quality last update**, as a time. |
| Is an earlier answer in use after a failure? | Attribute `using_cached_data` of the connection sensor. |
| Can the values still be used? | Attribute `data_status`: `fresh`, `partial`, `stale` or `missing`, with `unusable_measurements`. A request that was answered can still lack a value, and an earlier answer can still be current. |
| Why did the last request fail? | Attribute `last_error`: `cannot_connect` or `invalid_response`. |
| When is the source asked again after a failure? | Attribute `retry_at`. |

For an automation that tells you about an outage, use **Service status**
rather than a connection sensor: a single failed request is normal now and
then, and the data from before stays usable for a while.

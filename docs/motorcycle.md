# Motorcycle riding

The **Motorcycle riding** sensor says whether the forecast weather suits
riding a motorcycle now, and when the next good time is. It is worked out from
the hourly weather and air-quality forecasts the integration already has: no
sensor of your own is needed, and no request is made for it.

> [!IMPORTANT]
> It judges the **weather only**. It knows nothing of the road: not whether it
> is wet, icy, damaged or busy, and it does not read official warnings. *Favourable*
> never means that riding is safe or that the road is dry.

- [What the state means](#what-the-state-means)
- [How an hour is rated](#how-an-hour-is-rated)
- [Where the limits come from](#where-the-limits-come-from)
- [Suggested times](#suggested-times)
- [Attributes](#attributes)
- [When there is not enough data](#when-there-is-not-enough-data)
- [Examples](#examples)
- [Limitations](#limitations)

## What the state means

The state rates **starting now** a ride of one hour: every forecast hour that
begins before the ride is over. At 14:30 these are the hours from 14:00 and
from 15:00.

| State | Meaning |
| --- | --- |
| Favourable | No rule speaks against any of these hours. Rules that could not be applied are named in `not_checked`. |
| Less favourable | Nothing unfavourable, but at least one drawback: cold, heat, some rain, gusts, reduced visibility, poor air or darkness. This is no statement that riding is advisable. |
| Unfavourable | At least one of these hours has heavy rain, a storm, snow, very strong gusts or the like. |
| Unknown | The forecast lacks data that is needed for one of these hours, does not cover them, or there is no usable forecast. |

A known obstacle counts before missing data: a thunderstorm makes the state
*Unfavourable* even when the wind is not known. The state is given at night as
well; a dark hour is *Less favourable* at best. The present hour on its own is
in the attribute `current_conditions`.

## How an hour is rated

Each forecast hour gets one level. Nothing is added up or weighted: one
unfavourable rule makes the hour unfavourable.

| Rule | Less favourable | Unfavourable | Reason |
| --- | --- | --- | --- |
| Precipitation amount | 0.1 mm or more in the hour | 2 mm or more | `rain` |
| Chance of precipitation | 30 % or more | | `rain` |
| Precipitation in the three hours before | 0.1 mm or more, snow or freezing rain in one of them | | `recent_rain` |
| Rain or rain showers as weather type, with hardly any forecast | yes | | `rain_uncertain` |
| Gusts | 14 m/s (50.4 km/h, 31.3 mph) or more | 17 m/s (61.2 km/h, 38.0 mph) or more | `gusts` |
| Sustained wind, where it is above the gust or the gust is not known | 14 m/s or more | 17 m/s or more | `wind` |
| Sustained wind below those limits, only while the gust is not known | 9 m/s (32.4 km/h, 20.1 mph) or more | | `wind_gusts_unknown` |
| Air temperature | below 8 °C | | `cold_air` |
| Air temperature | 3 °C or below | | `near_freezing` |
| Air temperature with precipitation of 0.1 mm or more, snow or freezing rain, in the hour or the three before | | 3 °C or below | `ice_possible` |
| Apparent temperature | above 30 °C | −28 °C or below | `heat`, `frostbite` |
| Visibility | below 1000 m | below 100 m | `visibility` |
| Fog or mist as weather type, where the visibility is not known | yes | | `fog` |
| Weather type | squalls, smoke, dust | thunderstorm, freezing rain or drizzle, snow, sleet, tornado, volcanic ash | `squall`, `smoke`, `dust`, `thunderstorm`, `freezing_precipitation`, `snow`, `tornado`, `ash` |
| European air quality index | *poor* | *very poor*, *extremely poor* | `air_quality` |
| US air quality index | *unhealthy* | *very unhealthy*, *hazardous* | `air_quality` |
| Daylight | the sun is down | | `dark` |

Temperature, visibility and wind are the forecast's values at the start of the
hour; precipitation, its chance and the gust are those of the whole hour. An
hour is dark when the sun is down at its middle.

**Needed** are temperature, wind and precipitation (amount or chance). When
one of them is missing and nothing is unfavourable, the hour is *unknown*: it
is never favourable by default.

**Optional** are the weather type, gusts, visibility, air quality, daylight and
the precipitation of the hours before. When one is missing its rule is left out
and listed in `not_checked`, so that "not checked" never reads as "fine". The
apparent temperature falls back on the air temperature.

**Wind is given in numbers.** The line under the advice names the gust, such
as "Dry · Gusts 32 km/h", and never calls the wind light: a gust just below the
limit is felt on a motorcycle. When the forecast has no gust it says so:
"Wind 29 km/h, gusts unknown", and from 9 m/s on that is a drawback of its own.

**Units.** The rules work in °C, m/s, mm and metres. The texts use the units
Home Assistant converts sensors to in your unit system: °C, km/h, mm and m, or
°F, mph, in and ft. They do not follow a unit you choose for a single entity:
the Wind gusts sensor can then show knots while the text says km/h. A value
close to a limit is shown with more digits, so that 7.9 °C never reads as 8 °C.

## Where the limits come from

The rules and limits are the defaults of the Activity planner of the
[SkyLuma](https://skyluma.app) web application, so that both name the same
times for the same forecast, apart from the differences below. The
application says of each what it rests on:

| Limit | Basis |
| --- | --- |
| Thunderstorm, freezing rain | Safety guidance: US National Weather Service on [lightning](https://www.weather.gov/safety/lightning-safety) and [ice and frost](https://www.weather.gov/safety/winter-ice-frost) |
| Feels like −28 °C | Safety guidance: Environment and Climate Change Canada, [wind chill](https://www.canada.ca/en/services/environment/weather/severeweather/wind-chill-index.html), high risk of frostbite |
| US index | Safety guidance: US EPA, [AirNow](https://www.airnow.gov/aqi/aqi-basics/) |
| Gusts 14 and 17 m/s | The application's choice of steps on the [Beaufort scale](https://weather.metoffice.gov.uk/guides/coast-and-sea/beaufort-scale): near gale and gale |
| Wind of 9 m/s without a gust | A careful assumption of this integration, see [below](#wind-without-a-gust) |
| Visibility 1000 m and 100 m | A rule of thumb on published definitions: [fog](https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/fog) (Met Office), seriously reduced visibility ([Highway Code, rule 226](https://www.gov.uk/guidance/the-highway-code/driving-in-adverse-weather-conditions-226-to-237)) |
| 3 °C, three hours after rain, snow, darkness, European index | Rules of thumb of the application |
| 8 °C, 30 °C, rain amounts and chance | Comfort: the application's defaults |

### Where it differs from the application

All differences are on purpose, use only limits the application has, and never
make an hour better than it is there.

| Here | In the application | Why |
| --- | --- | --- |
| The gust limits apply to the sustained wind as well, when it is above the gust or the gust is not known. | The gust alone counts: 16 m/s of wind without a gust in the forecast is favourable. | A gust is never weaker than the wind it belongs to. |
| Sustained wind from 9 m/s is less favourable while the gust is not known (`wind_gusts_unknown`). | Favourable; the gust is listed as not checked. | The gust that is missing could be above the limit. See [below](#wind-without-a-gust). |
| Air at 3 °C or below **with known precipitation** now or in the three hours before is unfavourable (`ice_possible`). Snow and freezing rain count by their weather type. | Less favourable for riding. For cycling the same combination is unfavourable, at 2 °C and with six hours. | The application's own reason for cycling holds for two wheels with an engine too. The US National Weather Service says that [black ice](https://www.weather.gov/safety/winter-ice-frost) can form when wet roads freeze, and that bridges freeze first; it names no air temperature. The margin of 3 °C and the three hours are the application's rules of thumb for riding. |
| Rain or rain showers as weather type while less than 0.1 mm and less than 30 % are forecast is less favourable (`rain_uncertain`). | Favourable: only the amount and the chance count. | The data contradict each other. Open-Meteo gives a rain code from 1.3 mm in the hour on, OpenWeather leaves the amount out when there is none. Which of the two is wrong is not known, so the hour does not pass. |
| Precipitation in the hours before counts from every hour that is known, also beyond a gap. | A gap ends what is looked at. | Rain two hours ago stays known when the hour after it is missing. |
| Fog without a visibility lists `visibility` as not checked. | Not listed. | Fog does not say whether the view is below 100 m. |
| Sun times without a time zone still show that it is day. | Daylight is not checked. | The two times are instants and need no time zone. |
| The precipitation of the last three hours is kept, in memory only. | Known only while the answer still has these hours. | A new forecast begins with the present hour. |
| `recent_rain` and `near_freezing` | "Wet road" and "ice" | The forecast says that it rained and how cold the air is, not what the road is like. |

**`ice_possible` detects nothing.** It says that near-freezing air and
precipitation come together in the forecast. There can be ice without it, from
rain longer ago, frost or melting snow, and no ice with it.

### Wind without a gust

Some forecasts have no gust; OpenWeather gives one only where it is available.
A wind of 13.9 m/s would then pass as favourable, although its gusts are likely
above the 14 m/s and even the 17 m/s limit. So while the gust is not known,
wind from 9 m/s on is less favourable.

This is a careful assumption, not a safety limit. 9 m/s is the step from which
the application rates wind as less favourable for cycling. It also fits
published gust factors: over land the strongest gust is about 1.5 to 1.7 times
the mean wind ([Harper and others, 2008](https://ams.confex.com/ams/pdfpapers/138064.pdf)),
which puts gusts of 14 m/s at a wind of about 8.4 to 9.2 m/s.

- The factors were worked out for tropical cyclones. Hills, buildings and
  showers change them, so the gusts can be stronger, also below 9 m/s, or
  weaker.
- No gust is estimated or shown. The texts name the wind and say that the gust
  is unknown.
- It never makes an hour unfavourable. Only a known gust or wind of 17 m/s
  does.
- With a source that often leaves out the gust, windy hours are less
  favourable more often than with one that has it.

As soon as the forecast has a gust, only the limits for gusts apply.

### What "feels like" leaves out

The apparent temperature is the provider's estimate, worked out with the
forecast wind. **It does not include the wind of riding.** At speed the air
takes far more heat from bare or thinly covered skin than the forecast value
suggests, so the cold on a motorcycle is worse than "feels like" says, and
nothing here estimates by how much: speed, screen and clothing are not known.

The limit of −28 °C needs the same care. It comes from Canada's wind chill
index, from which exposed skin can freeze in 10 to 30 minutes. The apparent
temperature of a forecast is a different formula, which also counts humidity
and sunshine, so −28 °C on one is not exactly −28 on the other. A state better
than *Unfavourable* therefore does not mean that there is no risk of
frostbite. In practice the rules for the air temperature, below 8 °C and at
3 °C, apply long before.

## Suggested times

A suggested time is a run of consecutive favourable and less favourable hours
that lasts at least **one hour**; of one under way only what is left counts.
Only the hours from **06:00 until 22:00** at the location are suggested. An
unfavourable or unknown hour ends a time, and so does a gap in the forecast.

- `best_*` is the time ranked first: favourable before less favourable, then
  the longer, then the earlier one.
- `next_*` is the earliest of all of them, whatever its level.
- The first *favourable* time is named in the explanation and, while the state
  is *Less favourable*, in the short line.

The forecast reaches about 48 hours. Times and the hours of the night follow
the location's time zone, also across a change of the clocks.

## Attributes

| Attribute | Content |
| --- | --- |
| `summary` | One line: the main reason and the next useful time. See [below](#the-short-line). Not stored in the history. |
| `explanation` | The state, the reasons, the wind, the last start and the best time in sentences, in the units of your Home Assistant. Not stored in the history. |
| `today_date` | The date of today at the location, as `2026-12-28`: the day `today_summary` is about. Empty without a forecast. Not stored in the history. |
| `today_summary`, `tomorrow_summary` | The favourable times of that day in one line, two at most, with the strongest gust in them, such as "09:00–19:00 · Gusts up to 32 km/h". Less favourable times are left out. Missing checks are named. Empty when that day has none, or without a forecast. Not stored in the history. |
| `reasons` | Why the state is what it is, as codes: those of the table above, `missing_temperature`, `missing_precipitation`, `missing_wind`, `forecast_incomplete` or `no_forecast`. Empty when favourable. |
| `current_conditions` | The present hour alone: `favourable`, `less_favourable`, `unfavourable` or `unknown`. |
| `current_reasons` | Everything that is not favourable about the present hour, unfavourable first. |
| `suitable_until` | Until when the hours from now on are all favourable or less favourable, by night as well. Empty when the present hour is not. |
| `minimum_hours` | How long a ride is taken to last: 1. |
| `best_start`, `best_end`, `best_level` | The suggested time ranked first. A start in the past means it is under way. |
| `next_start`, `next_end`, `next_level` | The earliest suggested time. |
| `forecast_until` | The end of the last forecast hour that was looked at. |
| `not_checked` | Optional rules that could not be applied in some hour of the forecast: `condition`, `recent_rain`, `gusts`, `visibility`, `air_quality`, `daylight`. |
| `text_language` | The language of the texts, such as `en` or `de`. |

### The short line

`summary` is what the [example dashboard](dashboard.md) shows under the
advice: the gravest reason of the hours a ride now takes, its value, and by
when to start or when it changes. When several reasons apply, storms, ice and
snow come first, then strong wind, near-freezing air, reduced visibility and
rain, and at the end air quality, cold, heat and darkness.

| Line | Meaning |
| --- | --- |
| Dry · Gusts 32 km/h · Start by 17:00 | No precipitation is forecast for the ride. 17:00 is the last start for which the whole hour is forecast to stay favourable. "Dry" is about the weather, not the road. |
| Low rain risk · Start by 17:00 | Favourable, with a small chance or trace of rain. |
| Wind 29 km/h, gusts unknown · Start by 17:00 | Favourable as far as known; the forecast has no gust. |
| Gusts unknown · Wind 43 km/h | Less favourable: with this much wind an unknown gust could be above the limit. |
| Dry, recent rain unchecked · Start by 17:00 | Favourable as far as known; one check could not be made. |
| Cold · 7 °C · Better from 12:00 | Less favourable; the first favourable time begins at 12:00. |
| Strong gusts · 68 km/h · Good from 15:00 | Unfavourable; the next favourable time begins at 15:00. |
| Strong gusts · Improves from 15:00 | Unfavourable; from 15:00 it is less favourable. The explanation says why. |
| Rain at 15:00 · 2.4 mm | Unfavourable, and the forecast holds no suitable time. |
| Wind data missing · Good from 16:00 | Not enough data for now. |

The value is left out where the line would get too long for a phone.

## When there is not enough data

The sensor is never *Unavailable* while the integration runs.

- **No weather forecast, or one older than six hours**: *Unknown* with the
  reason `no_forecast`.
- **Needed data missing in an hour**: that hour is unknown. It ends a suggested
  time, and it makes the state *Unknown* when the ride would touch it. Missing
  precipitation data never counts as dry.
- **The forecast does not cover the ride**: *Unknown* with
  `forecast_incomplete`.
- **No air-quality forecast, or one older than two hours**: `air_quality` is
  not checked, and the weather is judged all the same.
- **After a restart** of Home Assistant or a reload, the precipitation of the
  hours before is not known for up to three hours, unless the forecast in use
  still has them. Near-freezing air is then *Less favourable*, as ice cannot be
  judged. `recent_rain` is then listed in `not_checked`.

The explanation says that no time "is suitable in the forecast" only when the
forecast was looked through. When missing data could hide one, it says that
none "was found".

## Examples

Replace `skyluma_home` with the name of your device. The
[example dashboard](dashboard.md) shows the advice as one coloured tile, and the
explanation in its details.

The good times of a day in one message, sent when you choose, need no YAML: see
the [daily message](notifications.md#good-times-outdoors-once-a-day).

Before you leave for work, a message unless the weather is favourable:

```yaml
alias: Riding weather before work
triggers:
  - trigger: time
    at: "07:15:00"
conditions:
  - condition: time
    weekday: [mon, tue, wed, thu, fri]
  - condition: not
    conditions:
      - condition: state
        entity_id: sensor.skyluma_home_motorcycle_riding
        state: favourable
actions:
  - action: notify.notify
    data:
      title: >-
        {{ {'less_favourable': 'Less favourable for riding',
            'unfavourable': 'Poor weather for riding'}.get(
           states('sensor.skyluma_home_motorcycle_riding'),
           'Riding weather unknown') }}
      message: >-
        {{ state_attr('sensor.skyluma_home_motorcycle_riding', 'summary') }}
```

A message when the weather turns favourable during the day:

```yaml
alias: Good weather for riding
triggers:
  - trigger: state
    entity_id: sensor.skyluma_home_motorcycle_riding
    to: favourable
    not_from:
      - unknown
      - unavailable
conditions:
  - condition: time
    after: "09:00:00"
    before: "19:00:00"
actions:
  - action: notify.notify
    data:
      title: Good weather for riding
      message: >-
        {{ state_attr('sensor.skyluma_home_motorcycle_riding', 'summary') }}
```

## Limitations

- **The road is unknown.** Recent rain, air near freezing and *ice possible*
  lower the rating because of what the weather was and is. Whether a road is wet or icy is not
  something the forecast tells, and a favourable state says nothing about it.
- **One place.** The forecast is for the configured location, an area of
  several kilometres. The weather along a route can differ.
- **No official warnings.** The integration does not receive warnings of the
  weather services, so a state never takes one into account, not even a red
  one. Home Assistant has its own integrations for them,
  such as [MeteoAlarm](https://www.home-assistant.io/integrations/meteoalarm/).
- **The hourly forecast, not the present weather.** The advice is worked out
  from the forecast for the hours the ride takes. The current conditions, which
  the dashboard shows under *Outdoors now*, are another part of the answer and
  can differ from the forecast for the same hour. They are not mixed in.
- **The hours before are forecast, not measured.** `recent_rain` rests on
  what the forecast said about those hours.
- **Wind without a gust** is judged by a [careful assumption](#wind-without-a-gust):
  below 9 m/s it counts as favourable, though single gusts can be strong.
- **Fixed rules.** The limits and the one hour cannot be changed, and
  there is no feedback for this sensor. Protective clothing, experience and
  the motorcycle are not considered.
- The texts are in the language of Home Assistant itself, if it is
  [one of SkyLuma's](card.md#language), otherwise in English.

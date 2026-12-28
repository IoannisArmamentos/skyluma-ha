# Laundry drying

The **Laundry drying** sensor says whether laundry hung out now would dry,
and when the best time in the forecast is. It is worked out from the hourly
weather forecast the integration already has: no sensor of your own is
needed, and no request is made for it.

The rules are those of the Activity planner of the
[SkyLuma](https://skyluma.app) web application, with its default settings, so
both name the same times for the same forecast. They are rules of thumb. A
favourable time is not a promise that laundry will be dry.

- [What the state means](#what-the-state-means)
- [How an hour is rated](#how-an-hour-is-rated)
- [Suggested times](#suggested-times)
- [Attributes](#attributes)
- [When there is not enough data](#when-there-is-not-enough-data)
- [Examples](#examples)
- [Limitations](#limitations)

## What the state means

Laundry needs time. The state therefore rates **starting now**: every forecast
hour that begins within the next four hours, not the present hour alone.

| State | Meaning |
| --- | --- |
| Favourable | No rule speaks against any hour of the next four. Rules that could not be applied are named in `not_checked`. |
| Less favourable | Laundry can be hung out, but at least one of those hours is less favourable: it will dry slowly. |
| Unfavourable | At least one of those hours is unfavourable, or lies after 22:00. |
| Unknown | The forecast lacks data that is needed for one of those hours, has no entry for one of them (a gap, or it ends before four hours have passed), or there is no usable forecast. |

A known obstacle counts before missing data: rain in two hours makes the state
*Unfavourable* even when another hour cannot be judged.

The present hour on its own is in the attribute `current_conditions`. The two
often differ: on a dry, sunny afternoon with rain forecast two hours ahead
`current_conditions` is `favourable` and the state is `unfavourable`, with
`rain` as the reason. In the middle of an hour the four hours reach into a
fifth forecast hour, which then counts as well.

## How an hour is rated

Each forecast hour gets one level. Nothing is added up or weighted: one
unfavourable rule makes the hour unfavourable.

| Rule | Less favourable | Unfavourable | Reason |
| --- | --- | --- | --- |
| Precipitation amount | | 0.1 mm or more in the hour | `rain` |
| Chance of precipitation | 20 % or more | 40 % or more | `rain` |
| Relative humidity | above 65 % | above 85 % | `humidity` |
| Air temperature | below 12 °C | 0 °C or below | `cold_air`, `freezing_air` |
| Gap to the dew point | 2 °C or less | | `near_dew` |
| Solar radiation, mean of the hour | below 100 W/m² | | `low_sun` |
| Wind speed | below 2 m/s | | `calm` |
| Wind speed | 11 m/s or more | | `wind` |
| Gusts | 14 m/s or more | | `gusts` |
| Daylight | | the sun is down | `dark` |
| Weather type | squalls, smoke, dust | thunderstorm, freezing rain or drizzle, snow, sleet, tornado, volcanic ash | `squall`, `smoke`, `dust`, `thunderstorm`, `freezing_precipitation`, `snow`, `tornado`, `ash` |

An hour is dark when the sun is down at its middle, so a sunset at 16:40
darkens the hour from 16:00. The values are the forecast's: temperature,
humidity, wind and dew point at the start of the hour, precipitation, its
chance, the gust and the radiation for the whole hour.

Temperature, precipitation (amount or chance), wind and humidity are needed.
When one of them is missing and nothing is unfavourable, the hour is *unknown*:
it is never favourable by default. The weather type, gusts, the dew point,
solar radiation and daylight are optional. When one is missing its rule is
left out and listed in `not_checked`, so that "not checked" never reads as
"fine". OpenWeather, which a SkyLuma server may use, forecasts no solar
radiation.

The explanation follows the same rule. It says that the next four hours "pass
every check" only when every check was made in each of them. Otherwise it
reads "Favourable for hanging laundry out now as far as it could be checked:
none of the checks made for the next 4 hours speaks against it", followed by
the list of what was not checked.

## Suggested times

A suggested time is a run of consecutive favourable and less favourable hours
that lasts at least **four hours**; of one under way only what is left counts.

- Only the hours from **06:00 until 22:00** at the location are suggested.
  Night hours are rated but never offered.
- An unfavourable or unknown hour ends a time, and so does a gap in the
  forecast.
- A time is as good as its worst hour. Inside one with less favourable hours,
  a wholly favourable stretch of four hours or more is offered as well.
- Favourable comes before less favourable, then the longer one, then the
  earlier one. The three best are kept, and the first of them is `best_*`.
- `next_*` is the earliest of all times that are long enough, whether or not
  it is among the three best. A less favourable time this afternoon stays in
  `next_*` when tomorrow and the day after hold three better ones.

### Four hours means four hours

The minimum is strict and counted from the present moment. To use a time you
have to start at least four hours before it ends, so a time under way is
offered only while four hours of it are left: one from 10:00 to 16:00 is
"now until 16:00" up to 12:00 and no longer after that.

A time of exactly four hours is suggested ahead (`best_*`, `next_*`), but it
is over as a time to start the moment it begins: at 14:00:00 the hours until
18:00 are just enough, and a moment later they are not. The state then goes
by the hour after 18:00 as well. If that hour is unfavourable, the state does
not become *Favourable* for such a time, and an automation that waits for
*Favourable* does not fire for it. To be told ahead of a short time, use
`next_start` as in the [morning message](#examples) below.

The forecast reaches about 48 hours. Times and the hours of the night follow
the location's time zone, also across a change of the clocks.

## Attributes

| Attribute | Content |
| --- | --- |
| `summary` | One line: the main reason, then when to start, or else the value behind the reason. See [below](#the-short-line). Not stored in the history. |
| `explanation` | The state, the reasons and the best time in sentences, in the units your unit system converts sensors to, such as km/h for wind. A unit chosen for a single entity does not change them. Not stored in the history. |
| `reasons` | Why the state is what it is, as codes: those of the table above, `outside_suggested_hours`, `missing_temperature`, `missing_precipitation`, `missing_wind`, `missing_humidity`, `forecast_incomplete` or `no_forecast`. Empty when favourable. |
| `current_conditions` | The present hour alone: `favourable`, `less_favourable`, `unfavourable` or `unknown`. |
| `current_reasons` | Everything that is not favourable about the present hour, unfavourable first. |
| `suitable_until` | Until when the hours from now on are all favourable or less favourable. Empty when the present hour is not. |
| `minimum_hours` | How long a time has to last: 4. |
| `best_start`, `best_end`, `best_level` | The suggested time ranked first. A start in the past means it is under way. |
| `next_start`, `next_end`, `next_level` | The earliest time that is long enough, also when three better ones follow it. Often the same as the best one. |
| `forecast_until` | The end of the last forecast hour that was looked at. |
| `not_checked` | Optional rules that could not be applied in some hour: `condition`, `gusts`, `dew_point`, `solar_radiation`, `daylight`. |

Times are instants with their offset from UTC, as Home Assistant shows them
in your own time zone.

### The short line

`summary` is what the [example dashboard](dashboard.md) shows under the
advice, such as "Dry for 4 hours · Start by 18:00" or "Rain at 12:00 ·
Tomorrow 08:00".

- **The reason** is the first obstacle ahead, with the hour it begins. "Rain"
  is said when an amount is forecast, "Rain risk" when only its chance is high
  enough. "Dry" means that no precipitation is forecast in any of the four
  hours. A check that was not made is named: "Dry, sun unchecked".
- **Start by** is the last moment that leaves four hours, not the end of the
  suitable time, which is `next_end` or `suitable_until`.
- **Good from**, **Good at** or just a day and a time, such as "Tomorrow
  08:00", is when the next favourable time begins. It reads **OK from**, **OK
  at** or "OK tomorrow 08:00" when that time is less favourable. While the
  state is *Less favourable* the line names the first favourable time ahead, if
  there is one, as **Better from** or "Better tomorrow 08:00". "At" means that the time is just long enough and can be started
  only at that moment.
- **Rain data missing** means that neither an amount nor a chance was
  delivered. It does not mean that it stays dry.
- **No suitable time in forecast** is said when only darkness or the late hour
  is in the way and the forecast was looked through and holds no later time.
  **No time found · Partial forecast** means that data is missing for hours that
  could have been one, or that the forecast is too short to tell.

## When there is not enough data

The sensor is never *Unavailable* while the integration runs.

- **No forecast, or one older than six hours**: *Unknown* with the reason
  `no_forecast`. The integration uses a weather answer for six hours and no
  longer.
- **Needed data missing in an hour**: that hour is unknown. It ends a
  suggested time, and it makes the state *Unknown* when it is one of the next
  four hours.
- **The forecast does not cover the next four hours**: *Unknown* with
  `forecast_incomplete`. Either an hour is missing inside the forecast, or
  the forecast ends too soon; `forecast_until` tells how far it reaches.
- **Sun times unknown**: darkness is not checked and `daylight` is listed in
  `not_checked`. The hours from 22:00 until 06:00 are still not suggested.

The sensor is worked out again whenever a new forecast arrives and whenever a
forecast hour begins, from the data that is already there.

## Examples

Replace `skyluma_home` with the name of your device.

The [example dashboard](dashboard.md) shows the advice as one coloured tile,
and the explanation in its details.

A notification when it becomes favourable to hang laundry out, during the day.
It does not fire for a time of [exactly four hours](#four-hours-means-four-hours):

```yaml
alias: Laundry can go out
triggers:
  - trigger: state
    entity_id: sensor.skyluma_home_laundry_drying
    to: favourable
    not_from:
      - unknown
      - unavailable
conditions:
  - condition: time
    after: "08:00:00"
    before: "16:00:00"
actions:
  - action: notify.notify
    data:
      title: Hang laundry out now
      message: >-
        {{ state_attr('sensor.skyluma_home_laundry_drying', 'summary') }}
```

A morning message with the first suitable time of the day, if there is one
today. It names the moments between which to *start*, not the end of the
suitable time:

```yaml
alias: Time for laundry today
triggers:
  - trigger: time
    at: "07:30:00"
conditions:
  - condition: template
    value_template: >-
      {% set start = state_attr('sensor.skyluma_home_laundry_drying', 'next_start') %}
      {{ start is not none and as_local(as_datetime(start)).date() == now().date() }}
actions:
  - action: notify.notify
    data:
      title: Hang laundry out today
      message: >-
        {% set s = 'sensor.skyluma_home_laundry_drying' %}
        {% set first = as_local(as_datetime(state_attr(s, 'next_start'))) %}
        {% set last = as_local(as_datetime(state_attr(s, 'next_end')))
           - timedelta(hours=state_attr(s, 'minimum_hours')) %}
        {% if first <= now() %}Start by {{ last.strftime('%H:%M') }}
        {% elif first == last %}Start at {{ first.strftime('%H:%M') }}
        {% else %}Start between {{ first.strftime('%H:%M') }} and {{ last.strftime('%H:%M') }}
        {% endif %}{{ '· Not ideal' if is_state_attr(s, 'next_level', 'less_favourable') }}
```

A message to take the laundry in, using a helper
`input_boolean.laundry_outside` that you switch on yourself. It fires when the
**present hour** turns from favourable or less favourable to unfavourable, for
whatever reason: rain, but also darkness, very humid air or frost. It is no
advance warning: it comes when the forecast hour with the obstacle begins, or
when a new forecast puts one into the present hour. `from` keeps it silent
when Home Assistant starts or the integration is reloaded while the hour is
already unfavourable, so one spell of rain gives one message:

```yaml
alias: Take the laundry in
triggers:
  - trigger: state
    entity_id: sensor.skyluma_home_laundry_drying
    attribute: current_conditions
    from:
      - favourable
      - less_favourable
    to: unfavourable
conditions:
  - condition: state
    entity_id: input_boolean.laundry_outside
    state: "on"
actions:
  - action: notify.notify
    data:
      title: Take the laundry in
      message: >-
        {{ state_attr('sensor.skyluma_home_laundry_drying', 'current_reasons')
           | first | replace('_', ' ') | capitalize }}
```

## Limitations

- The forecast is model output for an area of several kilometres. A balcony
  in the shade, a sheltered courtyard or a local shower can differ.
- The rules are fixed. The limits and the four hours cannot be changed yet,
  and there is no feedback for this sensor.
- Pollen is not considered. The SkyLuma application rules out drying outside
  for people with hay fever only when they ask for it; the integration has
  no such setting.
- Official weather warnings are not considered.
- The explanation sentence is in English.

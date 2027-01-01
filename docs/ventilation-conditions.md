# Ventilation conditions

The **Ventilation conditions** sensor says whether the *outdoor air* suits
ventilating, now and over the next two days. It is worked out from the forecasts
the integration already has: no sensor of your own is needed, and no request
is made for it.

It judges the outdoor air only. *Favourable* does not mean that your rooms need
ventilating. For that there is the [ventilation recommendation](recommendation.md),
which uses an indoor sensor. The
two are independent: this sensor changes no recommendation, feedback or
notification, and reads none of your indoor sensors.

- [How an hour is rated](#how-an-hour-is-rated)
- [Times](#times)
- [Beside the recommendation](#beside-the-recommendation)
- [When data is missing](#when-data-is-missing)
- [Attributes](#attributes)

## How an hour is rated

The state is the rating of the present hour, by day and by night. Nothing is added
up or weighted: one unfavourable rule makes the hour unfavourable.

| Rule | Less favourable | Unfavourable | Reason |
| --- | --- | --- | --- |
| Outdoor PM2.5 | above 15 μg/m³ | 25 μg/m³ or more | `pm25` |
| Cold | below your minimum outdoor temperature (12 °C) | | `cold_air` |
| Heat | 30 °C or more | 35 °C or more | `heat` |
| Air quality, European index | poor | very poor or worse | `air_quality` |
| Air quality, US index | unhealthy | very unhealthy or worse | `air_quality` |
| Gusts, or the wind if it is higher | 14 m/s or more | 17 m/s or more | `gusts`, `wind` |
| Precipitation | 2 mm or more in the hour | | `rain` |
| Weather type | smoke, dust | thunderstorm, tornado, volcanic ash | `smoke`, `dust`, `thunderstorm`, `tornado`, `ash` |

The two PM2.5 limits and the minimum temperature are those under **Configure**, and
the minimum includes what was learned from "too cold" feedback. The air quality
indices also cover ozone, nitrogen dioxide and PM10. The limits are rules of
thumb for a household, not health limits.

**Cold** makes an hour less favourable and never good. The sensor then names the
temperature and your minimum, such as "8 °C, below 12 °C minimum".

## Times

Times are at least one hour long, between 06:00 and 22:00 at the location, within the
forecast of about 48 hours. They are made of whole forecast hours. Where these begin at
half past or a quarter to, as in India or Nepal, only those that lie wholly between
06:00 and 22:00 count: 06:30 to 21:30 in India. They follow the location's time zone, also across
a change of the clocks.

- **Favourable times** are ranked longer first, then earlier. Only these are in
  `best_*` and `next_*`, so an automation never takes a cold hour for a good one.
- **A day without a favourable time** has at most one period in its line, always
  called *Less favourable* and with the reason: the two hours in a row with the
  fewest kinds of drawback, then the least cold or hot, then the first. It is
  the least bad time of that day and not a recommendation.
- **A day with unfavourable hours only** has none.

## Beside the recommendation

A favourable hour has nothing outdoors that would keep SkyLuma from recommending
ventilation: PM2.5 and temperature of the present hour are the very values the
recommendation uses. The recommendation also takes your rooms into account, so
the two can differ:

| Recommendation | Ventilation conditions | Because |
| --- | --- | --- |
| Ventilate briefly | Less favourable or Unfavourable | A storm, strong wind, heavy rain, heat or another pollutant: the recommendation goes by PM2.5, temperature and humidity only. |
| No action needed | Favourable | The air outside is good, and your rooms do not need it. |
| Do not ventilate | Less favourable | It is colder outside than your minimum. |
| Do not ventilate | Favourable | Only with a limit for indoor humidity: the outdoor air is more humid than your rooms. |
| Insufficient data | any | No indoor sensor is selected, or a value the recommendation needs, indoors or outdoors, is missing, invalid or too old. |

*Favourable* is no reason to ventilate against the recommendation. The other way round,
take the conditions into account when they are not favourable. The SkyLuma card then
shows them as a warning in the recommendation itself, and the
[notification](notifications.md#a-warning-of-bad-conditions-outdoors) does if you pick this
sensor in its automation. The state of the recommendation does not change.

On the [SkyLuma card](card.md) the conditions stand in place of the recommendation
while the indoor sensors that a recommendation needs are not selected. With them, the
times are in the details of the recommendation.

## When data is missing

- PM2.5 and the temperature are needed. An hour without one of them is unknown and
  never favourable, unless a known obstacle such as a thunderstorm makes it
  unfavourable anyway.
- The air-quality forecast is used for two hours after its last update and the
  weather forecast for six. After that the state is *Unknown*.
- A missing or unknown hour ends a time. It is never bridged.
- The index, gusts, precipitation and the weather type are optional. A check that
  was not made is named in `not_checked` and in the texts.
- When no favourable time is found and hours between 06:00 and 22:00 are missing, the explanation says that
  the forecast does not have the data to rule one out.

## Attributes

| Attribute | Content |
| --- | --- |
| `summary` | One line: the main reason, then until when it stays favourable or when it is next, such as "Good outdoor air · Until 19:00". Not stored in the history. |
| `explanation` | The state, the reasons and the best time in sentences. Not stored in the history. |
| `today_date` | The date of today at the location. Empty without a forecast. Not stored in the history. |
| `today_summary`, `tomorrow_summary` | The times of that day, such as "Favourable 06:00–08:00 and 16:00–22:00" (the two best ones) or "Less favourable 14:00–16:00 · 9 °C, below 12 °C minimum". Empty when there are none, and for today while less than an hour is left of its only favourable time: `summary` has that. Not stored in the history. |
| `reasons`, `current_reasons` | Why the state is what it is, as the codes above, `missing_pm25`, `missing_temperature`, `forecast_incomplete` or `no_forecast`. `current_reasons` also has the less important ones. |
| `current_conditions` | The same as the state, with `unknown` as a value. |
| `suitable_until` | Until when the hours from now on are all favourable. Empty when the present hour is not. |
| `minimum_hours` | How long a time has to last: 1. |
| `best_start`, `best_end`, `best_level` | The favourable time ranked first. Empty without one. |
| `next_start`, `next_end`, `next_level` | The earliest favourable time. A start in the past means it is under way. |
| `forecast_until` | The end of the last forecast hour that was looked at. |
| `not_checked` | Optional rules that could not be applied in some hour: `air_quality`, `condition`, `gusts`, `precipitation`. |
| `text_language` | The language of the texts, such as `en` or `de`. |

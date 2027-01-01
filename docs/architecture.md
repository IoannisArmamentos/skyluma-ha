# Architecture

SkyLuma for Home Assistant combines two kinds of data: outdoor forecasts, from
Open-Meteo itself or a SkyLuma server, and readings from sensors that already
exist in Home Assistant. This document describes how the integration is built
and the boundaries its parts keep.

## Layers

```text
custom_components/skyluma/
  __init__.py      setup, unload and removal of an entry
  const.py         option names, defaults, intervals
  models.py        typed views of SkyLuma answers        no Home Assistant imports
  api.py           HTTP client for the SkyLuma REST API  no Home Assistant imports
  open_meteo.py    the same two answers from Open-Meteo  no Home Assistant imports
  context/         context snapshot and freshness rules  no Home Assistant imports
    models.py        Measurement, ContextSnapshot, FreshnessPolicy
    indoor.py        judging one local sensor reading
    outdoor.py       judging the air-quality and weather answers
    snapshot.py      build_snapshot()
  coordinator.py   when each endpoint is asked, its last good answer
  health.py        how each endpoint is being reached    no Home Assistant imports
  conditions.py    provider codes to weather conditions  no Home Assistant imports
  forecast.py      what the weather entity shows         no Home Assistant imports
  readings.py      what each further sensor shows        no Home Assistant imports
  attribution.py   whose data an entity shows            no Home Assistant imports
  decision/        ventilation rules                     no Home Assistant imports
    models.py        Verdict, ReasonCode, VentilationThresholds, Decision
    ventilation.py   evaluate_ventilation()
    explanation.py   explain(), summarize_decision(): the decision in words,
                     as sentences and as one line, phrase catalogues
  activities/      suitable times from the forecast      no Home Assistant imports
    conditions.py    provider codes to the weather types the rules read
    plan.py          Level, Finding, HourVerdict, plan_windows(): suggested
                     times and starting now; windows_on(): those of one day
    activity.py      ActivityPlan, read_forecast(), summarize(): what the
                     activities have in common
    laundry.py       rate_hour(), plan_laundry(): the laundry rules
    motorcycle.py    rate_hour(), plan_motorcycle(): the riding rules;
                     remember_precipitation(): precipitation of the hours before
    explanation.py   explain_laundry(), summarize_laundry(): the plan in words,
                     as sentences and as one line, phrase catalogue
    motorcycle_explanation.py  the same for riding, on top of it
    ventilation.py   rate_hour(), plan_ventilation(), times_on(): the outdoor air
                     for ventilating, without any indoor reading
    ventilation_explanation.py  the same for it, on top of explanation.py
  adaptation/      learning from "too cold" feedback     no Home Assistant imports
    models.py        AdaptationState, Recommendation, AdaptationEvent
    rules.py         track(), feedback_view(), submit_too_cold(), reset(),
                     recover(), rebase()
  languages/       the sentences of each translation     no Home Assistant imports
  store.py         local storage of the adaptation state
  manager.py       rebuilds snapshot and decision on reports, polls and expiry
  config_flow.py   setup, reconfiguration, indoor sensor selection
  indoor_sensors.py which entity a selected sensor is, over time
  units.py         temperatures between °C and the instance's unit
  entity.py        shared entity base (device, unique ID)
  sensor.py        outdoor sensors, recommendation, reason, activities, minimum,
                   ratings, last updates, service status, further sensors
  weather.py       weather entity with hourly and daily forecasts
  binary_sensor.py connection to each endpoint
  button.py        "Too cold" and reset
  services.py      the action that rates one named recommendation
  diagnostics.py   redacted diagnostics
  card.py          serving the dashboard card to the frontend
  www/             skyluma-card.js: the dashboard card and the ready-made
                   dashboard; OpenWeather's logos
  services.yaml    the fields of that action for the UI
  translations/    labels, forms, states and repairs in each language
  icons.json       icons of entities and of the action
  brand/           icon and logo of the integration
```

Data collection (`api.py`, `open_meteo.py`, `models.py`, `coordinator.py`),
processing
(`context/`, `manager.py`), decisions (`decision/`), adaptation
(`adaptation/`, `store.py`) and presentation (`sensor.py`,
`binary_sensor.py`, `button.py`, `weather.py` with `forecast.py` and
`conditions.py`) are separate. The decision engine is plain Python: it takes a
`ContextSnapshot` and returns a decision with its reasons, so it is tested
without Home Assistant.

## SkyLuma API

The integration only sends `GET` requests and needs no credentials.

| Endpoint | Used for |
| --- | --- |
| `GET /api/environment?latitude&longitude` | Outdoor PM2.5 and PM10 (model forecast), `fetchedAt`, availability; for the weather entity: UV index per hour and per day, time zone; for the further sensors: indices and their categories, other pollutants, clear-sky UV, pollen per hour, pollen levels per day, UV and pollen availability |
| `GET /api/weather?latitude&longitude` | Current and hourly temperature, humidity, pressure, wind, precipitation; for the weather entity: condition codes, apparent temperature, wind direction, dew point, visibility, daily forecast, sun times, time zone; for the further sensors: solar radiation per hour and whether the provider has it |

Every request carries `User-Agent: SkyLuma-HA/<version>`, the version being
the one in `manifest.json` (a test keeps the two equal). The header is set on
the request, never on Home Assistant's shared session, so no other
integration's requests change. Requests to Open-Meteo carry it too. It lets
a service tell this integration from other clients. It is what the client
says about itself: it identifies no installation, user or device, and it is
not authentication.

`api.py` maps failures to two exceptions:

- `SkyLumaConnectionError`: timeouts, transport errors, HTTP 429 and 5xx. These
  are temporary; a `Retry-After` header is kept as a hint.
- `SkyLumaResponseError`: any other status, a body that is not JSON, is larger
  than 2 MiB, or does not have the expected shape. This usually means the
  address is not a SkyLuma server.

`models.py` parses only the members the integration uses and ignores unknown
ones, because the API adds members over time. A value the API reports as `null`
stays `None`; it is never replaced by zero.

Two kinds of members are parsed differently. What the ventilation rules read
(`provider`, `current`, `hourly` with temperature, humidity, pressure, wind
and precipitation; of the environment the location, `fetchedAt`, the
air-quality availability, PM values and the European AQI) is checked strictly: a wrong type
rejects the whole answer, and so does a number no float can hold
or a time outside the limits below. Everything read for the weather entity
or for the [further sensors](#further-sensors) is optional: a member that is
missing, of the wrong type, not finite or out of bounds is unknown, a daily or daylight entry without a valid date is left
out, and a list that is no list is empty. None of that rejects an answer or
changes a value the rules read (`tests/test_optional_data.py`). No raw answer
is kept.

Parsing ends in one of two ways, whatever an answer holds: it is used, or it
is rejected as an invalid response. No value may raise anything else, in the
parser or in what is later computed from its result
(`tests/test_malformed_data.py` puts extreme values into every member). The
limits that see to it are in the parser, so that nothing behind it needs to
catch errors:

| Value | Accepted | Otherwise |
| --- | --- | --- |
| Times and dates | Times from `0002-01-01T00:00:00` UTC to `9998-12-31T00:00:00` UTC, both included, compared as instants; dates from `0002-01-01` to `9998-12-31`, both included. A year stays free at either end of what a `datetime` holds, so adding hours or days and converting to any time zone stay in range | Optional: unknown, a daily or daylight entry without a usable date is left out. Needed (`hourly[].time`, `fetchedAt`, the air-quality times): the answer is rejected |
| `utcOffsetSeconds` | A whole number within ±18 hours, which covers every offset in use (−12 to +14 hours, quarter hours included) | Unknown; a zone name, when there is one, still gives the days |
| Open-Meteo's weather code | One or two ASCII digits | No condition |
| Numbers | What a float can hold; optional ones also within their bounds | Optional: unknown. Needed: the answer is rejected |
| `Retry-After` | A finite, positive number of seconds, limited to 24 hours. A date is not read | Ignored |

Current conditions can be absent without the answer being wrong. Outside the
hours its forecast covers, the air-quality answer has a `current` object whose
members are all null; it is read as absent and the hourly entries are used.
A weather answer whose `current` is missing, null or knows none of the values
used here is read the same way, and the forecast hour that contains the
present stands in from the start. A `current` that is present but not an
object, or whose values have the wrong type, is still rejected.

## Open-Meteo as a second source

`open_meteo.py` holds a second client with the same two operations,
`OpenMeteoClient`. It asks Open-Meteo itself instead of a SkyLuma server.

Which one an entry uses is its `source` (`open_meteo` or `skyluma`). The
first step of the config flow and of Reconfigure is a menu with the two
sources, because a menu has nothing chosen in advance, while the frontend
shows a required radio list with its first option selected. Each source then
has its own form. An entry without `source` is a server entry and asks the
server in its `url`; it is not rewritten until the user reconfigures it. An Open-Meteo entry has no `url`, and only the server's form asks for an
address.

- The coordinator creates the client for the entry's source and nothing else
  differs: intervals, retries, `Retry-After`, freshness and the request
  spacing are the same. What is remembered about requests is kept per source
  and place, so the two sources of one place do not share it.
- There is no fallback. A source that fails is asked again when its turn
  comes; no code path asks the other one.
- The entry stays the same entry when its source changes, so the device, the
  entities' unique IDs, the options and the stored feedback are untouched.
  Two entries may exist for one place if their sources differ.
- `attribution.py` leaves out "adapted by SkyLuma" for an Open-Meteo entry.
- `DIRECT_PHRASES` in `decision/explanation.py` replaces the two explanation
  phrases that name SkyLuma as the source. The decision itself does not know
  the source.
- Converting an answer needs the location's time zone, and looking one up
  reads a file, so `OpenMeteoClient` converts in an executor
  (`loop.run_in_executor`); the module still imports nothing from Home
  Assistant.

It does not have models of its own. An Open-Meteo answer is first put into the
form the SkyLuma server gives it (`weather_answer`, `environment_answer`) and
then read by the same `from_api` parsers, so bounds, strictness and everything
downstream are shared. The rules it applies are the server's:

- An hour stands for the hour starting at its time. Precipitation, its
  probability, the strongest gust and solar radiation are taken from the
  entry one hour later, because Open-Meteo reports them for the hour that
  ends at a time. The weather code is chosen from both entries: a
  precipitation code one hour later, else a sky or fog code at the hour
  itself, else the sky code one hour later after a precipitation code.
- Daily dates are read with the offset from UTC of the answer, not by the
  zone's rules, because that is how Open-Meteo draws its days. A day without
  temperatures or code is left out of the forecast and kept in the sun times.
  Sunrise equal to sunset is a polar night; sunrise at the start of the day
  and sunset at the start of the next is midnight sun.
- Air quality is requested hourly only. The present is the hour that contains
  the moment of arrival; hours that are over are left out. A variable whose
  array is missing, has another length than the times or comes in another
  unit is unknown for every hour; a negative or non-numeric value is unknown
  for its hour. Times that are not a strictly increasing series of plausible
  hours make the whole answer invalid.
- European AQI classes take an edge into the lower class (20 is `good`). US
  AQI and UV index are rounded half up before they are classed. The leading
  pollutant is named only when all five concentrations and the index are
  known, its sub-index leads by more than one point and agrees with
  Open-Meteo's index within one point.
- A day's highest UV index and its pollen levels exist only for a complete
  calendar day at the location (23, 24 or 25 hours, each known). A pollen
  level is the exact decimal mean of the day rounded half up, classed with
  MeteoSwiss's thresholds; olive has none.
- The time the forecast was obtained is the time the answer arrived, since
  nothing keeps it in between.

The requests ask only for what the entities show: 30 weather variables (8
current, 13 hourly, 9 daily; 49 hours, so that the 48th has an entry ending
it) and 17 hourly air-quality variables for 5 days. Open-Meteo counts a
request as its variables divided by ten, so these weigh 3.0 and 1.7.

`tests/test_open_meteo.py` compares the result with what the SkyLuma server's
own code makes of the same Open-Meteo answers at the same moments. Those
expected results are stored beside the answers in `tests/fixtures/open_meteo`
(gzipped JSON) and were produced by the server's mappers, never by this code.
`cases.json` lists each case with what it is for.

## Polling

`SkyLumaCoordinator` asks the two endpoints independently, in the same way
for either source. Both sources are shared: a SkyLuma server's users share
the request limits of the providers behind it, and Open-Meteo limits what one
network address may ask. The schedule therefore asks as rarely as the
freshness rules allow, and an outage never causes more than one request per
endpoint in half an hour:

| | Weather | Air quality |
| --- | --- | --- |
| Regular request after an answer | 30 minutes | 60 minutes |
| `update_entity` after an answer | 30 seconds | 30 minutes |
| Any request after a failure | 30 minutes | 30 minutes |
| `Retry-After` from the source | followed when longer, for at most 24 hours | the same |

A day of regular operation is 48 weather requests and 24 for air quality per
location. The weather's estimate of the present counts as current for an
hour, so one failed request is bridged by the forecast for that hour. Air
quality may be two hours old, counted from when it was fetched; after a
failure it is asked again after 30 minutes instead of 60, so that one failed
request does not use up those two hours. An answer a server gave from its
cache can be up to 30 minutes old on arrival; with such an answer a single
failure reaches the two hours a few seconds before the next request.

A SkyLuma server asks clients not to request air quality more often than
every 30 minutes, and answers from a cache of that age anyway. For air
quality the 30 minutes therefore hold between any two requests for the same
source and location, answered or not, and whoever wants the data: the schedule, the
`update_entity` action, a setup that Home Assistant repeats, a reload, or the
check of a configuration in the config flow. For the weather the 30 minutes
hold in the same way after a failure; only after an answer may the user ask
again sooner.

The times count from the last attempt. A `Retry-After` applies to the endpoint
that sent it. It comes in seconds without an upper bound. A value above a day
is followed for 24 hours, which is also the bound
Home Assistant uses for the retry of a setup, and the next answer then says
how to go on. Without a bound a single wrong header would silence the
integration until the next restart.

What is known about a source and location is kept in memory under exactly
that key (`hass.data`), not per config entry: the latest answer of each
endpoint with the time it arrived, the time of the last attempt and a
`Retry-After`. Everything that may cause a request goes through it:

- The coordinator wakes up when the next endpoint is due and asks only those
  that are. A failed or skipped request keeps the previous answer and its
  arrival time. Data that was not received again never looks newer than it is.
- A reload uses what is there and asks nothing.
- The config flow checks a source with an air-quality request. The answer is
  kept, so the setup that follows asks for the weather only: one
  configuration costs one request per endpoint. A check for a source and
  location that failed within the last 30 minutes is refused without a
  request (`asked_recently`).
- When nothing was ever received, the setup fails and Home Assistant repeats
  it. It is told when a request will be possible; a repetition before that,
  by Home Assistant or by the user, makes none. Home Assistant's own wait
  between attempts can add to this.
- Removing an entry and adding it again does not start over. A record is
  dropped once no entry uses it and both endpoints could be asked again.
- Each endpoint logs once when it starts failing and once when it recovers.
- Requests for one location run one after the other, so two that meet do not
  both go out.

Consequences for recovery:

- After an outage both are back with their next request, up to 30 minutes
  after the source is back. If the forecast became stale meanwhile (two hours
  without an answer), the recommendation stays "insufficient data" for that
  long.
- `update_entity` cannot shorten this. Reloading the entry cannot either.
- A user who sets the integration up while the source is down sees the
  error, and the same source and location can be tried again after 30 minutes.
- The record is in memory. A restart of Home Assistant forgets it, including
  a `Retry-After`, and both endpoints are asked once at startup.

The coordinator does not decide whether an answer is still usable; that is the
context snapshot's job, and its timers do not depend on when requests happen.

Entities are not polled. The `homeassistant.update_entity` action asks the
coordinator for a fetch (`async_refresh_on_request`): calls that arrive
together wait for one fetch. Naming all entities therefore costs one request,
and the regular schedule is unaffected.

### Connection status

What the user sees of the two endpoints is derived from records that exist
anyway (`health.py`, no Home Assistant imports; `coordinator.endpoints`). No
request is made for it.

| Entity | Says |
| --- | --- |
| `weather_connection`, `air_quality_connection` (binary sensors, connectivity) | Whether the most recent request to the endpoint was answered. |
| `weather_last_update`, `air_quality_last_update` (timestamps) | When an answer last arrived. |
| `service_status` (enum) | `operational`, `degraded` or `no_data`, with the list of `problems`. |

The distinctions they keep:

- **Reached is not the same as usable.** The connection sensor is about the
  request. Its attribute `data_status` is about the values: `fresh`,
  `partial`, `stale` or `missing`, from the same snapshot the decision uses.
  An answered request can carry no PM2.5; an unanswered one can leave values
  that are still current.
- **Cached is not the same as stale.** `using_cached_data` is true when the
  last request failed and an earlier answer exists. Whether that answer is
  still current is `data_status`.
- **A request that was not made is not a success.** The state is recorded
  only when a request ends. Skipped and coalesced requests, and a request
  that is under way, change nothing.
- **Waiting is not offline.** Between requests the sensor keeps its state.
- **The endpoints are independent.** Each has its own record, error and
  `retry_at`.

`service_status` looks at outdoor temperature and PM2.5, the values the
ventilation rules need: `operational` when nothing is wrong, `degraded` when
something is wrong and at least one of the two is current, `no_data` when
neither is. Problem codes are `<endpoint>_request_failed` and
`<endpoint>_data_<stale|missing|invalid>`.

Times are absolute. No entity counts an age, so nothing is written to the
recorder between requests. The explanation and the summary of the
recommendation are excluded from the recorder (`_unrecorded_attributes`): they
repeat the other attributes with every reading.

The record is kept per source and location in memory. After a restart the
connection sensors show the result of the first request.

## Context snapshot

`build_snapshot(now, indoor, outdoor)` is a pure function. It returns an
immutable `ContextSnapshot` with one `Measurement` for each indoor quantity
(PM2.5, temperature, humidity, pressure) and each outdoor quantity (PM2.5, PM10,
temperature, humidity, pressure, wind speed, wind gusts, precipitation
probability and amount). Values are converted to one unit per quantity (μg/m³,
°C, %, hPa, m/s, mm).

Every measurement has a status and, unless it is fresh, a reason:

| Status | Meaning | Reasons |
| --- | --- | --- |
| `fresh` | Usable now. | |
| `stale` | There is a value, but it is too old. | `too_old` |
| `missing` | There is no value. | `not_configured`, `entity_not_found`, `unavailable`, `unknown`, `no_data`, `value_not_reported`, `period_not_covered`, `entity_removed`, `entity_disabled`, `entity_replaced` |
| `invalid` | There is a value that cannot be trusted. | `not_numeric`, `unsupported_unit`, `out_of_range`, `future_timestamp` |

A measurement also carries its times: `measured_at` (when the value applies),
`changed_at` (indoor: when the value last changed), `retrieved_at` (outdoor:
when the forecast was obtained) and `valid_until` (when a fresh measurement
stops being fresh or is replaced by another forecast hour).

Only indoor values are measured on site. Everything from the data source is
model output, and the `source` of a measurement says which kind: the air-quality
forecast hour, the weather provider's estimate for the present, or the weather
forecast hour. The outdoor sensors pass this on as `data_kind` (`forecast` or
`estimate`) and `valid_from`, and explanations use the words "forecast" and
"estimated".

### Freshness

All limits are inclusive: a reading that is exactly two hours old is still
fresh. Times are compared as instants, so time zones and daylight saving changes
do not matter; a time without a UTC offset is rejected. A time more than one
minute in the future is not trusted and makes the measurement `invalid`.

**Indoor sensors: two hours since the last report.** Home Assistant keeps three
times for a state. `last_changed` moves only when the value changes,
`last_updated` when the value or an attribute changes, and `last_reported`
whenever the providing integration writes the state, even with the same value.
The age is measured from `last_reported`: air that stays at 12 μg/m³ for an hour
is a sensor that keeps confirming 12 μg/m³, not a sensor that went silent.
`last_changed` is kept as `changed_at` so that a later layer can tell the two
apart.

This has limits that cannot be removed from inside Home Assistant:

- `last_reported` says when the integration wrote the state, not when the
  device measured. An integration that re-publishes a cached value, for example
  on a timer or after a restart, makes an old measurement look current.
- After a Home Assistant restart, a restored or retained state gets a new
  report time.
- Sensors that only report on change and whose value is steady for more than
  two hours are treated as stale, although the value may still be right.
- MQTT (Zigbee2MQTT included), ESPHome and ZHA sensors belong to them, however
  often the device sends: an unchanged value does not write the state, and so
  does not move `last_reported`. MQTT and ESPHome sensors with `force_update`
  are the exception.
- Whether such a sensor is steady or broken cannot be told apart, and many
  integrations never mark a silent device `unavailable`. Two hours is the
  compromise: hourly reports leave no gap, one missed report hardly any, and a
  broken sensor is not believed for long. An unusable state counts at once.

The one exception is the comparison with the [heat](#heat): there a temperature
is of the present for 15 minutes only.

**Outdoor air quality: two hours since it was obtained.** The age is
measured from the older of `fetchedAt` and the time the answer arrived, so an
answer served from an old server-side cache is not treated as new and a server
clock that runs ahead cannot extend it. Within those two hours the snapshot uses
the forecast hour that contains the present, not the hour that was current when
the answer arrived.

**Outdoor weather: its own limits.** The two-hour limit applies to air
quality only. The weather answer has no fetch time and its
"current" block has no measurement time, so the arrival time stands in for both.
The "current" block is used for one hour; after that the forecast hour that
contains the present is used, until the forecast is six hours old. Precipitation
only exists per forecast hour.

A stale indoor measurement keeps its last value for display and explanation. A
stale forecast keeps none, because no single value of it applies to the present.

### Keeping the snapshot current

`SkyLumaContext` (`manager.py`) holds the latest snapshot of a config entry and
rebuilds it when:

- a selected sensor changes or reports again (state change and state report
  events, only for the selected entities),
- the coordinator finishes a poll,
- the earliest `valid_until` of the snapshot passes. One timer is scheduled for
  that moment, so readings expire without polling and without any update.

All subscriptions and timers are cancelled when the entry is unloaded;
changing the selection reloads the entry.

The same timer also wakes up for the weather entity: at the earliest moment
at which a forecast hour ends or begins, the sun rises or sets, a day begins
at the location, or an answer gets too old for it. That costs a rebuild from
data already here and never a request.

### Selected sensors over time

The options name each sensor by entity ID. For sensors that have an entity
registry entry, the ID of that entry is kept beside it
(`indoor_sensor_ids`, `indoor_sensors.py`). It does not change when the
sensor is renamed and belongs to no other entity, so it tells whether an
entity ID still means the sensor that was selected. A remembered identity is
never replaced by the integration, only by the user.

| What happens | What the integration does |
| --- | --- |
| Renamed while the entry is loaded | The registry event is followed: options updated, entry reloaded. |
| Renamed while the entry is not loaded (disabled, or waiting for the data source) | At the next setup the remembered registry entry is looked up and the options are updated, before anything else can fail. |
| Removed from the registry | Not read, reason `entity_removed`; repair notice `indoor_sensor_missing`. The selection is left for the user to change. |
| Removed, then the same sensor comes back (a device paired again) | Home Assistant gives an entity with the same platform and unique ID its registry entry back, with the same ID. It is recognised and used; the notice goes. |
| Removed, and a different entity has its entity ID | **Not read**, reason `entity_replaced`; repair notice `indoor_sensor_replaced`. This holds for a registered entity with another registry ID and for an entity without registry entry, through reloads and restarts, and a rename of that entity is not followed. |
| Disabled | Not read, reason `entity_disabled`; repair notice `indoor_sensor_disabled` until it is enabled or the selection changes. |
| Unavailable, unknown or not numeric | `missing` or `invalid` in the snapshot. No notice: this is the sensor's state, not a configuration problem. |
| No state yet during startup | No notice. A registered sensor is known from the registry. |
| Entity without registry entry (YAML without unique ID) has no state | No notice while Home Assistant starts. Afterwards only when it stays away for two minutes, which a reload of its integration does not take. |

A replaced sensor is confirmed only by the user, under **Configure**:

- While replacements are waiting, the form has a section "Replaced sensors"
  that lists each one by name and entity ID, to be ticked one by one. A ticked
  entry remembers the identity of the entity that has the entity ID now; the
  others stay unconfirmed.
- The flow remembers which entity it showed for each option. If the entity
  behind a tick is another one when the form is sent (or is gone), nothing is
  saved and the form is shown again with error `replacement_changed`: a tick
  never stands for an entity the user did not see. A replacement that appears
  while the form is open was not offered and is therefore not confirmed.
- Selecting another sensor, or clearing the field and selecting again later,
  also says which entity is meant.
- Submitting the form with the entity ID unchanged and nothing ticked changes
  nothing about the sensor. The form always sends the entity ID back, so this
  is what saving another setting does, and it must not confirm anything.

Two cases have no identity to protect:

- A sensor without registry entry is followed by its entity ID alone. When it
  later gets a registry entry (a unique ID added in YAML), that identity is
  remembered from then on.
- An entry without remembered identities learns them at its next
  setup from whatever its entity IDs mean at that moment.

The notices name the entity IDs, are not fixable by a click (the choice of
another sensor is the user's), clear themselves when the cause is gone, and
are deleted when the entry is unloaded or removed. The recommendation's
explanation gives the same cause in a few words, so the two agree:

| Case | Explanation says indoor PM2.5 is |
| --- | --- |
| No sensor selected | missing (no sensor is selected; choose one under Configure on the integration's page) |
| Removed | missing (the selected sensor was removed; select another under Configure) |
| Disabled | missing (the selected sensor is disabled; enable it or select another under Configure) |
| Replaced | missing (the selected sensor was replaced by another entity; confirm or change it under Configure) |
| Unavailable | missing (the sensor is unavailable) |
| No value | missing (the sensor has no value yet) |
| Not a number, unknown unit, implausible | invalid (the value is not a number / the unit is not supported / the value is implausible) |
| Older than two hours | stale (the last value is too old) |
| No state and nothing known about it | missing (the selected sensor does not exist) |

The verdict is `insufficient_data` in all of them, except in the first one with a
humidity limit: then the humidity decides.

Indoor readings are only read from Home Assistant's state machine. Sensor
activity never causes a request to the data source, and nothing but the rounded location
is ever sent.

## Ventilation decision

`evaluate_ventilation(snapshot, thresholds, airing=None,
last_indoor_temperature=None)` is a pure function. It has no clock and no
state, so the same arguments always give the same `Decision`. Its inputs are
indoor PM2.5, outdoor PM2.5, the outdoor temperature and, for the
[heat](#heat), that of the room. With a limit for indoor humidity, humidity on
both sides joins them. Only fresh measurements are used; the last temperature of
the room is the one exception, for the heat alone.

The rules, in order. The first that applies decides:

| # | Condition | Verdict | Reason codes |
| --- | --- | --- | --- |
| 1 | One of the three inputs is not fresh | `insufficient_data` | `<input>_missing`, `<input>_stale` or `<input>_invalid` for each |
| 2 | Outdoor PM2.5 ≥ 25 μg/m³, or outdoor temperature < 12 °C | `do_not_ventilate` | `outdoor_pm25_high`, `outdoor_temperature_too_low` (both when both apply, pollution first) |
| 3a | Indoor PM2.5 ≥ 25 μg/m³, outdoor PM2.5 ≤ 15 μg/m³ and not too hot outside | `ventilate` | `indoor_pm25_elevated`, `outdoor_pm25_low`, `outdoor_temperature_acceptable` |
| 3b | Indoor PM2.5 ≥ 25 μg/m³ (outdoor PM2.5 between 15 and 25 μg/m³, or too hot outside) | `no_recommendation` | `indoor_pm25_elevated`, then `outdoor_temperature_too_high` and `outdoor_pm25_moderate`, each where it applies |
| 4 | Indoor humidity at or above its limit, where one is set | See [Humidity](#humidity) | |
| 5 | Otherwise | `no_action_needed` | `indoor_pm25_acceptable`, `indoor_humidity_acceptable` where checked; `<input>_missing`, `<input>_stale` or `<input>_invalid` for what kept the humidity from being checked |

Notes on the order:

- Rule 1 comes first without exception. All three inputs are critical: while
  one of them is missing, stale or invalid, no verdict is given, even when the
  others alone would advise against ventilating. The one case with other inputs:
  where no indoor PM2.5 sensor is selected (`not_configured`) and a humidity
  limit is set, the three humidity inputs take its place.
- Rule 2 does not depend on how clean the indoor air is. With clean indoor air
  and polluted outdoor air the verdict is `do_not_ventilate`, not
  `no_action_needed`.
- Rule 3b exists because the limits leave a gap: between 15 and 25 μg/m³ the
  outdoor air is neither clean enough to recommend ventilating nor polluted
  enough to advise against it. The engine says so instead of picking a side.

### Heat

`HOT` = 30, `HOTTER_BY` = 5, `VERY_HOT` = 35 and `HEAT_RELEASE` = 1, in °C, are
constants in `decision/models.py` and no options. `Δ` is the outdoor
temperature `T` minus that of the room.

| Temperature of the room | Too hot for a new recommendation | Too hot for one that goes on |
| --- | --- | --- |
| Present: fresh and at most 15 min old | T ≥ 30 and Δ ≥ 5, or T ≥ 35 and Δ > 0 | T ≥ 31 and Δ ≥ 6, or T ≥ 36 and Δ > 1 |
| Last valid one, up to 6 h old | T ≥ 30 and Δ ≥ 5, or T ≥ 35 | T ≥ 31 and Δ ≥ 6, or T ≥ 36; against humidity T ≥ 35 |
| None | T ≥ 35 | T ≥ 36 |

`Decision.room_is_present` is the one place that tells the first row from the
second (`ROOM_PRESENT_FOR`); rules, `heat_unchecked` and explanation all ask it.
`SkyLumaContext` decides again when `room_present_until` has passed.

`remember_temperature` in `context/` keeps the last valid temperature, also while
the sensor is unavailable. `SkyLumaContext` holds it in memory and passes it as
`last_indoor_temperature`, marked as stale; the humidity rules never see it. An
old reading is thereby never more permissive than none. Without any reading the
humidity cannot be judged, so from 35 °C on advice against it does not go on with
an old one, also when it began because of PM2.5. `Airing` says which
recommendation goes on: high PM2.5 is a new one where humidity was the reason,
and one that is interrupted does not come back at 35 °C or more until the room's
temperature is known again.

`room_unchecked` is true when ventilating is recommended from 30 °C on although a
selected sensor gives no usable reading, or its last one has expired. Summary and
explanation then say so.

`heat_unchecked` is true when only the missing present reading is in the way: the
outdoor air is clean, indoor PM2.5 or the humidity still calls for ventilating, and
going by the last reading it is less than 6 °C hotter outside (`HOTTER_BY` +
`HEAT_RELEASE`), the limit at which advice that goes on ends for any reading.
`track` then interrupts the recommendation and does not end it. Advice against
humidity goes on down to 5 points below the limit (see below). There the verdict is
`no_action_needed` without a word about the heat, and still only the reading is in
the way, so `for_humidity` says whether such advice is going on.

### Humidity

`VentilationThresholds.indoor_humidity` is `None` unless the user sets a limit,
and then none of this applies. Relative humidity `U` (%) at `t` (°C) becomes
absolute humidity in g/m³:

```text
e = U/100 · 6.112 · exp(17.62 · t / (243.12 + t))   hPa
a = 216.7 · e / (273.15 + t)                        g/m³
```

The first line is equation 4.B.1 of the WMO *Guide to Instruments and Methods of
Observation* (WMO-No. 8), the second the ideal gas law for water vapour. Air
pressure, altitude, place and date play no part. `d` is the indoor value minus
the outdoor one.

| # | Condition, with indoor humidity ≥ the limit | Verdict | Reason codes |
| --- | --- | --- | --- |
| 4a | d ≥ 2 g/m³, outdoor PM2.5 ≤ 15 μg/m³ and not too hot outside | `ventilate` | `indoor_humidity_high`, `outdoor_air_drier`, `outdoor_pm25_low`, `outdoor_temperature_acceptable` |
| 4b | d ≤ −2 g/m³ | `do_not_ventilate` | `outdoor_air_more_humid`, `indoor_humidity_high` |
| 4c | Too hot outside | `do_not_ventilate` | `outdoor_temperature_too_high`, `indoor_humidity_high` |
| 4d | −2 < d < 2 g/m³ | `no_recommendation` | `indoor_humidity_high`, `outdoor_air_not_drier` |
| 4e | d ≥ 2 g/m³, outdoor PM2.5 above 15 μg/m³ | `no_recommendation` | `indoor_humidity_high`, `outdoor_pm25_moderate` |

`airing.for_humidity` is true while a recommendation because of humidity is going
on, also across a missing reading (see [Adaptation](#adaptation)). 4a then also
holds down to 5 points below the limit and to d = 1 g/m³. When it no longer
holds, the situation is judged as if advice had never begun, so the same
readings never give two verdicts in turn. A missing or old reading is never used
itself: until the next one arrives there is no recommendation.

The numbers are product heuristics. 2 g/m³ leaves room for errors of forecast
and sensors, but how large those are differs with place, season and sensor: it
is no measure of forecast accuracy, and no physical minimum for drying a room.

### What a decision holds

A `Decision` holds the verdict, the reason codes (the deciding one first), an
English explanation, the time of the snapshot, the thresholds, and the
input measurements with their value, status, source and times. It also holds
the absolute humidity indoors and outdoors where temperature and humidity are
fresh; without a humidity limit this is reported and does not change the
verdict. Wind and precipitation
are in the snapshot but are not used, because no limits are defined for them.

`SkyLumaContext` evaluates the decision each time it rebuilds the snapshot, so
the recommendation changes when a sensor reports, when a poll finishes, when a
measurement expires and, through the reload, when the options change. It causes
no requests of its own.

The thresholds come from the entry options, except
`outdoor_temperature_adjustment`, which is what feedback has added to the
configured `outdoor_temperature_min`. The cold rule compares against their sum,
and the explanation names the configured value when the two differ.

## Adaptation

`adaptation/` is plain Python. `AdaptationState` is immutable and holds the
configured minimum it was learned on (`baseline`), the learned `adjustment`,
the `ratings` counted since the last change (0 to 2), the number of the
recommendation rated last, the current or latest `Recommendation`, and the log
of changes. Every rule takes a state and returns a new one.

| Rule | Effect |
| --- | --- |
| `track(state, verdict, now)` | Follows the recommendation, see below. |
| `feedback_view(state, now, maximum)` | Says whether a rating is possible and on what: `active`, `previous`, `already_rated`, `expired`, `no_recommendation` or `limit_reached`, with the times of the recommendation and the end of the time to rate it. |
| `recover(state)` | Applied when the indoor air no longer calls for ventilation, see below. |
| `submit_too_cold(state, now, maximum, recommended_at)` | Counts a rating. With `recommended_at` it raises `SupersededError` when another recommendation is the latest by now. The third adds 1 °C to the adjustment, sets the count to 0 and logs the change. Raises `FeedbackError` with the status when it is not `active` or `previous`. |
| `reset(state, now)` | Clears adjustment and count. Logged when the minimum changes. |
| `rebase(state, baseline, now)` | Applied at setup. A baseline that differs from the stored one clears adjustment and count, and is logged when the minimum changes. |

A recommendation is the time during which the verdict is `ventilate`, and it
has a running number. `track` is called after every decision:

- `ventilate` while a recommendation is open changes nothing, so polls and
  sensor reports do not create recommendations.
- `insufficient_data` closes it as resumable. `ventilate` within an hour of
  that reopens the same recommendation; later it starts a new one. This covers
  a sensor that drops out and the first moments after a restart, when the
  indoor sensor has no state yet.
- Any other verdict closes it for good.
- A recommendation because of humidity (`for_humidity`) is also only interrupted
  by `no_action_needed` while the humidity could not be checked, and any
  recommendation while `heat_unchecked` holds. The same hour applies.
- `airing` returns the recommendation that is going on or can resume, which is
  what the engine takes.
- High indoor PM2.5 never continues a recommendation because of humidity. It
  starts one of its own, which then goes on if humidity is left as the reason.
- The hour is `FEEDBACK_WINDOW`: as long as a recommendation can be rated, it can
  also resume. A shorter time would count one episode with a late report as
  several, each announced and each rateable.
- `for_humidity` is stored, and kept when the recommendation ends. A humidity
  sensor that reports late after a restart therefore starts no new one, and
  rated advice against humidity that a reset brings back goes on down to the
  lower limits, as it would have without the rating.
- A closed recommendation can be rated for one hour.
- `recover` marks a closed recommendation as `recovered`, and it never resumes
  then. `Decision.has_recovered` says when: PM2.5 is below its limit and humidity
  does not call for ventilation either. For a recommendation because of humidity,
  humidity has to be below the limits at which that advice ends. A fresh
  humidity below them is enough, whatever is known about the outdoor air; from
  them on the difference in moisture decides. A missing or old reading is no
  recovery: clean PM2.5 alone is enough only where no humidity limit is set or one
  of its sensors was never selected. The verdict cannot tell, because outdoor
  blockers and missing outdoor data are judged before the indoor air.

Rating compares the number of the recommendation with the one rated last, which
is why a recommendation cannot be counted twice, also not after a reload or a
restart. The third rating leaves the count at 0 but keeps the rated number.
`reset` and `rebase` keep it too. Raising the minimum can end the very
recommendation that was rated; if a reset or a lower baseline brings the same
advice back within an hour, `reset` and `rebase` have marked it resumable,
so it continues as the same, already rated recommendation. Not so when it has
`recovered`: bad air after that is another episode. `reset` marks it only
when there is a learned adjustment to remove: otherwise the minimum stays the
same and did not end the recommendation.

The minimum is not raised when the result would be above 40 °C, the upper end
of the range the options accept.

The log keeps the latest 50 changes, each with its time, the previous and the
new minimum and the reason (`too_cold_feedback`, `reset`, `baseline_changed`).
The **Minimum outdoor temperature** sensor shows the latest one.

Only one parameter is adapted, by a fixed step and a fixed count. There is no
model and nothing is inferred from sensor data.

### In Home Assistant

`AdaptationStore` wraps a `Store` with the key `skyluma.<entry id>`, so each
config entry has its own file under `.storage/`. It is loaded before the first
decision, and setup never fails because of it:

| What is found | What happens |
| --- | --- |
| No file | A new state. |
| A file that is not JSON | Home Assistant moves it aside and raises its own repair notice; a new state. |
| A file that cannot be read, has a newer version or lacks Home Assistant's frame | Left untouched. The configured minimum is used, nothing is written, feedback is refused and a repair notice is shown, until the user presses reset, which replaces the file. |
| A valid frame with a damaged state | `AdaptationState.salvage` keeps every part that is valid (a damaged log entry does not cost the learned value); the data as found is copied to `skyluma.<entry id>.damaged`. |

`Store` logs a failed write but does not report it. `AdaptationStore.async_save`
therefore reads the file back and returns whether it holds what was written.
While Home Assistant stops, writes are collected for its final write and are
not read back.

`async_get_store` returns one store per config entry, so loading, writing and
removing share a lock. A write runs in a worker thread and can still be under
way when the entry is reloaded or removed: the reload then reads what was
written, and the removal deletes the file afterwards and refuses later writes.

`SkyLumaContext` handles a rating or a reset under a lock, so presses that
arrive together are handled one after the other. It saves the changed state
first and puts it into effect only when the save is confirmed; then it
evaluates the decision again from the data it already has, without a request.
If the save fails the button raises a translated error, nothing changes and a
repair notice is created; the next successful save removes it. Changes of the
recommendation itself are written in the background as they happen, with the
same notice on failure. After `async_stop` the context neither writes nor
decides nor sets timers, so work that was under way during an unload has no
further effect.

The **Too cold** button rates whichever recommendation is the latest when the press
arrives. The press can be late: on a slow connection, from a page that was in the
background, or from an automation that waited in its queue. The action
`skyluma.rate_too_cold` (`services.py`) therefore names the recommendation by its
`recommended_at`. That is compared under the same lock and in the same step as the
rating is counted, so nothing can begin in between. If another recommendation is the
latest, the call fails and nothing changes. The action takes exactly one *Too cold*
button as its location, asks for the same permission as pressing it, and fails when
the location is not loaded. The card and the blueprint use it, and neither falls back
to the button.

A timer also fires when the hour for rating an ended recommendation is over,
so the **Feedback** sensor changes to `expired` by itself. Entities are written
only when something they show has changed, not on every report of a sensor
that repeats its value.

Changing the configured minimum reloads the entry, and `rebase` discards what
was learned on the old value. An explicit setting therefore always takes
effect as entered. Removing the entry deletes the file, the copy of damaged
data and the repair notice (`async_remove_entry`); unloading or reloading
keeps them.

### Versions and migration

The config entry has version 1 and the stored adaptation state has storage
version 1. Neither has migration code, because nothing stored has changed its
meaning yet. The rules for changes:

- **Adding an optional key** needs no version change when readers treat a
  missing key as its default and ignore keys they do not know. Both sides of
  that hold today: options that are not stored use their defaults, and the
  remembered sensor IDs (`indoor_sensor_ids`) are derived again at setup when
  they are missing. An entry from an earlier release therefore works
  unchanged, and an earlier release ignores the new key. `recovered` and
  `for_humidity` in the stored recommendation were added this way after 0.3.0.
- **Changing or removing a key of the options or entry data** takes a new
  minor version and an `async_migrate_entry` that rewrites it. Home Assistant
  refuses to set up an entry whose major version is newer than the code, so
  the major version only changes when an older release could not work with
  the new data at all.
- **Changing the stored adaptation state** takes a new minor storage version
  and a `Store` subclass whose `_async_migrate_func` rewrites the old form.
  The plain `Store` used today has no such function, so the two must be added
  together with the first version change, with a test that loads a file in
  the old form. A file with a newer major version is already left untouched
  and reported; that path needs no change.
- The learned adjustment, the rating count, the number of the last rated
  recommendation and the log are user data. A migration converts them and
  never resets them; what cannot be converted goes the way of a damaged file
  (`salvage` and a copy of the original).

`tests/test_feedback.py` reads a file as the first release wrote it, kept as a
literal, so a change of the format cannot go unnoticed.

## Units and language

Decisions, options and stored values are in °C. What the user sees follows the
unit system of the instance: the state of temperature sensors is converted by
Home Assistant, and the integration converts the temperatures in the
explanation, in state attributes (which also carry `temperature_unit`) and in
the options form. The learned adjustment is converted as a difference, so 1 °C
is shown as 1.8 °F. A minimum that is submitted as it was shown keeps its
stored value, so converting back and forth cannot pass for a change.

Entity names, states, attribute names and attribute values, messages of refused
feedback, repair notices and the config and options flows are in
`translations`, one file for each language. Home Assistant falls back to English and not
to a language without its region, so `pt-BR.json`, `es-419.json` and `nn.json` are copies
of `pt.json`, `es.json` and `nb.json`.
States, attribute names and attribute values are translated for each user.
Entity names are not: Home Assistant reads them in the language of the instance
when it sets the entities up, so after a change of it they need a reload of the
integration or a restart.
Entity icons are in `icons.json`.

The explanation is a sentence built from the decision, which Home Assistant's
translation files cannot express. Its wording is a catalogue of phrases in
`decision/explanation.py` (`ENGLISH`, registered in `PHRASES` by language
code). `explain()` fills the phrases from the decision; the manager picks the
catalogue of the instance language and falls back to English, also for single
phrases a catalogue lacks. A translation is a module in `languages/` with all the
sentences of one language: those of the decision and of each activity, the credits and
the name of a new place. `languages/__init__.py` lists the modules, and every `PHRASES`
is built from that list. `spoken()` finds the language of a code such as `pt-BR`.
A catalogue also says how the language writes numbers (`decimal_point`, `percent`) and
capitals (`first_letters`, such as the Turkish i, and `capital_inside`, the German nouns
that begin a reason). Since a state
attribute has one value for all users, the language is that of the instance,
not of the person looking. A change of it is shown at once.

Each catalogue falls back by itself: a language that only some of them have is
used there, and the other texts are in English. A template cannot read the
language, so the attribute `text_language` of the recommendation and of the three
activity sensors tells the one their own sentences are in; the blueprints choose their fixed words by it and are English without it.
The card has the words no entity has in `TEXTS` and chooses by the language of
the user. All languages are in the one file, so that a page never has a card without
its words. `credits` there are the beginnings of the sentences in `CREDITS`, by which the
card knows the provider whichever language the server speaks.

To add a language: a module in `languages/` and its line in `LANGUAGES`, a translation
file, its name among the states of `text_language` in every file, its words in `TEXTS`
and in the table `words` of each blueprint. No logic changes. Its expected words also
go into the tables of `tests/test_languages.py` and `tests/test_language_meaning.py`, and its
name into the list in [the card's page](card.md#language).
`tests/test_languages.py` and `tests/frontend/card.test.mjs` compare what is there
with English, and build some hundred sentences in every language.

`Decision.explanation` always holds the English text in °C, for logs,
diagnostics and tests.

### One line under the advice

Each kind of advice also has a `summary` attribute for dashboards and
notifications: one line, from the same catalogue (the phrases beginning with
`brief`). It reads what the rules found and decides nothing. An activity that
is added later follows the same order:

- The advice itself is not in the line. It belongs to the state, and the
  dashboard and the notification have it as headline or title.
- The main reason comes first, because a tile cuts off what does not fit. For
  an activity it is the first hour that gives the level, and in that hour the
  gravest finding. A check that was not made is named here too.
- Then comes a time to act on, else the value behind the reason. "Start by" is
  the last moment that leaves the activity's minimum, never the end of the
  suitable time. A less favourable time for laundry is always called "OK".
- For riding the line has all three where they fit in about 42 characters:
  the reason, its value and the time. The reason is the gravest of all the
  hours a ride takes (`_order`), whichever hour it is in. A gust that is no
  reason is named by its value and never called light. No time is "OK": from
  unfavourable to less favourable it "improves".

### One line about a day

`today_summary` and `tomorrow_summary` of the activity sensors are written for a
message sent ahead (phrases beginning with `day`; `laundry_on()`,
`motorcycle_on()`). `windows_on()` ranks the times of one calendar day at the
location by the rules of all suggested times. `best_*` and `next_*` cannot
stand in for it: the best can be on another day, and the earliest can be a less
favourable time around a favourable one. A day is None when it has no time
worth a message: for laundry none at all, for riding no favourable one, because
less favourable is no statement that riding is advisable. `today_date` is the
date at the location, which a template cannot work out.

The blueprint `good_times_outdoors.yaml` only puts these lines together. It
waits five seconds, because the entities are worked out one second after an
hour or a day begins. A run with the same local date and minute as the last one
is the repeated hour of a change of the clocks and is left out. The tag of its
message is made of the automation's own ID, so nothing else can replace it.

### Laundry that is outside

`bring_in_before` and `bring_in_summary` of the laundry sensor (`first_to_spoil()`,
`bring_laundry_in()`) name the first hour whose rating holds a reason that spoils
laundry. They add no limit of their own. `reasons` and `summary` cannot stand
in for them: an hour that is dark or humid hides the rain that follows.

The blueprint `bring_laundry_in.yaml` keeps nothing itself. That laundry is outside
is the user's toggle, and that it was told is the automation's
`last_triggered`, which Home Assistant keeps across a restart. Its checks are
therefore conditions of the automation and not of an action: a run that they
stop does not count. Laundry is other laundry when the toggle was turned on
after the last run. A restart renews the time of that change as well, so a
warning that still holds is sent once more after it. That is accepted: laundry
hung out before the restart cannot be told from the laundry before it, and a
repeated warning is better than a missed one. The tag is the same, so it
replaces a notification that is still on the phone.

The template trigger fires when its result turns true, not when it is true
already as the automation is set up. Only the start of Home Assistant has a
trigger of its own.

### Units and colours

Wind, visibility and the other values are worded in the units Home Assistant
converts these sensors to in its unit system (`get_converted_unit`), so in
km/h, not m/s. The unit of a single entity can be changed by the user; the
sentences do not follow it, as they belong to no entity. No value is shown on
the other side of a rule's limit: `_number` adds digits until it is not.

The colours are those of `docs/dashboard.md`: green favourable, red
unfavourable, amber in between, blue nothing to do, grey not enough data.
`tests/test_dashboard.py` checks that each recommendation has exactly one
tile for each possible state.

## Configuration and privacy

A config entry stores its source, the server URL if the source is a server,
and the location rounded to two decimals (about 1 km). Rounding happens in the
config flow, so more precise coordinates are neither stored nor sent to either
source. The flow checks the chosen source with one air-quality request before
it creates or changes an entry.

The selected indoor sensors and the five limits are stored as entry options.
Every sensor is optional, in setup and in the options flow alike: a field that
is left empty or cleared is simply not stored. Setup offers sensors in optional
steps after the location, with the same selectors and checks as the options flow;
skipping them stores no options. Limits that are not stored use their defaults. The one for
indoor humidity has none: not stored, humidity advice is off.

The forms of a new location have an optional name, which becomes the title of the entry.
Left empty, it is the name of the home (`hass.config.location_name`) or of the
smallest non-passive zone the picked place lies in, with the lowest free number if it is
taken. For any other place, and for a typed name that is taken, the step `name` follows,
because an error at the top of the long location form can be out of sight.
The device is called "SkyLuma" and the title (`device_name()`), which is the start of
every entity ID; the cards and the dashboard leave the first word out. The home and zones are
read inside Home Assistant. The name of any other place would take a request that gives the
coordinates to a geocoding service, directly or through the server, so there is none.

**Reconfigure → Name** (`reconfigure_name`) changes the title and the name of the device
without loading the entry again and without asking the source, so it works during an outage.
Changing the location keeps the entry's title unless the title is one the flow made up (the
home's name, a zone the stored place lies in or near, a pair of coordinates, or what earlier
versions gave: "Location" in any language with or without a number). Then the
new location's home or zone gives the name, or the user is asked for one.
Entity unique IDs are built from the entry ID and never change, and names the
user gave the device or entities live in the registries and are not touched.
The setup offers the three indoor sensors that can change the advice; pressure
cannot. Only when temperature and humidity are both selected does the step
`humidity` follow, with a switch (`humidity_advice`, never stored) that is off
and a suggested limit. The limit is stored only with the switch on, because a
stored `indoor_humidity_threshold` is what turns the advice on. The options
form has no switch and suggests no value: saving it for another reason would
otherwise turn the advice on.

The options form shows the sensors first and the limits in a collapsed
section; a third section appears while replaced sensors wait for confirmation.
The stored options are flat. The sensors
are not in a section because the frontend shows no error for a field inside
one; for the same reason the one error of the limits is reported for their
section, which then opens.

After a failed check of a source, the forms give the time and the number of
minutes until the same source and location can be checked again
(`async_source_retry_at` reads the existing record; no request, no change to
the policy).

The clean outdoor limit may not be above the polluted one. The options flow
checks each selected sensor against its state and the entity registry: the
entity must exist, its device class must fit the quantity and its unit must
be convertible. A sensor without a state is accepted when the entity registry
describes it.

Diagnostics redact the coordinates and the entry title (which may be the name
of a zone), and the address of a server other than the public one. They
contain the source, the snapshot, the decision, the further sensors'
readings, the plans for laundry, riding and the ventilation conditions, how each endpoint is being reached and which quantities have a
sensor, but no entity IDs.
Of the adaptation they contain the configured and learned values, the count and
the latest change, not the log.

The adaptation state and the readings of local sensors are never part of a
request. Each client has two read-only calls that take a latitude and a
longitude and nothing else.

## Weather entity

`weather.py` shows a `WeatherView`, which `forecast.py` builds from the two
answers already received and the outdoor part of the snapshot of the same
moment. The view is derived from the snapshot and never feeds back into it:
the decision, the health model and the other entities do not know it exists.

### What stands for the present

Temperature, humidity, pressure, wind speed and gusts are the snapshot's own
measurements, so the weather entity and the sensors cannot disagree. The
condition, apparent temperature and wind direction come from the same reading
the snapshot uses (`weather_in_use` in `context/outdoor.py` makes the choice
`evaluate_weather` makes): the current conditions for an hour after the
answer, then the forecast hour that contains the present, nothing after six
hours. Dew point and visibility exist per hour only and always come from the
present hour. The UV index is that of the air-quality hour containing the
present, while that answer may be used (two hours, counted from the older of
the server's fetch time and the arrival).

### Time semantics

Each hourly entry describes the hour starting at its `time`, from either
source. Open-Meteo reports precipitation, its probability, the strongest
gust and solar radiation for the hour *before* a timestamp, so the hour
starting at T gets the values Open-Meteo reports for T + 1 hour. A SkyLuma
server does that before it answers, and `open_meteo.py` does the same for an
Open-Meteo entry (see [above](#open-meteo-as-a-second-source)). Nothing
behind the parsers shifts anything:

| Value of an hourly entry at T | Meaning |
| --- | --- |
| `native_precipitation`, `precipitation_probability`, `native_wind_gust_speed` | The interval from T to T + 1 hour |
| temperature, apparent temperature, dew point, humidity, pressure, wind speed, bearing, condition | The moment T |
| `uv_index` | The moment T: the air-quality entry with the same start time, an instantaneous value |

The outdoor sensors pick the forecast hour by the same rule (`time <= now <
time + 1 h`), so the first forecast entry and the snapshot's precipitation
are always the same hour. An entry is left out once its hour has ended, on
every read, also when no timer has run.

The UV index is an instantaneous value: Open-Meteo's Air Quality API
documents its hourly `uv_index` as the value at the entry's time, not as a
mean over an hour. The entity's own `uv_index` is the value at the start of
the present hour, up to an hour old.

**The weather code is aligned by the source as well.** Open-Meteo's hourly
code is instantaneous for clouds and fog, but for precipitation it describes
the hour *before* its time. A current SkyLuma server and `open_meteo.py`
choose the code of an hour from both entries, by the rule given above. A
server from before that correction leaves the code at its own time, so with
such a server the first wet hour of a shower can show a dry condition and the
first dry hour after it a wet one. The code of a server's answer is mapped as
it is sent and never shifted here, because only the server sees the
provider's sequence and all its consumers must agree.

Remaining ambiguity, passed on as it is: for OpenWeather the provider's
documentation calls the hourly rain "mm/h" without naming the interval, and
a SkyLuma server treats it as the hour starting at the entry.

An hourly entry needs a usable temperature; without one it is left out.
Duplicated times keep the first entry, and gaps stay gaps. The hours after
the 48th (`laterHours`) carry no temperature and are not used.

### Days and time zones

A daily entry is a calendar day at the location (`daily[].date`). Entries
need a valid date and both temperatures, days before today at the location
are dropped, duplicates keep the first, and gaps stay gaps.

The location's time zone is the IANA zone the weather answer names, loaded
once per source without blocking (`coordinator.py`). When the name is missing
or unknown, the answer's `utcOffsetSeconds` stands in. With neither there is
no daily forecast, because when a day begins there cannot be told; the
hourly forecast and the present are unaffected.

The entry's `datetime` is **noon of that date at the location**. The
frontend prints a daily entry's weekday in the viewer's time zone; noon falls
on the provider's date in every zone up to twelve hours away, where the
day's first instant would show the previous day for every viewer west of the
location. The Home Assistant instance's own time zone and `sun.sun` are never
used.

The daily UV maximum is joined by date, and only when both answers draw
their days alike (same zone name or same offset).

### Day and night

`is_daytime` decides from the answer's `daylight` list (and the current
block's sunrise and sunset when the list has no entry for that day): inside a
day's sunrise and sunset it is day; on the location's calendar day, before
sunrise or after sunset is night; a day flagged `midnight-sun` or
`polar-night` is day or night throughout. With no sun times for the day, or
without a time zone outside any known daylight, the answer is "unknown" and a
clear sky gets no condition. A daily entry is a day, except on a polar night.

### Conditions

`conditions.py` holds one table per provider: Open-Meteo's WMO codes, and
every OpenWeather condition ID one by one. OpenWeather's picture stands in
only when an answer has no ID, and its day or night mark is used for a clear
sky. The losses against the providers' vocabularies are listed in the module.
An unknown provider, code or ID gives no condition, and neither does a code
that is not written as one or two digits.

### Telling the entity and its followers

The manager compares the view with the one last shown and calls the weather
entity only when it differs; the other entities are called by their own
comparison. The entity writes its state and sends a forecast to
its followers (`async_update_listeners`) only for the kind, hourly or daily,
that changed. Following a forecast or reading one never refreshes the
coordinator.

## Further sensors

Twenty-three sensors show the other values of the two answers: four in use
on a new location, nineteen disabled until the user enables them. With the
[activity sensors](#activities) a new location has 27 entities in use and 46 at
most. `readings.py` builds one
`Reading` per sensor from the answers already received, beside the snapshot
and for the same moment. Like the weather view, the readings never feed back:
the decision engine, the health model and the other entities do not know
they exist. No request is made for them, and a disabled sensor costs nothing
but its reading.

### What a value can be

| Case | `ValueStatus` | Entity |
| --- | --- | --- |
| A usable number, zero included | `reported` | the value |
| Null, or no forecast hour that contains the present | `not_reported` | `unknown` |
| Something that is no usable value | `invalid` | `unknown` |
| The answer has none for this place or provider | `not_supported` | `unknown` |
| No answer, an answer too old, or one from the future | `no_data`, `stale`, `future_timestamp` | `unavailable` |

The first four are told in the attribute `value_status`. No case is ever
shown as zero, and no zero is made here: a `0` is a number the answer has,
such as pollen inside the area of the model and outside the season, and it is
`reported`. `not_supported` is what the answer itself says, never something
worked out from the coordinates: `availability.pollen.status` is
`unavailable` (every pollen value of the first day is null, as outside the
area of the European CAMS model), or `capabilities.supportsSolarRadiation`
is false. It is given only where the value is also absent: a value that is
there is shown whatever those say, and one that is unreadable is `invalid`.

None of these values is among the measurements `health.py` looks at, so a
place without pollen, or an answer without any of the further members, leaves
**Service status** and the connection sensors as they are.

### Which part of an answer

| Sensor | Read from | Kind |
| --- | --- | --- |
| Apparent temperature, wind direction | the reading that stands for the present, as for the outdoor sensors: `current` for an hour after the answer, then the forecast hour | estimate, then forecast |
| Dew point, visibility | the same, and the forecast hour where `current` has none (Open-Meteo has none): the value at the start of the hour | forecast |
| Precipitation probability, precipitation | the forecast hour: chance and total of the hour from its `time` | forecast |
| Solar radiation | the forecast hour: the mean over that hour | forecast |
| Indices, concentrations, UV, pollen | the hour of the environment answer that contains the present: the model's value at the start of the hour | forecast |
| Pollen level, and `level` of a pollen sensor | `daily[].pollenLevel` of the calendar day at the location | forecast |

Each hour has its own interval before a reading is built, see
[Time semantics](#time-semantics).

Freshness is the snapshot's: the weather values while the weather answer may
be used (six hours), the others while the environment answer may (two
hours), found with the same `weather_in_use` and `air_quality_in_use`.
There is no second policy. Three times must not be confused:

| Time | What it is | Used for |
| --- | --- | --- |
| `fetchedAt` of the environment answer | when the forecast was obtained | the age of that answer: counted from the older of it and the arrival, so a cached answer is not taken for new |
| Arrival of an answer | when the integration received it | the age of the weather answer, which has no fetch time; the `*_last_update` sensors |
| `valid_from` of a reading | the time the value is for: start of the forecast hour or of the day; the arrival for an estimate of the present | shown as an attribute only; never used to judge freshness |

An answer past its limit makes its sensors `unavailable` even if it still has
a forecast hour for the present, and a recent answer without such an hour
gives `not_reported`.
The day of a pollen level is counted in the time zone the environment answer
names, or, when Home Assistant does not know that zone, by the answer's
offset from UTC; without either there is no level. `Readings.next_change_at`
is the next hour, midnight at the location or the end of an answer's use,
and the manager's one timer includes it.

### Pollen level

`_pollen_level` gives the level of the day from the levels of alder, birch,
grass, mugwort and ragweed (`LEVELLED_POLLEN`). Olive has no level, and a
type the answer may gain one day is not counted. The rules are the table
under [Pollen level](entities.md#pollen-level); "is no level" there is
`PollenDay.malformed`, which holds all five when `pollenLevel` is no object.

A level is never the highest of a part of the five, so `none` is never said
of types nothing is known of. The attributes of each type, and the grains
and `level` of each pollen sensor, are told as far as they are known in
every case.

### What is written

A further sensor is written when what it shows has changed, and only then:
its reading, for a weather value also the provider (the source it names),
for a temperature also the temperature unit of the instance. The manager
compares these per sensor after every rebuild, which also follows
Home Assistant's `core_config_updated` event; so a change of the unit
system or of the provider is shown at once, without a request and without
writing any other sensor. Units other than temperature are in the entity
registry and Home Assistant's: it converts them, keeps a unit the user
chose, and writes the sensor itself when the registry changes.

### Limits

Every member but the European AQI is read leniently and bounded where it is read, as
described under [SkyLuma API](#skyluma-api). The upper limits of the European AQI, the UV
index and the visibility are applied in `readings.py`. A reading additionally remembers which
optional members were there but unreadable (`malformed`), which is the
difference between `invalid` and `not_reported`.

| Value | Accepted |
| --- | --- |
| Apparent temperature | −120 to 80 °C |
| Dew point | −120 to 60 °C |
| Wind direction | 0 to 360° |
| Visibility | 0 to 1 000 000 m |
| Solar radiation | 0 to 2000 W/m² |
| Precipitation probability, precipitation | the snapshot's ranges: 0 to 100 %, 0 to 500 mm |
| European and US AQI | 0 to 5000 |
| UV index, UV index clear sky | 0 to 30 |
| Concentrations | 0 to 1 000 000 μg/m³ |
| Pollen | 0 to 1 000 000 grains/m³ |
| Categories, main pollutant, pollen levels, availability | one of the known codes, as text; anything else is unknown |

The limits keep out what cannot be a value; they are far beyond anything
observed. Codes are written with underscores in states and attributes
(`very-poor` becomes `very_poor`).

### Entities

`SkyLumaReadingSensor` shows one reading. The manager compares every reading
with the one last told and calls only the sensors whose own reading differs,
through a list of listeners per sensor that is separate from those of the
weather entity and of the other entities. An estimate of the present is
as of each answer (`valid_from`), so such a sensor is written with every
weather answer; a forecast for the hour is written when the hour or the
value changes.

Device and state classes follow Home Assistant's own tables: `aqi` without a
unit, the gas classes in μg/m³, `wind_direction` with `measurement_angle`,
`irradiance`, `distance`, `temperature`. The precipitation of the hour has
the class `precipitation` and no state class: it is neither a measurement of
a moment nor a total that only grows. Dust, the UV indices, the chance of
precipitation and pollen have no device class; the pollen level is an
enumeration.

## Activities

`activities/` judges an activity from the hourly forecasts: drying laundry
outside, riding a motorcycle and, by the outdoor air alone, ventilating. It is plain Python, takes the answers already
received and asks for nothing. Like the weather view and the further sensors
it is built beside the snapshot, for the same moment, and never feeds back:
the ventilation decision, the adaptation and the health model do not know it
exists. Nothing of it is stored, and it has no options. Each activity has a
module with its own rules and limits; reading the forecast, choosing times,
rating starting now and the attributes are shared.

### Same rules as the web application

The rules, limits and the way times are chosen are those of the Activity
planner of the SkyLuma web application, with its default settings:

- `conditions.py` holds the application's weather types and tables. They keep
  apart what Home Assistant's conditions merge (freezing rain, sleet,
  squalls, smoke, dust, ash, tornadoes), so `conditions.py` of the weather
  entity is not used here.
- `laundry.py` rates one forecast hour: unfavourable when any rule says so,
  otherwise unknown when needed data is missing, otherwise the worst of its
  rules. Optional data that is missing leaves its rule unchecked and is
  named. The limits are constants at the top of the module;
  [Laundry drying](laundry.md) lists them.
- `motorcycle.py` does the same for riding; [Motorcycle riding](motorcycle.md)
  lists the limits and what each rests on.
- `plan.py` turns rated hours into suggested times: runs of favourable and
  less favourable hours of the minimum length, ended by anything else, by a
  gap and by the hours from 22:00 to 06:00; ranked favourable first, then
  longer, then earlier; three kept. The earliest of all of them is kept
  beside the three (`Plan.earliest`, the `next_*` attributes), taken before
  the list is cut: the application shows no such value, so its list and
  ranking are untouched.

`laundry_parity.json` and `motorcycle_parity.json` in
`tests/fixtures/activities/` hold generated forecasts with the answers of the
application's own engine, at the revision each file names.
`tests/activities/test_application_parity.py` requires the same hours, findings
and times from this code. The fixtures are made by running that engine and are
never made from the code under test.

What differs, on purpose:

| | Application | Integration |
| --- | --- | --- |
| Starting now | Shown as a time "now until …" among the others | The sensor's state, see below |
| Settings | Limits, minimum length, night hours and hay fever can be changed | The defaults, fixed; pollen is not read |
| A value outside what a forecast can mean | Used as it is | Counts as missing (`plausible()` of the snapshot, the parser's bounds) |
| Day and night | From the answer's `daylight` list and the named zone or offset | `is_daytime()` of the weather entity: also today's sunrise and sunset of the current conditions, and a sunrise and sunset that enclose the moment when the zone is unknown |
| Forecast in use | Its own notion of an out-of-date forecast | `weather_in_use()`: six hours, as for the weather entity |
| Time zone unknown | The browser's zone tells the night | The zone of the Home Assistant instance |
| Rule kinds (safety, practical, comfort) | Shown | Not kept; [Motorcycle riding](motorcycle.md#where-the-limits-come-from) names them |
| Riding | | Several differences, each with its reason, in [Motorcycle riding](motorcycle.md#where-it-differs-from-the-application). `divergence()` in `tests/activities/parity.py` finds each in the forecast; an hour rated otherwise for any other reason fails the test |

### Starting now

The application lists times; a sensor needs one state. `plan.py` rates starting
now from every forecast hour that begins before the minimum has passed, counted
from the present moment: for laundry four hours on the hour, five otherwise;
for riding one or two. A known obstacle in one of them, or for laundry an hour
of the night, makes it unfavourable; otherwise missing data, a gap in the
forecast or a forecast that ends too soon makes it unknown; otherwise it is as
good as the worst of those hours. For riding an hour of the night is no
obstacle by itself (`any_hour`): the weather at 23:00 is what it is, and
darkness already lowers the hour. Times are suggested by day only for both.
This is the level of the best time the application would offer from now on,
when it offers one. The present hour alone is kept beside it
(`current_conditions`), so that a favourable hour before rain is not mistaken
for a time to start.

### Time

A plan holds no "now": its times are the starts of forecast hours. It changes
when a forecast hour begins, the forecast's six hours of use end or a new day
begins at the location (the texts name days, and midnight lies inside a
forecast hour where the offset from UTC is not a whole hour), and
`ActivityPlan.next_change_at` names that moment. For riding and the ventilation
conditions the end of the air-quality answer's two hours is one too. The manager adds it to the moments
it wakes up for, so the sensor follows the clock between answers without a
request. The minimum is strict, so a run of exactly four hours is a time to
start only at the very moment its first hour begins. A plan made at exactly
such a moment, or in the last moment of the forecast's use, is therefore due
again at once: `next_change_at` is that same moment, and the manager, which
acts one second after a change is due, works it out once more and then waits
for the next hour. Hours are compared as instants; the location's time zone is
only used for the hours of the night, the calendar day of the sun times and the
wording, so a change of the clocks needs no special case. A time the clock
shows twice is written with its zone name.

### Outdoor air for ventilating

`ventilation.py` is not from the web application. It reuses the forecast hours,
the planner and the wording, and differs in this:

- **It feeds nothing back and reads no indoor sensor.** The decision engine does not
  know it. It takes the engine's `VentilationThresholds`, so options and
  learned minimum are the same, and for the present hour the snapshot's own PM2.5
  and temperature. A favourable hour therefore never meets advice that is held
  back by PM2.5, cold or heat outdoors; a test goes through the combinations.
- **The state is the present hour alone** (`_present()`), because a window can be
  closed at any moment.
- **`best_*` and `next_*` are favourable times only.** Cold is less favourable, not
  unfavourable: otherwise a cold winter would have no time for months. So that it
  cannot be mistaken for advice, such a time is only in the line about its day,
  labelled and with its reason.
- **Hours of the day are whole ones** (`by_day()`): an hour from 21:30 to 22:30 is not
  suggested. Laundry and riding go by the start of the hour, like the application.
- **Without a favourable time a day has its best two hours** (`times_on()`, from
  the runs `spells_on()` gives). The longest run, which the planner ranks first,
  would be the whole cold day.

### Entity

`ActivitySensor`, one for each activity, is an enumeration of the three levels;
without enough data its state is Home Assistant's `unknown` and the reasons say
why. It is never unavailable. The manager compares the plan, the provider and
the unit system with what was last told and calls only the sensor concerned,
through the same per-sensor listeners as the further sensors. `summarize()`
gives the attributes and the diagnostics the same values. The explanation
follows the unit system (°C or °F, km/h or mph, mm or in, m or ft) and is not
recorded; the same holds for the summary and the lines about a day.

## Dashboard cards

`www/skyluma-card.js` is one file of plain JavaScript without a library or a
build step. `card.py` serves it and has every page load it, as Home
Assistant's guide for integrations describes. It is a part of the integration, so
card and integration always have the same version.

- The file is registered in `async_setup`, once per run. Its address has the
  integration's version, so browsers fetch it again after an update.
- Pages are told to load it at the very start of an entry's setup, before the
  source is asked. A card without its code is an error on the dashboard; with it
  the card can say that there is no data at the moment.
- This ends when the last entry is removed, not when one is unloaded. A page
  opened during a reload would otherwise be without the card.

### Principles

- **The integration decides, the card shows.** The card compares no value with a
  limit, works out no age and keeps no copy of a rule. It never reads a sentence to
  find out what to do: `summary`, `explanation`, `today_summary` and
  `tomorrow_summary` are shown as they are.
- **No entity IDs.** A location is a device. The card finds its entities in
  `hass.entities` by `platform` and `device_id`; their role is the
  `translation_key`. A role can be missing, because every entity can be disabled.
- **Words come from Home Assistant** (`formatEntityState`,
  `formatEntityAttributeValue`, `formatEntityAttributeName`,
  `formatEntityName`), except for the few in `TEXT`.
- **Two styles, one description.** `describe()` turns the states into what is
  said and offered. The styles only put the same parts together differently.
- **What stays is not replaced.** `render()` gives the HTML of the whole card, and
  `update()` changes the page only where it differs. A browser sends no click for a
  button that is replaced while it is held down, and the focus would be lost.
- **A press is about one recommendation.** The button carries its `recommended_at`.
  If another one begins during the press, the button is a new one and nothing is
  sent. A touch clicks what is under the finger at the end, so the card also
  remembers what the button was about at the beginning, until the next click. What
  is sent names the recommendation as well, because the page can be behind.
- Of Home Assistant's own elements only `ha-card` is used, because the others can
  change in any release.

### What the card relies on

Renaming one of these, or changing what it means, breaks the card.

| Entity (translation key) | Used for |
| --- | --- |
| `ventilation_recommendation` | State; attributes `summary`, `explanation`, `indoor_sensor_problem`, `indoor_pm25`, `outdoor_pm25` and `outdoor_temperature` with `…_status`, `outdoor_pm25_kind`, `weather_provider` |
| `laundry_drying`, `motorcycle_riding` | State; attributes `summary`, `explanation`, `today_summary`, `tomorrow_summary`, the translation of `current_conditions` for "not enough data" |
| `ventilation_conditions` | State; attributes as for laundry and riding. In place of the advice while `indoor_sensor_problem` is `not_configured`, otherwise its two days are among the details of the advice. While the advice is `ventilate` and this is `less_favourable` or `unfavourable`, its state, `summary` and `explanation` are shown as a warning and the advice is amber |
| `feedback_status` | State; attributes `ratings`, `ratings_needed`, `recommended_at` |
| `too_cold` | Names the location in `skyluma.rate_too_cold` |
| `min_outdoor_temperature` | State, shown after the rating that raised it |
| Every entity of the location | `attribution`: which provider the weather is from, where `weather_provider` is not told |

Whether a rating counts is told by `feedback_status` alone: `active` and
`previous` mean yes. The `too_cold` button is no sign of it. It is available
whenever the integration is, and answers a press that does not count with a
message.

`indoor_sensor_problem` is empty unless the advice waits for an indoor
reading. Then it says why the reading cannot be used: `not_configured` when no
sensor was ever selected, otherwise what is wrong with the selected one, such as
`unavailable`, `too_old` or `entity_removed`. The values are those of `Reason` in
`context/models.py`. If several readings are waited for, a sensor that was never
selected comes first. `indoor_pm25_status` cannot tell these apart: it is `missing`
for both.

The credit follows from what the card shows. The ventilation advice holds outdoor
values but no `attribution`, so outdoor PM2.5 is always credited to Copernicus
CAMS and Open-Meteo, the only source there is.

The provider of the weather is `weather_provider`: `openmeteo`, `openweather`, the
name another server gives, or empty without usable weather. The attribute is
missing when the ventilation entity is disabled. The card then recognises the
provider by how the `attribution` of any other entity begins; `WEATHER_SOURCES`
holds these beginnings in every language, and a test compares them with `attribution.py`.

| Source | What it asks for |
| --- | --- |
| [Open-Meteo](https://open-meteo.com/en/licence) | A link, the licence (CC BY 4.0), and that the data was changed |
| [CAMS](https://open-meteo.com/en/docs/air-quality-api), through Open-Meteo | Its name. The full Copernicus notice is in the README |
| OpenWeather ([FAQ](https://openweathermap.org/faq), [guide](https://openweathermap.org/guide), [brand](https://openweather.co.uk/brand_guidelines)) | "Weather data provided by OpenWeather", a link, the logo, and the licence (ODbL) |

The two OpenWeather logos are in `www/`, with their origin in `NOTICE.md`. They
are served by Home Assistant itself, and a browser fetches one only when it is
shown. The negative one is for a dark theme.

### The weather, the air and the full card

`PageCard` is the page of the [ready-made dashboard](#ready-made-dashboard) as a card.
`WeatherCard` and `AirCard` are the same class with one of its `GROUPS`. There is one
description of the page, `buildLocations()`, for the dashboard, the view and these cards,
so they cannot differ. The cards inside are Home Assistant's own and the recommendations card,
made through `window.loadCardHelpers()`, which custom cards commonly use for this.

- **Columns by the card's own width** (`columnsIn()`), with the sizes of Home Assistant's
  sections. The conditions on `view_columns` in the description are answered with
  that number (`isVisible()`), because inside a card nobody else does.
- **An element stays while it is shown.** Each is kept by location, type, entity and forecast.
  A new one would close what was opened and subscribe to its forecast again. The
  recommendations get new settings through `setConfig()`; other cards are made again
  when their own settings change. A new value makes nothing.
- **No request and no poll.** The cards read the states the page has. A forecast
  comes from the weather entity through Home Assistant's subscription.
- **Examples.** In the list of cards, and beside the settings of the recommendations, one of
  several locations is shown when none is chosen, with its name above it (`findExample()`). It
  cannot be used there, and nothing about it is stored. In the list, the full card is drawn small.
- On a Panel view Home Assistant takes the frames of cards away, so there the card gives
  them back to the cards inside.

## Ready-made dashboard

The dashboard is what Home Assistant calls a
[dashboard strategy](https://contributors.home-assistant.io/frontend/custom-ui/strategy/):
code that writes the configuration of a dashboard each time a page opens it. It is
in `www/skyluma-card.js` beside the card, so one file brings both and
`card.py` needs nothing more. Stored is only this:

```json
{"strategy": {"type": "custom:skyluma", "card_style": "tiles", "riding": false}}
```

- `ventilation`, `laundry` and `riding` are the options of the card, and are passed
  on to it. Only `false` is stored, so a dashboard without them shows everything.
  They change nothing outside this dashboard. With all three off there is no card.
- `buildDashboard()` makes the views from `hass.entities` and `hass.devices`. It
  asks nothing. Without the registries it holds only the card, which says that it waits,
  and `shouldRegenerate()` asks for the dashboard once they are there. A location
  whose device is still missing has a neutral heading.
- **What a user may not see** is left out. Home Assistant sends everybody the whole
  registry, but only the states they may read, and once it runs every enabled entity
  has a state, `unavailable` at least. So `isDenied()` takes an entity without a
  state for out of reach only if the user is no administrator and Home Assistant is
  `RUNNING`. Before that it may be late. Home Assistant writes a
  strategy dashboard anew when it reaches `RUNNING`. The card uses the same rule to say
  *no access* instead of asking to wait.
- **Until Home Assistant runs**, a location without any state may be late or out of
  reach. A user who is no administrator then gets its card alone, which says that it waits,
  without the name (`isUncertain()`). Native cards would name it in their warnings. Once
  a state arrives, the card has the name and the advice. An open page
  keeps the locations it showed while Home Assistant last ran.
- **Hidden is not out of reach.** *No access* is said only if the user may see none of
  the entities the dashboard can show. If the settings hide what they may see, the
  location says that nothing is currently shown for it. Only an administrator is told
  what to change. The card makes the same difference.
- **One view with all locations.** Home Assistant keeps the open view by its
  position in the list. With a view for each location, removing one would
  show the next location in its place, under the old address.
- A heading as wide as the view starts each location, so what belongs to one is
  never beside another. With several locations it has a background, an option
  of Home Assistant's sections. The order is that of `created_at` of the devices.
- The air quality stands in its section twice: below the weather for one or two
  columns, and in a column of its own for three. Conditions on `view_columns`,
  as in Home Assistant's own Overview, show one of them. **Take control** keeps
  both.
- Outdoor PM2.5 is shown once: by the ventilation advice while that compares it with
  indoors (`compareAir()`), or else by a tile. Without an indoor value the advice has no
  comparison, so its being on the page is not enough. The full card is drawn again with
  every new value and leaves the tile out (`showsOutdoorAir()`). A dashboard or a view is
  not, so there the tile has a template condition (`whileNotInAdvice()`);
  `test_pm25_is_on_the_dashboard_once` keeps the two in agreement. The switch `pm25` is for
  the tile alone. The UV index begins with its category, because its unit repeats
  the name and large text would cut the category off.
- `shouldRegenerate()` compares what was generated last with what would be now. The registries
  change for every integration, and a new configuration closes what was opened.
- Home Assistant waits five seconds for the file and then shows an error. If the
  file comes later, `shouldRegenerate()` asks for the dashboard at the next
  change of any state, which replaces the error.
- The card names the sources of what it shows. Riding holds both, laundry the weather,
  and ventilation each one while it has a value from it. For the others a Markdown
  card has the same credit, written by the same function (`nameSources()`), so that each
  source, link and licence is there once. Its template tells from the `attribution` of the
  entities that have a value whose data it is and whether SkyLuma changed it, and is empty
  without one. The weather entity's `attribution` also names the source of the UV index,
  which the weather card does not show and the credit leaves out. The weather is credited until it is unavailable, because its card shows values also
  while the condition is unknown. The links and licences follow the providers that are
  named, and OpenWeather's logo follows the theme. `shouldRegenerate()` asks for the
  dashboard when a logo of the other theme begins to be shown, after a change of the theme
  or of the weather, and not for a theme alone (`showsLogo()`). The credit is `text_only`, so an empty one has no box. With `show_empty: false` Home
  Assistant would take it off the page and end its template, and the credit would not
  come back with the data. Its template asks for each source by itself, and whether the card names it at
  the moment: without weather riding has no attribution, though the air has values. Home
  Assistant renders the template strictly and the Markdown card shows no error, so
  `tests/test_credits.py` renders what the script writes in the same way.
- `configRequired` makes Home Assistant ask for the settings before it creates the
  dashboard; the pencil opens the same editor later. A strategy has no ready form as a card
  has, so the editor is an element of its own with plain radio buttons and checkboxes.
- The preview has the first location with one of the chosen recommendations, and
  names it. It moves to the next one when that is gone, because no location is chosen
  here. A card with a chosen location never does.
- An open page does not learn of a new script. The frontend does not use the
  subscription Home Assistant offers for it. So the setup of the first location ends with
  a sentence that asks to load the page again (`card_is_loaded()`).

### As a view

`ll-strategy-view-skyluma` is a
[view strategy](https://contributors.home-assistant.io/frontend/custom-ui/strategy/) with the
same `buildLocations()` and `shouldRegenerate()`. It gives no title and no path, which
belong to the view the user made. It takes `device_id` and every setting of the full card;
the dashboard ignores `device_id`, because its locations are all of them.

Home Assistant 2026.12 offers custom strategies for dashboards when one is added, but not
for views, and calls no editor for them. Its dialog for the settings of a view does
not keep `strategy`. So a view is written in the raw configuration editor, and the way
without YAML is the full card on a Panel view.

### What it relies on

Besides the roles of the card it relies on the translation keys `european_aqi`,
`us_aqi`, `outdoor_pm10` and `uv_index`, the attribute `category`, and on the weather entity
being the only one in its domain.

## Testing

The context snapshot, the decision engine and the adaptation rules are tested
as plain Python (`tests/context/`, `tests/decision/`, `tests/adaptation/`),
including the exact freshness, threshold and time-window boundaries. So are the
parsers and what is worked out from an answer, such as `tests/test_models.py`,
`tests/test_forecast.py` and `tests/test_health.py`. The tests of entities, forms,
storage and blueprints run inside a Home Assistant test instance.

Tests use Home Assistant's own `pytest-homeassistant` package. HTTP is mocked
with recorded SkyLuma and Open-Meteo answers (`tests/fixtures/`), except for
three tests that use a server on the local machine: one streams an answer in
several chunks, the others record the requests they receive, for each
source. Real network access is disabled in tests.

The further sensors are tested as plain Python in `tests/test_readings.py`
(every case a value can be in, the limits, hour and midnight changes) and in
Home Assistant in `tests/test_reading_sensors.py` (which entities there are,
what is written and asked, two locations, outage and recovery).
`tests/inventory.py` holds the expected entities of a location.

The activities are tested as plain Python in `tests/activities/`: the hour
rules at their limits, the suggested times, starting now, time zones and
changes of the clocks, the wording, and the comparison with the web
application's answers. `tests/test_laundry_sensor.py` and
`tests/test_motorcycle_sensor.py` test the sensors in Home Assistant: states
and attributes, following the clock without a request, an old forecast, both
sources and the unit system. `tests/test_good_times_blueprint.py` runs the
daily message: either day at any time of the day, silence, zones, changes of the
clocks, restarts and several locations. `tests/test_bring_laundry_in_blueprint.py`
runs the warning to bring laundry in: when it comes, that it comes once, and the
toggle. The automations of the two pages are run as they
are written there.

The dashboard card is tested in `tests/frontend/card.test.mjs` with the test
runner that comes with Node, without further packages: what is said and offered
in every state, that both styles say the same, the element on a small
stand-in for a page, what the ready-made dashboard and the view consist of for any set of
locations and entities, and that the other cards show the same at every width and keep
their elements. `tests/test_card.py` runs these tests as a part of
pytest and tests how the file is served. Without Node they are skipped, except on
a build server. How the card looks and what the visual editor does is checked in
a real Home Assistant.

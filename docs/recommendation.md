# Ventilation recommendation and feedback

How the recommendation is decided, how "too cold" feedback changes it, and
which indoor sensors and limits it uses. For installation and a first
overview see the [README](../README.md). Whether the outdoor air suits ventilating,
now and later and without an indoor sensor, is told by
[Ventilation conditions](ventilation-conditions.md).

## Ventilation recommendation

### Which readings are required?

SkyLuma needs usable outdoor PM2.5 and temperature readings. If you select
an indoor PM2.5 sensor, its reading is also required, even when humidity
advice is enabled. If you leave that sensor unconfigured, you need an indoor
humidity limit, indoor temperature and humidity readings and outdoor humidity
data. Missing, invalid or outdated required readings give *Insufficient data*.

Indoor readings and outdoor air-quality data normally count for up to two
hours. The weather forecast can be used for up to six hours. The [heat](#heat)
check has separate rules for the age of an indoor temperature reading.

### What the states mean

This table shows the default limits for a new recommendation. You can change
the PM2.5 limits and minimum outdoor temperature under **Configure**.
The [heat](#heat) and [humidity](#humidity) sections explain when advice
already in progress continues.

| State | When |
| --- | --- |
| Insufficient data | A required reading is missing, invalid or outdated, or neither source of indoor advice is configured. |
| Do not ventilate | Outdoor PM2.5 is at least 25 μg/m³ or the temperature is below the effective minimum (initially 12 °C). Opening the windows can also be discouraged when it would make a humid room wetter or too warm. |
| Ventilate briefly | Indoor PM2.5 is at least 25 μg/m³, outdoor PM2.5 is at most 15 μg/m³ and the temperature is suitable. High humidity can also trigger this advice when opening the windows would help dry the room. |
| No recommendation | Indoor PM2.5 is high but outdoor PM2.5 is above 15 and below 25 μg/m³, or it is too hot to ventilate despite high indoor PM2.5. Humidity advice can also be inconclusive. |
| No action needed | No available indoor reading calls for ventilation, and outdoor pollution and cold do not rule it out. If humidity could not be checked, the explanation says so. |

After checking the required readings, SkyLuma checks outdoor pollution and
cold first. High indoor PM2.5 takes priority. If indoor PM2.5 is below its
limit or the sensor is unconfigured, SkyLuma checks humidity when enabled.

Temperatures in the explanation, in the attributes and in the options are shown
in the unit of your Home Assistant (°C or °F). Limits are stored and compared in
°C.

The sensor's attributes explain the decision: `summary` is the deciding factor
in a few words, such as "High indoor PM2.5 · 40 μg/m³", for dashboards and
notifications; `explanation` is a sentence such
as "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), outdoor PM2.5
is forecast at 8 μg/m³ (at or below 15) and the outdoor temperature is estimated
at 18 °C (at least 12)."; `reasons` lists the factors as codes; the remaining
attributes give the values used, their status and the limits:

- **Status**: `indoor_pm25_status`, `outdoor_pm25_status`, `outdoor_temperature_status`
  and `indoor_humidity_status` are `fresh`, `stale`, `missing` or `invalid`.
- **`indoor_sensor_problem`** says why an indoor reading that the advice waits for cannot
  be used, such as `not_configured`, `unavailable` or `too_old`. It is empty otherwise.
- **`min_outdoor_temperature`** is the minimum in use, with what was learned from feedback.
- **`weather_provider`** is `openmeteo`, `openweather` or the name another server gives. It
  is empty without usable weather.

Both texts, `explanation` and `summary`, are in the language of Home Assistant itself, if it is [one of SkyLuma's](card.md#language),
and in English for any other; `text_language` tells which, such as `en` or `de`. Entity names
follow the language of Home Assistant itself as well; translated states and
attribute labels follow the profile of each user.

The **Ventilation reason** sensor holds the deciding factor on its own, for
dashboards and automations.

The recommendation also reports the absolute humidity outdoors and, where
indoor temperature and humidity sensors are selected, indoors; a *Ventilate
briefly* explanation because of PM2.5 then compares the two. Without a limit
for indoor humidity it does not change the recommendation. Wind and rain are
not considered.

## Heat

SkyLuma does not recommend ventilating while it is too hot outside compared
with the room. There is nothing to set. It helps to select an indoor
temperature sensor, because what counts is the difference.

| Temperature of the room | Too hot outside |
| --- | --- |
| Known | From 30 °C (86 °F) when it is at least 5 °C (9 °F) hotter than the room, and from 35 °C (95 °F) when it is hotter than the room at all |
| Not known | From 35 °C (95 °F) |

Once ventilating is recommended, each of these limits is 1 °C (1.8 °F) higher,
so that the advice does not end and return with every small change.

What you read then depends on why ventilating was considered:

- **High indoor PM2.5:** *No recommendation*. Two things are at odds, smoke
  inside and heat outside, and both are named. A window that is open for a
  few minutes lets in little heat; whether it is worth it is for you to decide.
  Stopping the source helps in any case, and so does an extractor hood or an
  air cleaner.
- **High indoor humidity alone:** *Do not ventilate*. Drying can wait for a
  cooler hour.
- **Neither:** *No action needed*, as on any other day. Heat alone is never a
  reason to ventilate or to warn.

When it is cooler outside than in an overheated room, the heat does not hold
advice back, however hot it is. SkyLuma does not recommend ventilating to cool
the home.

The numbers are rules of thumb of this integration and no health limits.
[WHO](https://www.who.int/news-room/fact-sheets/detail/climate-change-heat-and-health)
and the
[US EPA](https://www.epa.gov/emergencies-iaq/extreme-heat-and-indoor-air-quality)
advise closing windows while it is hotter outside than inside, and the EPA adds
that some ventilation may still be needed. Neither gives a temperature for
airing a room briefly.

What to know about the limits:

- **Without an indoor temperature sensor** a cooled home can still be advised to
  ventilate up to 35 °C outside.
- **When the sensor has not reported for 15 minutes**, the room may have been
  cooled meanwhile. Its last temperature is then used for up to six hours to hold
  advice back. It cannot make advice begin from 35 °C on, or keep it going from
  36 °C on (from 35 °C on for advice against humidity). With a sensor that reports
  every hour, advice in such heat therefore pauses until the next report. After
  six hours, or after a restart with the sensor unavailable, the temperature
  counts as not known.
- **When the selected sensor gives no reading** and ventilating is still
  recommended from 30 °C outside on, the summary says so, as in "Indoors: PM2.5
  40 μg/m³ · Temp. unknown". Check yourself whether the room is much cooler than
  it is outside before you open a window.
- **The outdoor temperature is an estimate** for the area, and one sensor stands
  for the whole home. A sunny wall or a street can be hotter.
- **Cool cellars:** a cellar at 18 °C is not advised to ventilate at 31 °C
  outside, not even in dry air. Cooler hours do as well.

## Humidity

Humidity can be a second reason to ventilate. It is off until you turn it on
during setup, which asks when you select both sensors, or set
**Indoor humidity limit** under **Configure**. It is off
again when you clear that field. It needs an indoor temperature and an indoor
humidity sensor. 60 % is a common choice; a room that is always above your
limit, as in many humid climates, needs a higher one to be of use.

What counts is the water the air holds, in grams per cubic metre, and not the
relative humidity outdoors: cold air at 90 % can hold far less water than a
room at 60 %, and warm air at 60 % far more. SkyLuma calculates it from
temperature and relative humidity on both sides.

PM2.5 and the outdoor temperature come first, exactly as without the limit.
Only when neither of them decides, that is when indoor PM2.5 is below its limit
or no PM2.5 sensor is selected, and indoor humidity is at or above your limit:

| Outdoor air holds | Recommendation |
| --- | --- |
| at least 2 g/m³ more water | Do not ventilate |
| about as much, less than 2 g/m³ less | No recommendation |
| at least 2 g/m³ less, but outdoor PM2.5 is above 15 μg/m³ | No recommendation |
| at least 2 g/m³ less | Ventilate briefly |

While it is [too hot outside](#heat) the answer is *Do not ventilate* in every
row.

Once ventilating is recommended because of humidity it stays so until indoor
humidity is more than 5 points below your limit (below 55 % for a limit of 60 %), or the
outdoor air holds less than 1 g/m³ less water. Otherwise the advice would end
and return with every small change.

The 2 g/m³, the 1 g/m³ and the 5 points are choices of this integration and
cannot be changed. The 2 g/m³ allow for the uncertainty of forecast and sensors;
ventilating dries a room with a smaller difference too, only less surely.

- **Without a PM2.5 sensor** humidity alone decides, and the explanation says
  that indoor PM2.5 is not measured. A PM2.5 sensor that is selected but silent
  still gives *Insufficient data*.
- **When the humidity cannot be checked**, because a reading is missing or
  outdated, PM2.5 decides alone. *No action needed* then says "Humidity not
  checked", and the explanation names the reading. Without a PM2.5 sensor there is
  nothing left to decide on, and the state is *Insufficient data*.
- **The minimum outdoor temperature is shared.** "Too cold" on a recommendation
  because of humidity raises the same minimum. In a cold climate the default of
  12 °C holds back this advice for most of the winter, when outdoor air is
  driest; lower it if you air briefly in the cold.
- **It is no mould protection.** Mould depends on the humidity at cold
  surfaces, which a sensor in the room does not measure.

### Sensors that report rarely

A reading of an indoor sensor counts for two hours, so a sensor that reports
every hour is enough. After that it is no longer used. Without a current PM2.5
reading the state becomes *Insufficient data*. When only the humidity cannot be
checked, PM2.5 decides alone, and *No action needed* says "Humidity not checked".
If no PM2.5 sensor is selected and humidity alone decides, a missing humidity or
temperature gives *Insufficient data* as well.

The two hours also hold for the indoor temperature that the humidity is
calculated from. Only in [great heat](#heat), where an unknown temperature
would hold the advice back, does it take one from the last 15 minutes to allow it.

When a reading goes missing during a recommendation, the next one continues the
same recommendation if it comes within a further hour. It is announced once and
can be rated once. A reading that says the air is fine ends it, and high values
after that are a new recommendation.

What SkyLuma cannot know:

- **A silent sensor looks the same whether it is broken or has nothing new to
  say.** If a sensor stops working and Home Assistant does not mark it
  *unavailable*, its last value is believed for up to two hours. *Ventilate
  briefly* can stay that long after a last high value, and new smoke goes
  unnoticed that long after a last low one. A sensor that Home Assistant does mark
  *unavailable* gives no reading from that moment on; only the last temperature
  is remembered, to hold advice back in the [heat](#heat).
- **Some sensors are heard only when the value changes.** They send nothing in
  between, or Home Assistant drops the repeated value: MQTT (also used by
  Zigbee2MQTT), ESPHome and ZHA do so. In steady air, typically on a quiet night
  with very little PM2.5, such a sensor can work well and still reach the two
  hours. The next change brings the recommendation back. For your own MQTT or
  ESPHome sensors, `force_update: true` in the sensor's configuration makes every
  report count.
- **What happened between two reports is not known.** With a report every hour,
  smoke can be noticed an hour late, and so can its end.
- **After more than about three hours without a report**, a reading that is still
  high starts a new recommendation, with a notification of its own.

SkyLuma is no alarm. Do not rely on it to warn you of smoke or fire.

## Feedback

When you aired a room on a recommendation and found it too cold, press the
**Too cold** button. After three such ratings, each on a different
recommendation, the minimum outdoor temperature in use rises by 1 °C, for
example from 12 to 13 °C, and the recommendation is decided again at once. The
count then starts over, so three more ratings raise it by another degree.

| Entity | Purpose |
| --- | --- |
| **Too cold** (button) | Rates the latest ventilation recommendation. |
| **Feedback** (sensor) | What can be rated now, see below. |
| **Too cold ratings** (sensor) | Ratings counted towards the next change, 0 to 2. |
| **Minimum outdoor temperature** (sensor) | The value in use. Its attributes give the configured minimum, what was learned on top of it, and the time, values and reason of the last change. |
| **Reset learned temperature** (button) | Returns to the configured minimum and clears the count. |

After a change, the explanation of the recommendation names it: "… the outdoor
temperature is estimated at 12.5 °C (below 13, raised from 12 by your
feedback)."

The **Feedback** sensor says what a press of **Too cold** would be about:

| State | Meaning |
| --- | --- |
| Can be rated now | Ventilation is recommended now. |
| Last one can still be rated | The latest recommendation has ended less than an hour ago. The attributes give when it started and ended and until when it can be rated. |
| Already rated | Your next rating counts when ventilation is recommended again. |
| Too late to rate | It ended more than an hour ago. |
| Nothing to rate yet | Ventilation has not been recommended so far. |
| Minimum cannot go higher | The upper limit is reached. |

Its attributes `ratings` and `ratings_needed` give the progress towards the
next change, so a dashboard needs only this one entity for feedback.

In the last four states the button answers with a message and counts nothing.

The button rates the latest recommendation, also when it is pressed from a dashboard
made of standard cards. The SkyLuma card and the notification rate the one they show:
if another has begun meanwhile, nothing is counted, and the card says so. Automations
of your own can do the same with the action `skyluma.rate_too_cold`. It takes the **Too cold** button of one location and the
attribute `recommended_at` of its **Feedback** sensor:

```yaml
action: skyluma.rate_too_cold
data:
  entity_id: button.skyluma_home_too_cold
  recommended_at: "{{ state_attr('sensor.skyluma_home_feedback', 'recommended_at') }}"
```

Read the attribute when you ask, not when the answer arrives, or it names the wrong
one.

What counts as a recommendation:

- A recommendation lasts from the moment the state becomes *Ventilate briefly*
  until it becomes something else. Refreshed data and repeated sensor reports
  during that time do not create a new one, and each recommendation can be
  rated once.
- If data is lost for up to an hour, for instance while a sensor is offline
  or Home Assistant restarts, and the state then returns to *Ventilate
  briefly*, it is still the same recommendation. If the indoor air was seen to
  recover in the meantime, the next one is new.
- When indoor PM2.5 reaches its limit during a recommendation because of
  humidity, that is a new recommendation.
- When it gets too hot outside the recommendation ends, and a later one is new.
  Heat itself changes neither the count nor the minimum. From 36 °C outside a
  recommendation needs a present temperature of the room: while that sensor is
  silent, for up to an hour, it is only interrupted.
- A recommendation can still be rated for one hour after it ended, because you
  usually notice the cold after airing. Without a recommendation in that time,
  the button answers with a message and nothing is counted.

Limits and interaction with the configuration:

- Only "too cold" is learned, and it only raises the minimum. Use the reset
  button or the options to lower it.
- The minimum is not raised above 40 °C, the top of the configurable range.
- Changing **Minimum outdoor temperature** under **Configure**
  discards what was learned and the count: the value you set is used as it is.
  Changing other options keeps both.
- Each configured location learns on its own.
- A recommendation counts once. Resetting, or changing the configured minimum,
  does not make a recommendation you already rated rateable again, also not
  when the reset itself brings the same advice back within an hour. If the indoor
  air had recovered and got worse again since, that is a new recommendation. A
  sensor without a usable reading does not count as recovered air.
- Rated advice because of humidity that a reset brings back goes on until humidity is
  5 points below your limit, like any such advice. With a limit of 60 % it can
  therefore say *Ventilate briefly* at 55 to 60 % after a reset, although new advice
  begins only at 60 %.

The count, the learned value and a log of the latest 50 changes (time, previous
value, new value, reason) are stored in Home Assistant's own storage. They
survive restarts and are deleted when you remove the integration's entry.

A rating or a reset takes effect only once it is safely stored. If Home
Assistant cannot write it, the button says so, nothing changes, and a notice
appears under **Settings → Repairs**. Stored data that this version cannot read,
for example after a downgrade, is left untouched: the configured minimum is
used, feedback is not accepted, and a repair notice explains how to keep or
discard the data. Data that is only partly damaged is used as far as it is
valid.

## Indoor sensors and limits

The setup offers the PM2.5, temperature and humidity sensors. Afterwards, open
the integration's entry and choose **Configure** to select your indoor
sensors and set the limits. You can change them at any time; the integration
reloads itself.

The indoor PM2.5 sensor is all that recommendations need. Indoor
temperature lets SkyLuma compare the room with the [heat](#heat) outside.
Together with humidity it adds the absolute humidity indoors to the details; with a limit for indoor humidity they can also
[call for ventilation](#humidity), with or without a PM2.5 sensor. An indoor pressure sensor can be
selected, but its reading appears only in the diagnostics download: it takes
no part in any calculation or recommendation. The limits are in a section of
their own that is folded away, because the defaults rarely need changing.

| Option | Accepted sensors | Units |
| --- | --- | --- |
| Indoor PM2.5 | Device class PM2.5 | μg/m³, mg/m³ |
| Indoor temperature | Device class temperature | °C, °F, K |
| Indoor relative humidity | Device class humidity | % |
| Indoor atmospheric pressure | Device class atmospheric pressure or pressure | hPa, mbar, Pa, kPa, bar, cbar, mmHg, inHg, psi |

Any sensor entity works, whichever integration provides it (Zigbee2MQTT, ZHA or
anything else), except SkyLuma's own outdoor sensors. The form offers the
sensors that have the device class. A sensor that is offline at the moment
can still be selected.

A reading counts for two hours after the sensor last reported it, even when the
value did not change. A sensor that stays silent longer is treated as stale; see
[Sensors that report rarely](#sensors-that-report-rarely). "Reported" means the time Home Assistant received the state from the
sensor's integration, which is not necessarily the time the device measured.
See [Architecture](architecture.md#freshness) for the details and their
limits.

| Limit | Default | Range |
| --- | --- | --- |
| Indoor PM2.5 limit | 25 μg/m³ | 1 to 500 |
| Low outdoor PM2.5: ventilating is recommended up to here | 15 μg/m³ | 0 to 500, not above the next limit |
| High outdoor PM2.5: ventilating is advised against from here on | 25 μg/m³ | 1 to 500 |
| Minimum outdoor temperature | 12 °C | −30 to 40 |
| Indoor humidity limit | Empty: humidity is not considered | 40 to 90 % |

Every sensor is optional, and a field can be cleared again. Without an indoor
PM2.5 sensor the outdoor sensors work as usual and the recommendation reads
*Insufficient data*, unless a limit for indoor humidity is set; the limits can still be changed.

If you rename a selected sensor, the integration follows it. If a selected
sensor is removed or disabled, a notice under **Settings → Repairs** names it;
select another sensor or clear the field, and the notice disappears. It also
disappears by itself when the same sensor returns. A sensor that is only
unavailable for a while causes no notice.

If a removed sensor's entity ID is taken over by a different entity, the
integration does not use it on its own, because it may measure something
else. A notice asks you to confirm: open **Configure**, where the section
**Replaced sensors** lists each such entity by name and entity ID. Tick the
ones that are the sensor you mean, or select another sensor. Each is confirmed
on its own, and saving other settings confirms none. If the sensors change
while the form is open, nothing is saved and the form shows the current state.

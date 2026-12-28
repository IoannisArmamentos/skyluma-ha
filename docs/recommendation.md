# Ventilation recommendation and feedback

How the recommendation is decided, how "too cold" feedback changes it, and
which indoor sensors and limits it uses. For installation and a first
overview see the [README](../README.md).

## Ventilation recommendation

The **Ventilation recommendation** sensor has one of these states:

| State | When |
| --- | --- |
| Insufficient data | Indoor PM2.5, outdoor PM2.5 or the outdoor temperature is missing, outdated or invalid. Indoor readings count for 15 minutes, the air-quality forecast for two hours and the weather forecast for six. |
| Do not ventilate | Outdoor PM2.5 is 25 μg/m³ or more, or it is colder outside than the minimum outdoor temperature (12 °C unless configured or [learned](#feedback) otherwise). Either is enough, however clean the indoor air is. |
| No action needed | Indoor PM2.5 is below 25 μg/m³. |
| Ventilate briefly | Indoor PM2.5 is 25 μg/m³ or more and outdoor PM2.5 is 15 μg/m³ or less. |
| No recommendation | Indoor PM2.5 is 25 μg/m³ or more and outdoor PM2.5 is between 15 and 25 μg/m³. |

The rules are checked in this order and the first that applies decides. The
limits can be changed under **Configure**.

Temperatures in the explanation, in the attributes and in the options are shown
in the unit of your Home Assistant (°C or °F). Limits are stored and compared in
°C.

The sensor's attributes explain the decision: `summary` is the deciding factor
in a few words, such as "High indoor PM2.5 · 40 μg/m³", for dashboards and
notifications; `explanation` is a sentence such
as "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), outdoor PM2.5
is forecast at 8 μg/m³ (at or below 15) and the outdoor temperature is estimated
at 18 °C (at least 12)."; `reasons` lists the factors as codes; the remaining
attributes give the values used, their status and the limits. Both texts are
in English; entity names, states and attribute names can be translated.

The **Ventilation reason** sensor holds the deciding factor on its own, for
dashboards and automations.

The recommendation also reports the absolute humidity outdoors and, where
indoor temperature and humidity sensors are selected, indoors; a *Ventilate
briefly* explanation then compares the two. It does not change the
recommendation. Wind and rain are not considered.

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

What counts as a recommendation:

- A recommendation lasts from the moment the state becomes *Ventilate briefly*
  until it becomes something else. Refreshed data and repeated sensor reports
  during that time do not create a new one, and each recommendation can be
  rated once.
- If data is lost for up to 15 minutes, for instance while a sensor is offline
  or Home Assistant restarts, and the state then returns to *Ventilate
  briefly*, it is still the same recommendation.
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
  when the reset itself brings the same advice back within 15 minutes.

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

Open the integration's entry and choose **Configure** to select your indoor
sensors and set the limits. You can change them at any time; the integration
reloads itself.

Only the indoor PM2.5 sensor is needed for recommendations. Indoor
temperature and humidity together add the absolute humidity indoors to the
details and never change a recommendation. An indoor pressure sensor can be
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

A reading counts as current for 15 minutes after the sensor last reported it,
even when the value did not change. A sensor that stays silent longer is treated
as stale. "Reported" means the time Home Assistant received the state from the
sensor's integration, which is not necessarily the time the device measured.
See [Architecture](architecture.md#freshness) for the details and their
limits.

| Limit | Default | Range |
| --- | --- | --- |
| Indoor PM2.5 that calls for ventilation | 25 μg/m³ | 1 to 500 |
| Highest outdoor PM2.5 for ventilating | 15 μg/m³ | 0 to 500, not above the next limit |
| Outdoor PM2.5 that speaks against ventilating | 25 μg/m³ | 1 to 500 |
| Minimum outdoor temperature | 12 °C | −30 to 40 |

Every sensor is optional, and a field can be cleared again. Without an indoor
PM2.5 sensor the outdoor sensors work as usual and the recommendation reads
*Insufficient data*; the limits can still be changed.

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

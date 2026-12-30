# Notifications

SkyLuma advises; it never opens a window or switches a device, and neither
does anything below.

## Notification privacy

If you enable these blueprints, Home Assistant sends messages to the phone you
choose. The ventilation message can include indoor PM2.5 or humidity. With
several locations, the title can also include the location name.

Depending on your Companion App settings and connection, messages may travel
through a [push notification service](https://companion.home-assistant.io/docs/notifications/notification-details/)
or use [Local Push](https://companion.home-assistant.io/docs/notifications/notification-local/).
Check your phone's lock screen settings if you want to hide notification previews.

## Ventilation recommendation on your phone

A blueprint sends a notification when ventilating is recommended: "Ventilate
now" with the reason in a few words, such as "High indoor PM2.5 · 40 μg/m³",
and a **Too cold** button that counts as
[feedback](recommendation.md#feedback) on that recommendation. With more than
one location the title also names the place. The notification goes away when
the recommendation ends. The button is left out when the minimum temperature is
already at its upper limit.

It needs SkyLuma 0.4.0 or newer. With an older version the notification
comes, but its **Too cold** button counts nothing. Update SkyLuma first, then import
the blueprint again.

1. Import the blueprint:

   [![Import the blueprint: ventilation recommendation](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fventilation_recommendation.yaml)

   Or choose **Import blueprint** in **Settings → Automations & scenes →
   Blueprints** and enter
   `https://github.com/IoannisArmamentos/skyluma-ha/blob/main/blueprints/automation/skyluma/ventilation_recommendation.yaml`.
2. Create an automation from it and pick the **Ventilation recommendation**
   sensor, the **Feedback** sensor and the **Too cold** button of one
   location, and the phone with the Home Assistant app.
3. Optionally pick the **Ventilation conditions** sensor of the same location for a
   [warning of bad conditions outdoors](#a-warning-of-bad-conditions-outdoors). This
   sensor needs SkyLuma 0.5.0 or newer.
4. Optionally set quiet hours. A recommendation that begins in them is not
   announced, and not later either: by then it may no longer hold.

Use one automation per location and per phone. A button on an older
notification never rates a newer recommendation, and a second tap changes
nothing. Each recommendation is announced once: not again after a restart
of Home Assistant, and not again when a sensor reading was missing for up
to an hour and the same recommendation goes on. While the reading is
missing the notification is taken away, because "ventilate now" is not
known then, and the recommendation reads *Insufficient data*. It is not sent
again when the reading returns; the recommendation can still be rated on
the dashboard.

If indoor PM2.5 becomes high during a recommendation because of humidity,
that is announced on its own. What to expect of a sensor that reports only
now and then is under
[Sensors that report rarely](recommendation.md#sensors-that-report-rarely).

When ventilating is not recommended because of the
[heat outside](recommendation.md#heat), no notification is sent, and one that is
there goes away, although indoor PM2.5 may still be high. A notification that
disappears therefore does not mean that the air is clean again: the dashboard
then reads "Indoor PM2.5 40 μg/m³ · Hot outside". To hear about smoke in any
weather, add the *Smoke indoors* automation from the table
[below](#other-things-worth-a-notification).

From 30 °C outside on, "Temp. unknown" in the message means that the selected
indoor temperature sensor gave no reading, so the room could not be compared
with the heat.

### A warning of bad conditions outdoors

The recommendation goes by PM2.5, temperature and humidity only. With the
[Ventilation conditions](ventilation-conditions.md) sensor picked, the notification also
says when something else speaks against opening a window, such as a thunderstorm, strong
gusts or very poor air:

> **Ventilate with caution**<br>
> Outdoors now: Unfavourable · Thunder this hour<br>
> High indoor PM2.5 · 40 μg/m³

That is so while the conditions are *Less favourable* or *Unfavourable*. Otherwise, also
while they are unknown or unavailable, the notification is the usual one. The warning only
changes the words: whether and when a notification is sent, and what a rating
counts, stay the same. It is about the moment of sending. The notification is
not changed when the weather turns later; the dashboard follows it.

Pick the sensor of the same location. One of another location is ignored, and then there
is no warning.

### If you imported the blueprint before

Home Assistant keeps the copy it has, and that copy goes on working as before. To get
the warning:

1. Update SkyLuma to 0.5.0 or newer, which has the **Ventilation conditions** sensor.
2. In **Settings → Automations & scenes → Blueprints**, open the menu of *SkyLuma
   ventilation recommendation* and choose **Re-import blueprint**. Your automations
   keep everything you picked, and nothing changes in what they send.
3. Open each automation made from it, pick the **Ventilation conditions** sensor of its
   location, and save.

A copy from before SkyLuma 0.4.0 should be imported again in any case: with it, a tap that
is handled late can count for a newer recommendation.

### In your language

The notifications of all three blueprints are in the language of Home Assistant itself,
if it is [one of SkyLuma's](card.md#language), otherwise in English. This needs SkyLuma 0.6.0 or newer.

A blueprint that you imported before goes on working, but sends its own words, such as
the title and the button, in English. Import it again to have them translated: in
**Settings → Automations & scenes → Blueprints**, open its menu and choose **Re-import
blueprint**, for each of the three you use. Your automations stay as they are.

After you change the language of Home Assistant itself, restart it. Until then a state in
a notification, such as *Unfavourable*, can appear untranslated.

The form of a blueprint is always in English, because Home Assistant cannot translate it.

## Good times outdoors, once a day

A second blueprint sends one message a day with the good times for drying
laundry, riding a motorcycle or both:

> **SkyLuma · Today, 28 Dec**<br>
> 🧺 Laundry: Start between 10:00 and 14:00 · Dry<br>
> 🏍️ Riding: 09:00–19:00 · Gusts up to 32 km/h

It needs SkyLuma 0.3.0 or newer; with an older version no message comes.

1. Import the blueprint:

   [![Import the blueprint: good times outdoors](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fgood_times_outdoors.yaml)

   Or choose **Import blueprint** in **Settings → Automations & scenes →
   Blueprints** and enter
   `https://github.com/IoannisArmamentos/skyluma-ha/blob/main/blueprints/automation/skyluma/good_times_outdoors.yaml`.
2. Create an automation from it. Pick the **Laundry drying** sensor, the
   **Motorcycle riding** sensor or both, and the phone with the Home Assistant
   app. A field left empty leaves that activity out.
3. Choose whether the message is about **today** or **tomorrow**, and when it is
   sent: today at 07:30 unless you change it. For a message in the evening
   choose tomorrow.
4. Optionally choose the days of the week on which it is sent.

What it says:

- **Laundry** is named with the time to *start*, not the end of the dry spell. A
  time that will do but is less favourable reads "Not ideal" with the main
  reasons, such as "Not ideal: humid, little wind".
- **Riding** is named only when it is *Favourable*, with two times at most and the
  strongest gust in them. It is about the weather, never about the road.
- "Unchecked" or "unknown" names what the forecast could not tell.
- Times that have passed are left out. The date is that of the location.

**No message** means that the day has no such time, or that there is no usable
forecast; the dashboard tells which. The message of the day before is then
taken away. When the forecast changes later in the day, no second message is
sent: the dashboard has the present state.

Use a second automation for another phone, another time or another location.
They do not replace each other's messages, nor those about ventilation. With
several locations the message names the place. Its times are those of the
location, but it is sent by the clock of your Home Assistant.

Home Assistant sends nothing later when it was not running at the chosen time.
A time in the hour that is left out when the clocks go forward is skipped on
that day; in the hour that comes twice, the message is sent once.

## Bring the laundry in

A third blueprint warns you before rain, snow or a storm reaches laundry that
hangs outside:

> **Bring the laundry in**<br>
> Rain at 14:00 · 80%

You say that laundry is outside with a toggle. While it is off, nothing is
sent. It needs SkyLuma 0.5.0 or newer; with an older version no notification
comes.

1. In **Settings → Devices & services → Helpers**, create a **Toggle**, for
   example "Laundry outside", and put it on your dashboard. One you already
   have for laundry will do.
2. Import the blueprint:

   [![Import the blueprint: bring the laundry in](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FIoannisArmamentos%2Fskyluma-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fskyluma%2Fbring_laundry_in.yaml)

   Or choose **Import blueprint** in **Settings → Automations & scenes →
   Blueprints** and enter
   `https://github.com/IoannisArmamentos/skyluma-ha/blob/main/blueprints/automation/skyluma/bring_laundry_in.yaml`.
3. Create an automation from it. Pick the **Laundry drying** sensor, the
   toggle, and the phone with the Home Assistant app.
4. Optionally change how long before you are told: one hour unless you change it.

Turn the toggle on when you hang laundry out. When you have brought it in, tap
**It's in** on the notification or turn the toggle off yourself. Both take the
notification away.

- **It warns of** rain, thunderstorms, freezing rain, snow and the other causes
  listed under [`bring_in_before`](laundry.md#attributes), by day and by night.
  Rain counts from a chance of 40 % or an amount of 0.1 mm in an hour. "Rain
  risk" means that only the chance is that high. It does not warn of darkness,
  humid air or frost, which only keep laundry from drying; there is an
  [automation to copy](laundry.md#examples) for those.
- **The time** is the start of the forecast hour, so the rain can begin at any
  moment of it. If a new forecast brings rain closer than the time you
  chose, you are told at once, and also when you hang laundry out shortly
  before rain.
- **You are told once.** The same laundry is not announced again within four
  hours, whether the forecast wavers or another shower follows. Running the
  automation by hand counts as a notification too.
- **After a restart** of Home Assistant you can be told once more while the
  warning still holds. The new notification replaces the one on your phone.
- **After you create, edit or turn on the automation** while laundry is already
  outside, turn the toggle off and on again. Otherwise a warning that was due by
  then may not come.
- The notification is not changed when the forecast changes later.

It is a forecast for an area of several kilometres: a local shower can come
without a warning. Without a usable forecast nothing is sent.

Use one automation for each phone, with the same toggle. The button on one
phone then clears the notification on all of them.

## When laundry can go out

[Laundry drying](laundry.md#examples) has two automations to copy: when laundry
can go out, and when it dries no more.

## Motorcycle riding

[Motorcycle riding](motorcycle.md#examples) has two automations to copy: a
message before work unless the weather is favourable, and one when it turns
favourable during the day.

## Other things worth a notification

These need no blueprint: in a new automation choose the entity, the trigger
below and a notification as the action. *Unknown* and *Unavailable* never
match these triggers, so a missing value announces nothing.

| To hear about | Entity | Trigger |
| --- | --- | --- |
| An outage that lasts | **Service status** | State changes to *Partly working* or *No usable data*, for 3 hours |
| Smoke indoors, also in the heat | Your own indoor PM2.5 sensor | Numeric state above 25, for 5 minutes |
| Poor air outdoors | **European AQI** | Numeric state above 60 (*Poor* begins there), for 30 minutes |
| Strong sun | **UV index** | Numeric state above 6 |
| Rain in the present hour | **Precipitation probability** | Numeric state above 70 |
| High pollen levels today | **Pollen level** | State changes to *High* or *Very high* |

**Pollen level** is disabled on a new location, like all pollen sensors.
Enable it first under **Settings → Devices & services → SkyLuma → the
location's device → the line that counts the disabled entities**; until then it cannot be chosen in an
automation. The other SkyLuma entities in the table are in use from the start.

Official weather warnings are not part of SkyLuma for Home Assistant. Home
Assistant has its own integrations for them, such as
[MeteoAlarm](https://www.home-assistant.io/integrations/meteoalarm/) for
most of Europe and those of several national weather services.

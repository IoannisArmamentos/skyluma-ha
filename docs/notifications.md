# Notifications

SkyLuma advises; it never opens a window or switches a device, and neither
does anything below.

## Ventilation recommendation on your phone

A blueprint sends a notification when ventilating is recommended: "Ventilate
now" with the reason in a few words, such as "High indoor PM2.5 · 40 μg/m³",
and a **Too cold** button that counts as
[feedback](recommendation.md#feedback) on that recommendation. With more than
one location the title also names the place. The notification goes away when
the recommendation ends. The button is left out when the minimum temperature is
already at its upper limit.

1. In **Settings → Automations & scenes → Blueprints**, choose **Import
   blueprint** and enter
   `https://github.com/IoannisArmamentos/skyluma-ha/blob/main/blueprints/automation/skyluma/ventilation_recommendation.yaml`.
2. Create an automation from it and pick the **Ventilation recommendation**
   sensor, the **Feedback** sensor and the **Too cold** button of one
   location, and the phone with the Home Assistant app.
3. Optionally set quiet hours. A recommendation that begins in them is not
   announced, and not later either: by then it may no longer hold.

Use one automation per location and per phone. A button on an older
notification never rates a newer recommendation, and a second tap changes
nothing. Each recommendation is announced once: not again after a restart
of Home Assistant, and not again when a sensor reading was missing for a
few minutes and the same recommendation goes on. While the reading is
missing the notification is taken away, because "ventilate now" is not
known then, and the dashboard reads *Not enough data*. It is not sent
again when the reading returns; the recommendation can still be rated on
the dashboard.

This does not hold for a recommendation because of
[humidity](recommendation.md#humidity) in a home that also has a PM2.5 sensor:
when the humidity reading drops out PM2.5 decides alone, and its return is
announced as a new recommendation. Make sure that the
[sensor reports often enough](recommendation.md#sensors-that-report-rarely).

If you imported the blueprint before, import it again to get the shorter
text: Home Assistant keeps the copy it has.

## Laundry

[Laundry drying](laundry.md#examples) has three automations to copy: when
laundry can go out, the time to start today, and when to take it in.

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
| Poor air outdoors | **European AQI** | Numeric state above 60 (*Poor* begins there), for 30 minutes |
| Strong sun | **UV index** | Numeric state above 6 |
| Rain in the present hour | **Precipitation probability** | Numeric state above 70 |
| Much pollen today | **Pollen level** | State changes to *High* or *Very high* |

**Pollen level** is disabled on a new location, like all pollen sensors.
Enable it first under **Settings → Devices & services → SkyLuma → the
location's device → the line that counts the disabled entities**; until then it cannot be chosen in an
automation. The other four entities in the table are in use from the start.

Official weather warnings are not part of SkyLuma for Home Assistant. Home
Assistant has its own integrations for them, such as
[MeteoAlarm](https://www.home-assistant.io/integrations/meteoalarm/) for
most of Europe and those of several national weather services.

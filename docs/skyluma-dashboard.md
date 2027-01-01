# SkyLuma dashboard

A ready-made dashboard for all your SkyLuma locations: the advice, the weather
forecast, the air quality and the UV index. It comes with the integration.
There is no YAML to copy, no entity ID to adjust and nothing else to install.

To have the same on a dashboard you already have, use the card
[SkyLuma Full](cards.md#full).

![The SkyLuma dashboard with two locations, Home and Cabin. Each has the advice, the weather forecast, and tiles for the air quality and the UV index](images/skyluma-dashboard.png)

## Adding it

1. After you have added your **first** location, load the Home Assistant page
   again, or close and reopen the app. A page that was open before does not know the
   dashboard yet.
2. Go to **Settings → Dashboards** and choose **Add dashboard**.
3. Under **Community dashboards** choose **SkyLuma**.
4. Choose the **Card style**, Compact or Tiles, and which recommendations to show.
   The preview has one of your own locations and says which. Choose **Next**.
5. Change the title or the icon if you like, and choose **Create**. The dashboard is
   in the sidebar.

SkyLuma never adds a dashboard by itself. You can add several, for example one in
each style. Each keeps its own settings.

## Opening Home Assistant with it

Home Assistant opens with its own Overview until you say otherwise. SkyLuma never
changes that.

- **For yourself:** choose your name at the bottom of the sidebar, then **Dashboard**, and
  choose **SkyLuma**. It counts for your account on every device.
- **For everybody** (administrators): go to **Settings → Dashboards**, open the menu (three
  dots) in the row of **SkyLuma** and choose **Set as default**. Whoever chose a dashboard
  for themselves keeps it.

## Changing the settings

Open the dashboard and choose **Edit dashboard** (pencil icon, on a phone in the
menu with the three dots). Change what you like and **Save**.

| Setting | |
| --- | --- |
| **Card style** | Compact or Tiles |
| **Show recommendations** | Ventilation, Laundry drying and Motorcycle riding, all shown at first |

Single parts of the weather and the air quality can be hidden too. In the same dialog open the
menu (three dots), choose **Edit in YAML** and add settings of the [cards](cards.md#weather),
such as `hourly: false`.

The settings are for all locations of this dashboard. Hiding a recommendation
changes only what this dashboard shows. Its entity stays enabled, and your
automations, notifications and feedback go on as before. With all three hidden, the
weather and the air quality remain.

## What it shows

Each location has its [name](cards.md#location-names) as a heading, then:

- the [SkyLuma card](card.md) with the advice, the reasons and the feedback, or
  [the outdoor air for ventilating](card.md#ventilation-without-an-indoor-sensor)
  while the indoor sensors that a recommendation needs are not selected;
- Home Assistant's own weather card with the days and the next hours;
- the European AQI, PM10 and the UV index, and the US AQI if you enabled that
  sensor. Outdoor PM2.5 is in the SkyLuma card while the ventilation advice shows
  it, and [has a tile of its own](cards.md#full) otherwise.

On a wide screen a location has three columns, on a tablet two and on a phone one.

The dashboard is put together anew whenever it is opened, so it follows your
locations by itself:

| You | The dashboard |
| --- | --- |
| add a location | shows it below the others |
| remove or disable a location | leaves it out; the others stay as they are |
| rename a location or an entity ID | uses the new one |
| disable an entity | leaves its card out |

Locations are in the order in which you added them.

While a data source does not answer, its values read *Unavailable* and
return by themselves. For the weather, a small tile then stands in place of the
forecasts.

A user whose access Home Assistant limits to certain entities sees only the
locations and values that they may see. While Home Assistant starts, it is not yet
known which these are. Until then a location can be without its name.

*Nothing is currently shown for this location* means that the settings of the
dashboard hide what this user may see. An administrator can change them.

## Making it your own

The dashboard itself cannot be rearranged. In **Edit dashboard**, the menu
(three dots) has **Take control**. It turns the dashboard into an ordinary one that
you edit card by card. From then on it no longer follows your locations or updates
of SkyLuma, and there is no way back other than adding the dashboard again.

## If it does not appear or does not load

| What you see | What to do |
| --- | --- |
| **SkyLuma** is not under *Add dashboard* | Load the page again. If that does not help, restart Home Assistant. |
| *Error loading the dashboard strategy: Timeout waiting for strategy element* | The page does not have SkyLuma's file. Load the page again. This can happen [while Home Assistant starts](#after-a-restart-or-an-update-of-home-assistant). It also appears when no location is left or SkyLuma was removed: add a location, or delete the dashboard. |

Your other dashboards are not affected. Without that file nothing of this
dashboard can be shown, not even the weather. The [example
dashboard](dashboard.md) made only of Home Assistant's own cards works without it.

### After a restart or an update of Home Assistant

Home Assistant shows pages before all integrations have started. A page that is
loaded in that time does not have SkyLuma's file, and does not get it later. Instead
of SkyLuma it then shows *Timeout waiting for strategy element*, *Custom element
doesn't exist* or *Configuration error*, and that stays after Home Assistant has
started.

**Load the page again once Home Assistant has started.** In the app, close it and open
it again. Nothing is lost, and nothing has to be set up again.

| The page | What happens |
| --- | --- |
| is opened while Home Assistant starts | It can show the error. |
| is opened after Home Assistant has started | It works. |
| was open before, and Home Assistant restarted in the same version | It reconnects and goes on working. |
| was open before, and Home Assistant was **updated**, at an address with `http://` | One of the tabs open in a browser loads itself again as soon as Home Assistant answers. If that is too early, it shows the error. A tablet on the wall usually has only this one. Other tabs reconnect and go on working. |
| was open before, and Home Assistant was **updated**, at an address with `https://` | It reconnects and goes on working. Then Home Assistant says that a new version is available, counts down 60 seconds and loads the page again. By then it has usually started, and the page works. |

How long Home Assistant takes to start depends on your system and your integrations. All
this was seen in Chrome, with real restarts and with updates from 2026.12.2 to 2026.12.3.
With `https://` a page behaves like one with `http://` until the browser has stored Home
Assistant's files, which can take a minute after the first visit. The mobile apps were not
tested.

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
  sensor. Outdoor PM2.5 is in the SkyLuma card while the ventilation advice compares
  it with indoors, and has a tile of its own otherwise.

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
return by themselves.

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
| *Error loading the dashboard strategy: Timeout waiting for strategy element* | The page could not load SkyLuma's file. Load the page again. This happens to a page that is opened in the first seconds after Home Assistant started; pages that were already open are not affected. It also appears when no location is left or SkyLuma was removed: add a location, or delete the dashboard. |

Your other dashboards are not affected. Without that file nothing of this
dashboard can be shown, not even the weather. The [example
dashboard](dashboard.md) made only of Home Assistant's own cards works without it.

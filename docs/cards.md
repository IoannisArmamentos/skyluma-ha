# SkyLuma cards

Four cards for dashboards of your own. They come with the integration, so there is no
YAML to copy and no entity ID to adjust.

| Card | Shows |
| --- | --- |
| [SkyLuma Recommendations](card.md) | Ventilation, laundry drying and motorcycle riding, with the reasons and the feedback |
| [SkyLuma Weather](#weather) | The weather now, by day and by hour |
| [SkyLuma Air Quality](#air-quality) | The air quality indices, PM2.5, PM10 and the UV index |
| [SkyLuma Full](#full) | All of it: the [SkyLuma dashboard](skyluma-dashboard.md) as one card |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/cards-dark.png">
  <img src="images/cards-light.png" alt="A dashboard with three SkyLuma cards side by side for Amsterdam: Recommendations with the advice to ventilate briefly, laundry drying and motorcycle riding; Weather with the present weather, five days and five hours; Air Quality with the European AQI, PM2.5, PM10 and the UV index. Each names its data source below">
</picture>

*Recommendations, Weather and Air Quality in three sections of a dashboard.*

- [Adding a card](#adding-a-card)
- [Which one do I want?](#which-one-do-i-want)
- [Weather](#weather)
- [Air Quality](#air-quality)
- [Full](#full)
- [A SkyLuma view in a dashboard you have](#a-skyluma-view-in-a-dashboard-you-have)
- [Location names](#location-names)

## Adding a card

1. Open a dashboard that you edit yourself and choose **Edit dashboard**
   (pencil icon), then **Add card**.
2. Choose **By card** and search for **SkyLuma**.
3. Choose a card. The small pictures show your own data. With several locations they show
   one of them as an example and say which. The one of **SkyLuma Full** leaves some values out.
4. Choose the location and what to show, then **Save**.

<img src="images/picker.png" width="570" alt="Home Assistant's dialog Add to dashboard on the tab By card, with a search for SkyLuma. It finds SkyLuma Air Quality, SkyLuma Full, SkyLuma Recommendations and SkyLuma Weather, each with a preview labelled Preview: Amsterdam">

*The four cards in the search. The picture combines two scroll positions: in Home
Assistant you scroll down to the lower two.*

If you have one location, it is already chosen. With several, nothing is chosen for you:
**Recommendations** asks for one, and the other cards show all locations until you choose.

If the cards are not in the list, load the page again. After an installation or an
update restart Home Assistant first.

## Which one do I want?

| You want | Use |
| --- | --- |
| A page for SkyLuma alone, ready at once | The [SkyLuma dashboard](skyluma-dashboard.md) |
| Everything on a dashboard you already have | **SkyLuma Full**, best on a view of its own of the type **Panel** |
| Single parts beside your other cards | **Recommendations**, **Weather** or **Air Quality** |
| To build it from Home Assistant's own cards | The [example dashboard](dashboard.md) |

You can add as many as you like. None of them asks for data itself: they all show the
entities that are there, so more cards cause no more requests to the weather service.

## Weather

| Setting | YAML | Default |
| --- | --- | --- |
| Location | `device_id` | All locations |
| Current weather | `current` | `true` |
| Daily forecast | `daily` | `true` |
| Hourly forecast | `hourly` | `true` |

It is made of Home Assistant's own weather cards. Tap one for the details. While
there is no weather, one small tile for each location reads *Unavailable*. The
forecasts return by themselves.

## Air Quality

| Setting | YAML | Default |
| --- | --- | --- |
| Location | `device_id` | All locations |
| European AQI | `european_aqi` | `true` |
| US AQI | `us_aqi` | `true` |
| PM2.5 | `pm25` | `true` |
| PM10 | `pm10` | `true` |
| UV index | `uv_index` | `true` |

A value appears only while its entity is enabled. The US AQI is disabled at first: open
the SkyLuma device under **Settings → Devices & services** and enable it there.

## Full

It has the settings of the three others together, in groups, and the **Card style** of
the [recommendations](card.md#settings), Compact or Tiles. Without a location it shows
all of them, also those you add later.

Outdoor PM2.5 is there once: in the ventilation recommendation while that shows it, and
otherwise as a tile of its own. The recommendation shows it beside the indoor value, and
also while it reads *Insufficient data* with only one of the two. It does not show it while
it is hidden, while it goes by humidity without an indoor PM2.5 value, or while the
[ventilation conditions](card.md#ventilation-without-an-indoor-sensor) stand in its place.
The **PM2.5** setting is for the tile: switched off, there is never one, and the
recommendation stays as it is.
The view and the [dashboard](skyluma-dashboard.md) do the same.

The card arranges itself by its own width: three columns where there is room, two on a
tablet and one on a phone or in a narrow column.

![SkyLuma Full on a computer, in three columns, with two locations below each other. Amsterdam: ventilate briefly, sunny, 18.8 °C, European AQI 24, fair. Athens: do not ventilate, because of high outdoor PM2.5 and cold, rainy, 9.5 °C, European AQI 74, poor](images/full-card.png)

*On a computer, alone on a view of the type Panel, with all locations.*

<img src="images/full-card-phone.png" width="300" alt="SkyLuma Full on a phone in dark mode, with one location, Amsterdam, in one column: the recommendations, then the weather by day and by hour, then the European AQI, PM10 and the UV index">

*On a phone, with one location.*

Choose the place for the card accordingly:

| Type of the view | What to do |
| --- | --- |
| Panel (single card) | Nothing. The card has the whole width and looks like the SkyLuma dashboard. |
| Sections | The card is as wide as its section. For more columns make the section wider: edit the section and raise its **Width**. |
| Masonry, Sidebar | It has one column there. |

To give SkyLuma a tab of its own in a dashboard you have, add a view, choose the view
type **Panel (single card)** and add **SkyLuma Full** to it. All of this works without
YAML.

```yaml
type: custom:skyluma-full-card
card_style: tiles
riding: false
hourly: false
```

`show_name: false`, in YAML only, leaves the names of the locations out. This works for
Weather and Air Quality too.

## A SkyLuma view in a dashboard you have

A view can also be written by SkyLuma itself, like the SkyLuma dashboard. It has the same
layout, and follows your locations: one that you add, rename, disable or remove
changes in the view by itself.

Home Assistant has no form for such a view yet, so this way needs a few lines of YAML.
**SkyLuma Full** on a Panel view does the same without them.

1. Open the dashboard, choose **Edit dashboard**, then the menu (three dots) and **Raw
   configuration editor**.
2. Add this at the end of the list `views:`

   ```yaml
     - title: SkyLuma
       icon: mdi:window-open-variant
       strategy:
         type: custom:skyluma
   ```

3. Save.

Beside `type` it takes all settings of the full card, such as `device_id`, `card_style: tiles` or
`laundry: false`.

> [!IMPORTANT]
> Change this view only in the raw configuration editor. If you open its settings with
> the pencil on the tab and save, Home Assistant (2026.12) removes the line `strategy` and
> leaves an empty view. That is how Home Assistant treats every view of this kind.

To find a `device_id`, open the device of the location under **Settings → Devices &
services**: it is the last part of the address of that page.

## Location names

Headings and cards show the name of the location, for example *Kortenberg*. You
enter it when you add the location, and can change it at any time:

1. Go to **Settings → Devices & services → SkyLuma**.
2. In the menu (three dots) of the location choose **Reconfigure**, then **Name**.

Entity IDs, automations, history and what was learned from feedback stay as they are.
Two locations cannot have the same name there.

A name that you gave the *device* in Home Assistant comes first. If the headings show
another name than the one you entered here, look at the device.

Locations from earlier versions keep their names, such as *Home* or *Location 2*, until you
change them. SkyLuma does not look the city up: for that the place would have to be sent to
another service.

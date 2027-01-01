# SkyLuma Recommendations card

A dashboard card with the three kinds of advice: ventilation, laundry drying
and motorcycle riding. It comes with the integration, so there is nothing else
to install, no YAML to copy and no entity ID to adjust. There are [three more
cards](cards.md) for the weather, the air quality and all of it together, and a
ready-made [SkyLuma dashboard](skyluma-dashboard.md).

![The SkyLuma card in its two styles, Compact on the left and Tiles on the right. Both advise to ventilate briefly, because indoor PM2.5 is 38 and outdoor PM2.5 is 8 μg/m³, and rate laundry drying and motorcycle riding as favourable](images/card.png)

*Compact, on the left, is one card. Tiles, on the right, has a card for each kind of advice.
Both show the same.*

## Adding it

Choose **SkyLuma Recommendations** as described under
[Adding a card](cards.md#adding-a-card). With several locations the preview shows one of them as
an example and says which, until you choose a **Location**.

The card shows the advice only. For the weather put
[SkyLuma Weather](cards.md#weather) next to it.

## Settings

| Setting | YAML | Meaning |
| --- | --- | --- |
| Location | `device_id` | The SkyLuma location. Without it the card uses the only one. With several it asks you to choose and never picks one itself. |
| Card style | `card_style` | `compact` (default) or `tiles`. Both show the same and work the same. |
| Ventilation, Laundry drying, Motorcycle riding | `ventilation`, `laundry`, `riding` | `true` (default) or `false` |
| Only in YAML | `show_name` | `false` leaves the name of the location out, for a card below a heading that has it. |

The settings belong to one card, so two cards can show two locations or two
styles on the same dashboard. Colours follow the theme, light or dark.

```yaml
type: custom:skyluma-card
card_style: tiles
riding: false
```

## Reading it

Ventilation comes first and is the largest. Below the advice stands its main
reason, and below that indoor and outdoor PM2.5 when both are known. While it
reads *Insufficient data* and only one of the two is known, the card says why
the other is missing. Without an indoor PM2.5 value, a recommendation that goes by
humidity shows neither. The outdoor value is a forecast and is marked as one.

Laundry and riding have one line with the reason and the time that matters. When now
is not a good time, a second line gives the times of today, or else of
tomorrow, if there are any.

Tap a recommendation to see the full explanation. Select **History and details**
to open the entity.

| Colour | Meaning |
| --- | --- |
| Green | Favourable |
| Red | Unfavourable |
| Amber | In between, or uncertain |
| Blue | Nothing to do |
| Grey | Not enough data |

### Ventilation without an indoor sensor

A recommendation needs an indoor PM2.5 sensor, or temperature and humidity sensors
with [humidity advice](recommendation.md#humidity) turned on. While they are not selected
there is none. The card then shows
the [ventilation conditions](ventilation-conditions.md) in its place, with an icon of
their own: whether the outdoor air suits ventilating, not whether your rooms need
it. The details have the times of today and tomorrow and, for administrators, the
button **Choose a sensor**.

With them, also while they are silent, the recommendation stands there as always. Its
details then have the times in the forecast that suit ventilating.

The recommendation goes by PM2.5, temperature and humidity only. When it says to
ventilate while the conditions are not favourable, for example in a thunderstorm, strong
gusts or very poor air, it is amber instead of green and has a warning below it:
**Outdoors now** with the conditions and their main reason. The details explain
them. This needs the **Ventilation conditions** entity to be enabled.

### Feedback

**It was too cold** appears only while a rating counts. For an hour after a
recommendation has ended it reads **Last time was too cold**. The card then
confirms the rating with the number of ratings so far; the third one raises the
minimum outdoor temperature, and the card shows the new minimum. See
[Feedback](recommendation.md#feedback).

![The SkyLuma card in dark mode with the reasons for ventilating open, before and after a rating. Before, the outdoor temperature must be at least 12 °C; after it, at least 13 °C, raised by feedback](images/card-details.png)

*Before and after pressing **It was too cold**. This was the third rating, so the minimum
rose from 12 to 13 °C, and the explanation says why. It takes ratings on three different
recommendations; rating the same one again does not count.*

### When data is missing

| The card says | Meaning |
| --- | --- |
| Insufficient data · No indoor PM2.5 sensor | No sensor is selected, and the **Ventilation conditions** entity is disabled. |
| Ventilation conditions · Not enough data | No sensor is selected, and the forecast of PM2.5 or of the weather is missing or too old. |
| Insufficient data · No indoor PM2.5 data | A sensor is selected, but has no value at the moment. |
| Insufficient data · Old indoor PM2.5 data | The sensor has not reported for two hours. |
| Unavailable | The data source did not answer and there is no earlier answer that may still be used. It returns by itself. |
| There are several SkyLuma locations | Choose one in the card's settings. |
| The chosen SkyLuma location was not found | It is disabled or was removed. Enable it again, or choose another one. |
| The advice is not there yet | Home Assistant is still starting. It appears by itself. |
| Nothing to show | Every kind of advice is switched off in the card's settings, or its entity is disabled. |
| Configuration error, or *Custom element doesn't exist* | The page does not have SkyLuma's file, which can happen [while Home Assistant starts](skyluma-dashboard.md#after-a-restart-or-an-update-of-home-assistant). Load the page again once it has started; if that does not help, restart Home Assistant. |

Administrators get a button that leads to the integration, where **Configure**
has the sensors: **Choose a sensor** when none was ever selected, **Check
indoor sensors** when a selected one gives nothing usable. A recommendation that
ended when the sensor went silent can still be rated, so both buttons can be there.

An entity that you disabled is left out of the card.

## Credits

The last line names whose data the card shows, with links to the providers and
the licences. It follows from what is shown, not from the entities you keep
enabled. With a SkyLuma server that takes its weather from OpenWeather, the
OpenWeather logo stands above it. The line cannot be switched off, because the
licences ask for it.

## Language

SkyLuma speaks Bulgarian, Danish, Dutch, English, Finnish, French, German, Greek,
Italian, Norwegian, Polish, Portuguese, Romanian, Spanish, Swedish and Turkish; in any
other language it is English. Brazilian Portuguese, Latin American Spanish and Nynorsk
show the Portuguese, Spanish and Bokmål texts. Two settings of Home Assistant decide
which is shown:

| What | Follows |
| --- | --- |
| States such as *Ventilate briefly*, attribute labels, the card's own words and its editor | The language of your profile |
| Entity names such as *Laundry drying* | The language of Home Assistant itself (**Settings → System → General**) |
| Short summaries, explanations and the source of the data under an entity | The language of Home Assistant itself |

What follows Home Assistant itself is the same for everybody. If the two
settings differ, the card shows both languages. After a change of the language
of Home Assistant, summaries and explanations change at once; for the entity
names, reload the integration or restart Home Assistant. A name that you gave
an entity yourself never changes.

Entity IDs never change with the language either. Only when you add a location, Home
Assistant makes the IDs from the names in its own language, if that is written in Latin
letters: a new location on a German system has German entity IDs. Where the documents
name an entity ID, pick the entity by its name instead.

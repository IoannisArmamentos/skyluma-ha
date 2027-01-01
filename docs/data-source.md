# Data source

Where the weather and the air quality come from, how often they are asked for, what
happens during an outage, and who sees what. For a short overview see the
[README](../README.md#data-source).

- [The two sources](#the-two-sources)
- [How often it is asked](#how-often-it-is-asked)
- [When the source cannot be reached](#when-the-source-cannot-be-reached)
- [What is sent, and to whom](#what-is-sent-and-to-whom)
- [The diagnostics download](#the-diagnostics-download)

## The two sources

You choose a source for each location, and can change it later with **Reconfigure**.
Both use the same decision rules. Forecasts and the available weather fields can
differ by provider. The [weather entity](entities.md#weather) identifies its provider.

| | Open-Meteo Direct | SkyLuma Server |
| --- | --- | --- |
| Who Home Assistant asks | Open-Meteo's public API | Your chosen server, by default `https://skyluma.app` |
| Weather provider | Open-Meteo | Open-Meteo or OpenWeather, depending on the server |
| Air quality | Open-Meteo | Open-Meteo through the server |
| Who sees your network address and the rounded location | Open-Meteo | The server and, for `skyluma.app`, Cloudflare |
| Account or API key for forecast data | None | None for the default server |

- **Open-Meteo Direct** needs no SkyLuma server at all. Open-Meteo's free API
  is offered for non-commercial use and limits how much one network address
  may ask; its [terms](https://open-meteo.com/en/terms) apply to you directly.
- **SkyLuma Server** is a small shared service without a promise of
  availability. Its users share the request limits of the providers behind it.
- The integration never changes the source on its own. If the chosen source
  does not answer, it waits and asks the same source again.

Home Assistant needs internet access to the source: `api.open-meteo.com` and
`air-quality-api.open-meteo.com`, or the server, by default `skyluma.app`.

## How often it is asked

Weather every 30 minutes and air quality every
hour, per location, from either source. These intervals are fixed. The
`homeassistant.update_entity` action fetches the weather at most every 30
seconds and air quality not within 30 minutes of the last request for it; it
is rarely needed.

A source that is busy or has reached a limit may refuse requests
for a while and say when to come back (`Retry-After`). After a failed
request the integration waits 30 minutes, or as long as the source asks if
that is longer, at most 24 hours.
Reloading the integration does not get data sooner.

## When the source cannot be reached

- The last answer stays in use while it may: air quality for two hours,
  weather for six. After that the affected entities become *Unavailable*
  rather than showing old values.
- The recommendation reads *Insufficient data* once outdoor PM2.5 or the
  outdoor temperature can no longer be used.
- Your own sensors, the learned temperature, the feedback count and all
  settings are local and unaffected.
- **Service status** shows *Working*, *Partly working* or *No usable data*.
  Its `problems` attribute names what is wrong. Data returns on the next
  successful request. A provider's `Retry-After` can extend the usual
  30-minute retry interval to as much as 24 hours.

[Is the data source being reached?](entities.md#is-the-data-source-being-reached) explains
the status entities one by one.

## What is sent, and to whom

- **Sent to the data source:** the configured location, rounded to two
  decimals (about 1 km), in read-only requests. Nothing else about you or your
  home.
- **Never sent to the data source:** indoor sensor readings, feedback, the learned
  temperature or the history of changes. Home Assistant processes feedback locally.
- **Optional notifications:** if you enable the ventilation blueprint, a message
  to your phone can include an indoor reading. See [notification privacy](notifications.md#notification-privacy).
- **The name of a location** stays in Home Assistant. SkyLuma does not look up the name of
  a place, because that would send the place to another service. The address search in the
  setup form is Home Assistant's own: what you type there goes to OpenStreetMap, as the
  form says. You can pick the place on the map or enter coordinates instead.
- **What the other side sees anyway:** as with any web request, the IP
  address your Home Assistant connects from.
  - *Open-Meteo Direct:* Open-Meteo receives the requests. Nothing is sent to
    `skyluma.app`.
  - *SkyLuma Server:* the server receives them, and requests to `skyluma.app`
    pass through Cloudflare, so Cloudflare sees them as well. Upstream
    providers receive requests from the server with the server's IP address.

  What any of them logs and for how long is outside the integration's
  control; see their own privacy statements.
- **Client name:** each request carries `User-Agent: SkyLuma-HA/<version>`, so
  that a service can tell this integration from other clients. It is the
  integration's name and version, set by the integration itself: no
  installation, account or device identifier, and not a login.
- SkyLuma fetches forecasts only from the source you selected. It collects no
  telemetry or analytics.

## The diagnostics download

It is a file you create yourself; the integration sends it nowhere. It has two parts.

**What SkyLuma adds.** The location, the name of the entry and the address of a server
other than the default are redacted, and it holds no entity IDs of your sensors. It does
contain the latest readings of your indoor sensors with their times, the outdoor values,
the recommendation with its explanation, the configured and learned minimum temperature,
the rating count, the latest change and the times of the latest recommendation.

**What Home Assistant adds.** Every diagnostics download has details about your
installation, which SkyLuma can neither redact nor leave out. They include the time zone
you configured, which can hint at where you live, and a list of all your installed custom
integrations with their versions, beside the version of Home Assistant and the kind of
system it runs on.

Read the whole file before you post it in public, and remove what you do not want to
share.

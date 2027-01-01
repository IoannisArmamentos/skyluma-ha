# Example dashboard

The integration works without any dashboard configuration: its entities are on
the device page under **Settings → Devices & services → SkyLuma**, and you can
add any of them to a dashboard with the usual cards.

The easiest way is the ready-made [SkyLuma dashboard](skyluma-dashboard.md) or the
[SkyLuma card](card.md). Neither needs YAML. This page is for a dashboard made only of the cards that ship with Home
Assistant.

It offers two ready-made views. The first tells at a glance what to do
now: one tile for each kind of advice, then the conditions outdoors, the
forecast and the air quality. Tap a recommendation to open the second view, which shows the full
explanation, the limits in use and your feedback. Both use only cards that ship
with Home Assistant, and only entities that are enabled from the start.

![The main view in three columns: tiles with the advice and the feedback button, the conditions outdoors with the forecast, and the air quality with the UV index and the credits](images/dashboard.png)

![The details view: the reasons for ventilating with a table of values and limits, the feedback with two of three ratings, laundry drying, motorcycle riding, and the data source with the credits](images/dashboard-details.png)

## Reading a tile

The headline is the advice. The line under it gives the main reason and, for
laundry and riding, the time that matters: when to start, how long it lasts or
when it gets better.

| Colour | Meaning |
| --- | --- |
| Green | Favourable |
| Red | Unfavourable |
| Amber | In between, or uncertain |
| Blue | Nothing to do |
| Grey | Not enough data |

**It was too cold** appears only while a recommendation can be rated, and one
tap rates it. A recommendation that has ended can still be rated for an hour.
The tile then reads **Last time was too cold**, because a rating is about that
earlier recommendation and not about the present advice.

**Ventilate with caution**, in amber, stands in place of **Ventilate briefly** while the
[outdoor conditions](ventilation-conditions.md) are less favourable or unfavourable, for
example in a thunderstorm. The tile **Outdoors now** below it says why.

A line that is too long for a narrow screen or a large font is cut off at its
end. The reason comes first, and the details have the rest.

## Adding it

The views go on a dashboard that you edit yourself. Skip step 1 if you
already have one.

1. Go to **Settings → Dashboards**, choose **Add dashboard** and then **New
   dashboard from scratch**, give it a title and choose **Create**. It appears in
   the sidebar.
2. Open the dashboard, choose **Edit dashboard** (pencil icon) and then **Add
   view** (plus icon).
3. In the dialog open the menu (three dots) and choose **Edit in YAML**.
4. Replace the content with [the main view](#the-main-view), [adjust the entity
   IDs](#entity-ids) if needed, and choose **Save**.
5. Do the same once more with [the details](#the-details), then choose **Done**.

A new dashboard starts with an empty view, which you can delete.

### Coming from the earlier single view

The earlier version of this page had one view with everything in it. An update
of the integration never changes a dashboard, so that view goes on working. To
move to the two new ones:

1. Add both views as above, beside the old one. Use the same prefix.
2. Compare. Whatever you changed or added in the old view, such as cards of
   your own, names or colours, exists only there: copy those cards into the
   new views.
3. Delete the old view when nothing is missing. Open the dashboard, choose
   **Edit dashboard**, select the old view's tab, and choose the pencil on that
   tab, not the one that belongs to the dashboard's title. Then choose
   **Delete view**. This removes only that view. Do not delete the dashboard
   itself under **Settings → Dashboards**: that would remove all its views, the
   new ones included. Until you delete the old view you can go back at any time.

The old view had no `path`, so nothing collides. If you add the new views a
second time, for example after an update of this page, replace the YAML of the
existing ones instead of adding more: two views with the same `path` make the
tiles open only the first.

To keep the old view and only gain the short advice, copy the advice tiles of
the main view into it and add the details view.

### Adding the outdoor warning to views you already have

An update of the integration does not change your views. Until you change them they go
on saying **Ventilate now** in green also in a thunderstorm. Replace the YAML of both views
with that below. If you changed yours, copy these cards instead: from the main view the
tile **Ventilate briefly** (called **Ventilate now** in older copies), the tile
**Ventilate with caution** and the two tiles **Outdoors now**, each with all its
conditions, and from the details the card that begins with
`{% set c = 'sensor.skyluma_home_ventilation_conditions' %}`. This needs SkyLuma 0.5.0 or
newer, which has the **Ventilation conditions** sensor.

### Completing the credits in views you already have

If your SkyLuma server uses OpenWeather, an older copy of these views names it without
the link, licence and logo it asks for. Replace the last card of the main view with the
one below, and add the last card of the details. To take over the new arrangement of the
details as well, replace the YAML of that whole view.

### Entity IDs

The views name twenty-one entities: `weather.skyluma_home` and others starting
with `sensor.skyluma_home_` or `button.skyluma_home_`. The part after
`skyluma_` comes from the name of the entry at the time it was added:

| Entry | Prefix |
| --- | --- |
| Your home location, with Home Assistant's default name "Home" | `skyluma_home`: nothing to change |
| Your home location, with another name, such as "Beach house" | `skyluma_beach_house` |
| Another location inside a zone, such as "Office" | `skyluma_office` |
| A location you named yourself, such as "Volos" | `skyluma_volos` |
| One from version 0.6.1 or older, named "Location" or "Location 2" | `skyluma_location` or `skyluma_location_2` |

A new name does not change the IDs of entities that are there already.

To find yours, open **Settings → Devices & services → SkyLuma**, open the
device, select an entity and look at its entity ID in the settings. Then replace
every `skyluma_home` in both views with your prefix. Entities you renamed
yourself need their own IDs: a card that says *Entity not found* names one of
those. No indoor sensor is named in the views,
so there is nothing to adjust for it.

For a second location, copy the first section of the main view with its prefix
and the name of the place as its heading. Give the details of that place their
own `path`, and name it in the `navigation_path` of the copied tiles.

### The main view

```yaml
type: sections
max_columns: 3
title: SkyLuma
path: skyluma
icon: mdi:window-open-variant
sections:
  - type: grid
    cards:
      - type: heading
        heading: Now
        heading_style: title
        icon: mdi:home-outline
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: Ventilate briefly
        icon: mdi:window-open-variant
        color: '#2e9e4f'
        state_content: summary
        tap_action: &details
          action: navigate
          navigation_path: skyluma-details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: ventilate
          - condition: template
            value_template: "{{ states('sensor.skyluma_home_ventilation_conditions') not in ['less_favourable', 'unfavourable'] }}"
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: Ventilate with caution
        icon: mdi:window-open-variant
        color: '#d98200'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: ventilate
          - condition: state
            entity: sensor.skyluma_home_ventilation_conditions
            state:
              - less_favourable
              - unfavourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_conditions
        name: Outdoors now
        icon: mdi:alert
        color: '#d98200'
        state_content:
          - state
          - summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: ventilate
          - condition: state
            entity: sensor.skyluma_home_ventilation_conditions
            state: less_favourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_conditions
        name: Outdoors now
        icon: mdi:alert
        color: '#db4437'
        state_content:
          - state
          - summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: ventilate
          - condition: state
            entity: sensor.skyluma_home_ventilation_conditions
            state: unfavourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: No need to ventilate
        icon: mdi:check-circle-outline
        color: '#0288d1'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: no_action_needed
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: Ventilation uncertain
        icon: mdi:window-open-variant
        color: '#d98200'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: no_recommendation
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: Keep windows closed
        icon: mdi:window-closed-variant
        color: '#db4437'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: do_not_ventilate
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_ventilation_recommendation
        name: 'Ventilation: not enough data'
        icon: mdi:help-circle-outline
        color: '#8a8a8a'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state:
              - insufficient_data
              - unknown
              - unavailable
        grid_options:
          columns: 12
      - type: tile
        entity: button.skyluma_home_too_cold
        name: It was too cold
        icon: mdi:snowflake-alert
        color: light-blue
        hide_state: true
        tap_action: &too_cold
          action: perform-action
          perform_action: button.press
          target:
            entity_id: button.skyluma_home_too_cold
        icon_tap_action: *too_cold
        visibility:
          - condition: state
            entity: sensor.skyluma_home_feedback
            state: active
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_feedback
        name: Last time was too cold
        icon: mdi:snowflake-alert
        color: light-blue
        tap_action: *too_cold
        icon_tap_action: *too_cold
        visibility:
          - condition: state
            entity: sensor.skyluma_home_feedback
            state: previous
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_laundry_drying
        name: Hang laundry out now
        icon: mdi:tshirt-crew
        color: '#2e9e4f'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_laundry_drying
            state: favourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_laundry_drying
        name: Laundry can go out, not ideal
        icon: mdi:tshirt-crew-outline
        color: '#d98200'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_laundry_drying
            state: less_favourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_laundry_drying
        name: Don't hang laundry out now
        icon: mdi:hanger
        color: '#db4437'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_laundry_drying
            state: unfavourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_laundry_drying
        name: 'Laundry: not enough data'
        icon: mdi:help-circle-outline
        color: '#8a8a8a'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_laundry_drying
            state:
              - unknown
              - unavailable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_motorcycle_riding
        name: Good weather for riding
        icon: mdi:motorbike
        color: '#2e9e4f'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_motorcycle_riding
            state: favourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_motorcycle_riding
        name: Less favourable for riding
        icon: mdi:motorbike
        color: '#d98200'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_motorcycle_riding
            state: less_favourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_motorcycle_riding
        name: Poor weather for riding
        icon: mdi:motorbike-off
        color: '#db4437'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_motorcycle_riding
            state: unfavourable
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_motorcycle_riding
        name: Riding weather unknown
        icon: mdi:help-circle-outline
        color: '#8a8a8a'
        state_content: summary
        tap_action: *details
        icon_tap_action: *details
        visibility:
          - condition: state
            entity: sensor.skyluma_home_motorcycle_riding
            state:
              - unknown
              - unavailable
        grid_options:
          columns: 12
  - type: grid
    cards:
      - type: heading
        heading: Outdoors now
        heading_style: title
        icon: mdi:home-thermometer-outline
      - type: tile
        entity: sensor.skyluma_home_outdoor_temperature
        name: Temperature
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_apparent_temperature
        name: Feels like
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_outdoor_humidity
        name: Humidity
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_wind_speed
        name: Wind
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_precipitation_probability
        name: Chance of rain
        grid_options:
          columns: 12
      - type: heading
        heading: Forecast
        heading_style: subtitle
        icon: mdi:weather-partly-cloudy
      - type: weather-forecast
        entity: weather.skyluma_home
        show_current: true
        show_forecast: true
        forecast_type: daily
  - type: grid
    cards:
      - type: heading
        heading: Air quality and sun
        heading_style: title
        icon: mdi:air-filter
      - type: tile
        entity: sensor.skyluma_home_european_aqi
        name: European AQI
        state_content:
          - state
          - category
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_outdoor_pm2_5
        name: PM2.5
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_outdoor_pm10
        name: PM10
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_uv_index
        name: UV index
        state_content:
          - state
          - category
        grid_options:
          columns: 12
      - type: markdown
        content: |-
          {# Its first sentence. The second is about the UV index. #}
          {% set weather = (state_attr('weather.skyluma_home', 'attribution') or '').split('. ')[0].rstrip('.') %}
          {% set air = state_attr('sensor.skyluma_home_european_aqi', 'attribution') %}
          {% set open_meteo = '[Open-Meteo.com](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)' %}
          {% set cams = 'Air quality and UV from [Copernicus CAMS](https://atmosphere.copernicus.eu/)' %}
          {% if 'Open-Meteo' in weather %}
          {% set credits = ['Data by ' ~ open_meteo] + ([cams] if air else []) %}
          {% else %}
          {% set open_weather = 'Weather data provided by [OpenWeather](https://openweathermap.org/), [ODbL](https://opendatacommons.org/licenses/odbl/)' %}
          {% set credits = ([open_weather if 'OpenWeather' in weather else weather] if weather else []) + ([cams ~ ' by ' ~ open_meteo] if air else []) %}
          {% endif %}
          {{ (credits + ['Adapted by SkyLuma']) | join(' · ') if credits }}
          {% if 'OpenWeather' in weather %}

          <picture><source media="(prefers-color-scheme: dark)" srcset="/skyluma_card/openweather-logo-negative.png"><img src="/skyluma_card/openweather-logo.png" width="91" height="40" alt=""></picture>
          {% endif %}
```

### The details

This is a subview: it has no tab of its own and opens from the tiles.

```yaml
type: sections
max_columns: 3
title: SkyLuma details
path: skyluma-details
icon: mdi:information-outline
subview: true
sections:
  - type: grid
    cards:
      - type: heading
        heading: Ventilation
        heading_style: title
        icon: mdi:window-open-variant
      - type: markdown
        content: |-
          {% set r = 'sensor.skyluma_home_ventilation_recommendation' %}
          {% set why = {
            'no_action_needed': 'The indoor PM2.5 is below its limit, so there is nothing to air out.',
            'do_not_ventilate': 'An outdoor value is beyond its limit, whatever the indoor air is like.'
          } %}
          {{ (why.get(states(r)) if state_attr(r, 'indoor_humidity_threshold') is none) or state_attr(r, 'explanation') or 'No recommendation at the moment. It returns by itself when the data source answers.' }}
      - type: markdown
        content: |-
          {% set c = 'sensor.skyluma_home_ventilation_conditions' %}
          **Outdoors now: {{ state_translated(c) }}.** The advice above goes by PM2.5, temperature and humidity only. Take the outdoor conditions into account as well.

          {{ state_attr(c, 'explanation') }}
        visibility:
          - condition: state
            entity: sensor.skyluma_home_ventilation_recommendation
            state: ventilate
          - condition: state
            entity: sensor.skyluma_home_ventilation_conditions
            state:
              - less_favourable
              - unfavourable
      - type: markdown
        content: |-
          {% set r = 'sensor.skyluma_home_ventilation_recommendation' %}
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          {% macro v(x) %}{{ x if x is not none and x not in ['unknown', 'unavailable'] else '–' }}{% endmacro %}
          | | Now | Ventilate | Avoid |
          | :-- | --: | --: | --: |
          | Indoor PM2.5 | {{ v(state_attr(r, 'indoor_pm25')) }} | ≥ {{ v(state_attr(r, 'indoor_pm25_threshold')) }} | |
          | Outdoor PM2.5 | {{ v(state_attr(r, 'outdoor_pm25')) }} | ≤ {{ v(state_attr(r, 'outdoor_pm25_clean_threshold')) }} | ≥ {{ v(state_attr(r, 'outdoor_pm25_polluted_threshold')) }} |
          | Outdoor {{ u }} | {{ v(state_attr(r, 'outdoor_temperature')) }} | ≥ {{ v(states(m)) }} | < {{ v(states(m)) }} |
          {%- if state_attr(r, 'indoor_humidity_threshold') is not none %}
          | Indoor humidity % | {{ v(state_attr(r, 'indoor_humidity')) }} | ≥ {{ state_attr(r, 'indoor_humidity_threshold') }} | |
          {%- endif %}

          PM2.5 in μg/m³. Indoors from your sensor; outdoor PM2.5 is a {{ state_attr(r, 'outdoor_pm25_kind') or 'forecast' }}, the temperature {{ 'a forecast' if state_attr(r, 'outdoor_temperature_kind') == 'forecast' else 'an estimate' }}.
          {% if 'outdoor_temperature_too_high' in (state_attr(r, 'reasons') or []) %}
          It is too hot outside at present, which the table does not show.
          {% endif %}
          {% set inside, outside = state_attr(r, 'indoor_absolute_humidity'), state_attr(r, 'outdoor_absolute_humidity') %}
          {% if inside is not none and outside is not none %}
          Moisture in the air: {{ outside }} g/m³ outdoors, {{ inside }} g/m³ indoors. {{ 'It does not change the advice.' if state_attr(r, 'indoor_humidity_threshold') is none else 'Against humidity, ventilating is advised when it is at least 2 g/m³ less outdoors.' }}
          {% endif %}
  - type: grid
    cards:
      - type: heading
        heading: Your ventilation feedback
        heading_style: title
        icon: mdi:thumbs-up-down-outline
      - type: markdown
        content: |-
          {% set f = 'sensor.skyluma_home_feedback' %}
          {% set at = state_attr(f, 'recommended_at') %}
          {% set ended = state_attr(f, 'recommendation_ended_at') %}
          {% set until = state_attr(f, 'can_be_rated_until') %}
          {% macro t(x) %}{{ (x | as_datetime | as_local).strftime('%H:%M') }}{% endmacro %}
          {% set s = states(f) %}
          {% if s == 'active' %}
          Recommended since **{{ t(at) }}**. Was the room too cold when you aired it?
          {% elif s == 'previous' %}
          The recommendation from {{ t(at) }} to {{ t(ended) }} can be rated until **{{ t(until) }}**. A rating is about that one, not the present advice.
          {% elif s == 'already_rated' %}
          Thanks, the recommendation of {{ t(at) }} is rated. The next rating counts when ventilation is recommended again.
          {% elif s == 'expired' %}
          The last recommendation ended at {{ t(ended) }}, more than an hour ago. You can give feedback after the next one.
          {% elif s == 'limit_reached' %}
          The minimum outdoor temperature cannot be raised further. Lower it under Configure, or reset what was learned.
          {% else %}
          You can give feedback once ventilation has been recommended.
          {% endif %}
      - type: tile
        entity: button.skyluma_home_too_cold
        name: It was too cold
        icon: mdi:snowflake-alert
        color: light-blue
        hide_state: true
        tap_action: &too_cold
          action: perform-action
          perform_action: button.press
          target:
            entity_id: button.skyluma_home_too_cold
        icon_tap_action: *too_cold
        visibility:
          - condition: state
            entity: sensor.skyluma_home_feedback
            state: active
        grid_options:
          columns: 12
      - type: tile
        entity: sensor.skyluma_home_feedback
        name: Last time was too cold
        icon: mdi:snowflake-alert
        color: light-blue
        tap_action: *too_cold
        icon_tap_action: *too_cold
        visibility:
          - condition: state
            entity: sensor.skyluma_home_feedback
            state: previous
        grid_options:
          columns: 12
      - type: markdown
        content: |-
          {% set c = 'sensor.skyluma_home_too_cold_ratings' %}
          {% set needed = state_attr(c, 'ratings_needed') | int(3) %}
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          **{{ states(c) ~ ' of ' ~ needed if has_value(c) else '–' }}** ratings towards one step up of the minimum outdoor temperature. Each must be about a different recommendation.
          {% if has_value(m) %}
          Minimum: {{ state_attr(m, 'configured_minimum') }} {{ u }} configured + {{ state_attr(m, 'learned_adjustment') }} {{ u }} learned.
          {% endif %}
      - type: tile
        entity: button.skyluma_home_reset_learned_temperature
        name: Reset learned temperature
        icon: mdi:restore
        hide_state: true
        tap_action:
          action: perform-action
          perform_action: button.press
          target:
            entity_id: button.skyluma_home_reset_learned_temperature
          confirmation:
            text: Return to the configured minimum and clear the ratings?
        icon_tap_action:
          action: none
        grid_options:
          columns: 12
  - type: grid
    cards:
      - type: heading
        heading: Laundry drying
        heading_style: title
        icon: mdi:hanger
      - type: markdown
        content: |-
          {% set e = 'sensor.skyluma_home_laundry_drying' %}
          {{ (state_attr(e, 'explanation') or 'No assessment at the moment.') | replace('. ', '.\n\n') }}
  - type: grid
    cards:
      - type: heading
        heading: Motorcycle riding
        heading_style: title
        icon: mdi:motorbike
      - type: markdown
        content: |-
          {% set e = 'sensor.skyluma_home_motorcycle_riding' %}
          {{ (state_attr(e, 'explanation') or 'No assessment at the moment.') | replace('. ', '.\n\n') }}

          From the hourly forecast, which can differ from *Outdoors now*. Weather only: the state of the road and official warnings are not known.
  - type: grid
    column_span: 2
    cards:
      - type: heading
        heading: Data source
        heading_style: title
        icon: mdi:cloud-check-outline
      - type: tile
        entity: sensor.skyluma_home_service_status
        name: Service
        grid_options:
          columns: 6
      - type: tile
        entity: sensor.skyluma_home_weather_last_update
        name: Last answer
        grid_options:
          columns: 6
      - type: markdown
        content: Outdoor values are model output for the area, not measurements at your address.
        grid_options:
          columns: 12
      - type: markdown
        content: |-
          {# Its first sentence. The second is about the UV index. #}
          {% set weather = (state_attr('weather.skyluma_home', 'attribution') or '').split('. ')[0].rstrip('.') %}
          {% set air = state_attr('sensor.skyluma_home_european_aqi', 'attribution') %}
          {% set open_meteo = '[Open-Meteo.com](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)' %}
          {% set cams = 'Air quality and UV from [Copernicus CAMS](https://atmosphere.copernicus.eu/)' %}
          {% if 'Open-Meteo' in weather %}
          {% set credits = ['Data by ' ~ open_meteo] + ([cams] if air else []) %}
          {% else %}
          {% set open_weather = 'Weather data provided by [OpenWeather](https://openweathermap.org/), [ODbL](https://opendatacommons.org/licenses/odbl/)' %}
          {% set credits = ([open_weather if 'OpenWeather' in weather else weather] if weather else []) + ([cams ~ ' by ' ~ open_meteo] if air else []) %}
          {% endif %}
          {{ (credits + ['Adapted by SkyLuma']) | join(' · ') if credits }}
          {% if 'OpenWeather' in weather %}

          <picture><source media="(prefers-color-scheme: dark)" srcset="/skyluma_card/openweather-logo-negative.png"><img src="/skyluma_card/openweather-logo.png" width="91" height="40" alt=""></picture>
          {% endif %}
        grid_options:
          columns: full
```

## What the views show

- **Now**: the advice on ventilating, on drying laundry and on the weather for
  riding a motorcycle, and the "It was too cold" tile while a rating is
  possible. Bad conditions outdoors are named below the advice to ventilate. Leave out
  the tiles for any recommendations you do not need.
- **Outdoors now** and **Forecast**: temperature, how it feels, humidity, wind
  and the chance of rain in the present hour, then the days ahead.
- **Air quality and sun**: the European AQI and the UV index with their
  categories, and the particulate values. The last card credits the sources of
  the data in one line, with links to each provider and its licence. Which providers it
  names follows from the `attribution` attribute of the entities. The details end with the same card.
  OpenWeather, which a SkyLuma server may use, also asks for its logo. Its light
  version is for dark mode on your device: if you chose a dark theme on a device in light
  mode, or the other way round, put the file name you need in both places. Keep this card
  when you change the views: the providers require the credit.
- **Details**: why the advice is what it is; for ventilation the present values
  beside the limits and where they come from, for laundry and riding the
  explanation with the times and what could not be checked; what a rating would be about and how many
  count so far; how the minimum outdoor temperature is composed, and the reset,
  which asks before it acts; and whether the data source is working.

A value that is missing shows as *Unavailable* or *Unknown* on its tile, and
the advice turns grey when it cannot be given.

Texts written in the views themselves, such as the headlines and the feedback
messages, are in English; change them as you like. Translated states
follow the language of your profile, and entity names that of Home Assistant itself. The
[ready-made dashboard](skyluma-dashboard.md) is in [your language](card.md#language).

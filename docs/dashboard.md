# Example dashboard

The integration works without any dashboard configuration: its entities are on
the device page under **Settings → Devices & services → SkyLuma**, and you can
add any of them to a dashboard with the usual cards.

This page offers a ready-made view: the recommendation with its explanation
and the feedback controls first, then the conditions outdoors, the forecast,
air quality and whether the data source is being reached. It uses only cards
that ship with Home Assistant, and only entities that are enabled from the
start.

![The example view](images/dashboard.png)

The **Laundry drying** sensor is not part of this view. [Laundry
drying](laundry.md#examples) has a card for it that you can add to any view.

The picture is of a location that uses a SkyLuma server. With Open-Meteo
Direct the credit in the last card ends without "adapted by SkyLuma".

## Adding it

The view goes on a dashboard that you edit yourself. Skip step 1 if you
already have one.

1. Go to **Settings → Dashboards**, choose **Add dashboard** and then **New
   dashboard from scratch**, give it a title and choose **Create**. It appears in
   the sidebar.
2. Open the dashboard, choose **Edit dashboard** (pencil icon) and then **Add
   view** (plus icon).
3. In the dialog open the menu (three dots) and choose **Edit in YAML**.
4. Replace the content with the view below, [adjust the entity
   IDs](#entity-ids) if needed, choose **Save** and then **Done**.

A new dashboard starts with an empty view, which you can delete.

### Entity IDs

The view names eighteen entities: `weather.skyluma_home` and others starting
with `sensor.skyluma_home_` or `button.skyluma_home_`. The part after
`skyluma_` comes from the name of the entry at the time it was added:

| Entry | Prefix |
| --- | --- |
| Your home location, with Home Assistant's default name "Home" | `skyluma_home`: nothing to change |
| Your home location, with another name, such as "Beach house" | `skyluma_beach_house` |
| Another location inside a zone, such as "Office" | `skyluma_office` |
| Another location elsewhere, named "Location" | `skyluma_location` |
| A second entry whose name is taken, such as "Location 2" | `skyluma_location_2` |

To find yours, open **Settings → Devices & services → SkyLuma**, open the
device, select an entity and look at its entity ID in the settings. Then replace
every `skyluma_home` in the view with your prefix. Entities you renamed yourself
need their own IDs: a card that says
*Entity not found* names one of those. No indoor sensor is named in the view,
so there is nothing to adjust for it.

```yaml
type: sections
max_columns: 3
title: SkyLuma
icon: mdi:window-open-variant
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
          {% set kind = {'ventilate': 'success', 'do_not_ventilate': 'warning', 'insufficient_data': 'error'}.get(states(r), 'info') %}
          {% if has_value(r) %}
          <ha-alert alert-type="{{ kind }}">{{ state_attr(r, 'explanation') }}</ha-alert>
          {% else %}
          <ha-alert alert-type="warning" title="No recommendation at the moment">The data source is not answering. The recommendation returns by itself when it does.</ha-alert>
          {% endif %}
      - type: markdown
        content: |-
          {% set f = 'sensor.skyluma_home_feedback' %}
          {% set at = state_attr(f, 'recommended_at') %}
          {% set ended = state_attr(f, 'recommendation_ended_at') %}
          {% set until = state_attr(f, 'can_be_rated_until') %}
          {% macro t(x) %}{{ (x | as_datetime | as_local).strftime('%H:%M') }}{% endmacro %}
          {% set s = states(f) %}
          {% if s == 'active' %}
          Recommended since **{{ t(at) }}**. If you aired the room and it was too cold, say so:
          {% elif s == 'previous' %}
          The recommendation from {{ t(at) }} to {{ t(ended) }} can be rated until **{{ t(until) }}**. A rating now is about that one, not about the present advice.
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
        hide_state: true
        tap_action:
          action: perform-action
          perform_action: button.press
          target:
            entity_id: button.skyluma_home_too_cold
        icon_tap_action:
          action: perform-action
          perform_action: button.press
          target:
            entity_id: button.skyluma_home_too_cold
        grid_options:
          columns: 12
      - type: markdown
        content: |-
          {% set r = 'sensor.skyluma_home_ventilation_recommendation' %}
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          {% set c = 'sensor.skyluma_home_too_cold_ratings' %}
          {% set needed = state_attr(c, 'ratings_needed') | int(3) %}
          {% set indoor = state_attr(r, 'indoor_pm25') %}
          {% macro v(x, unit) %}{{ x ~ ' ' ~ unit if x is not none and x not in ['unknown', 'unavailable'] else '–' }}{% endmacro %}
          **Feedback progress: {{ states(c) ~ '/' ~ needed if has_value(c) else '–' }}**

          After {{ needed }} "too cold" ratings, each on a different recommendation, the minimum outdoor temperature rises by one step and the count starts again.

          | | |
          | :-- | --: |
          | Indoor PM2.5 now | {{ v(indoor, 'μg/m³') }} |
          | Ventilation is called for from | {{ v(state_attr(r, 'indoor_pm25_threshold'), 'μg/m³') }} |
          | Outdoor PM2.5 must be at most | {{ v(state_attr(r, 'outdoor_pm25_clean_threshold'), 'μg/m³') }} |
          | Outdoor temperature must be at least | {{ v(states(m), u) }} |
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
      - type: heading
        heading: SkyLuma
        heading_style: subtitle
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
        content: |-
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          Outdoor values are model output for the area, not measurements at your address.

          {% if has_value(m) %}
          Minimum outdoor temperature: **{{ states(m) }} {{ u }}** = {{ state_attr(m, 'configured_minimum') }} {{ u }} configured + {{ state_attr(m, 'learned_adjustment') }} {{ u }} learned from your ratings.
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
      - type: markdown
        content: |-
          {% set weather = state_attr('weather.skyluma_home', 'attribution') %}
          {% set air = state_attr('sensor.skyluma_home_european_aqi', 'attribution') %}
          {{ weather or '' }} {{ air or '' }}
          [Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
```

## What it shows

- **Ventilation**: the recommendation with its explanation, coloured by kind;
  whether a rating is possible and what it would be about; the "It was too
  cold" tile, which rates when it is tapped; the feedback progress; and the
  indoor value beside the limits in use.
- **Outdoors now** and **Forecast**: temperature, how it feels, humidity, wind
  and the chance of rain in the present hour, then the days ahead.
- **Air quality and sun**: the European AQI and the UV index with their
  categories, and the particulate values.
- **SkyLuma**: whether the data source is working, when it last answered, how
  the minimum outdoor temperature is composed, and the reset, which asks
  before it acts. The last card credits the sources of the data, in the words the
  entities give in their `attribution` attribute, with links to Open-Meteo and
  to the licence.

A value that is missing shows as *Unavailable* or *Unknown* on its tile, and
the view says so in words when no recommendation can be given.

Texts written in the view itself, such as the headings and the feedback
messages, are in English. Entity states and names follow your language where a
translation exists.

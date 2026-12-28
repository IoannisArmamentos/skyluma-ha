# Example dashboard

The integration works without any dashboard configuration: its entities are on
the device page under **Settings → Devices & services → SkyLuma**, and you can
add any of them to a dashboard with the usual cards.

This page offers two ready-made views. The first tells at a glance what to do
now: one tile for each kind of advice, then the conditions outdoors, the
forecast and the air quality. Tap an advice for the second one, with the full
explanation, the limits in use and your feedback. Both use only cards that ship
with Home Assistant, and only entities that are enabled from the start.

![The example view](images/dashboard.png)

![The details](images/dashboard-details.png)

The pictures are of a location that uses a SkyLuma server. With Open-Meteo
Direct the credit in the last card ends without "adapted by SkyLuma".

## Reading a tile

The headline is the advice. The line under it gives the main reason and, for
laundry, when to start.

| Colour | Meaning |
| --- | --- |
| Green | Favourable |
| Red | Unfavourable |
| Amber | In between, or uncertain |
| Blue | Nothing to do |
| Grey | Not enough data |

**It was too cold** appears only while a recommendation can be rated, and one
tap rates it. A recommendation that has ended can still be rated for an hour;
the details say which one a rating is about.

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

### Entity IDs

The views name nineteen entities: `weather.skyluma_home` and others starting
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
        name: Ventilate now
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
            state:
              - active
              - previous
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
          {% set weather = state_attr('weather.skyluma_home', 'attribution') %}
          {% set air = state_attr('sensor.skyluma_home_european_aqi', 'attribution') %}
          {{ weather or '' }} {{ air or '' }}
          [Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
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
          {% set e = 'sensor.skyluma_home_ventilation_recommendation' %}
          {{ (state_attr(e, 'explanation') or 'No recommendation at the moment. It returns by itself when the data source answers.') | replace('. ', '.\n\n') }}
      - type: markdown
        content: |-
          {% set r = 'sensor.skyluma_home_ventilation_recommendation' %}
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          {% macro v(x) %}{{ x if x is not none and x not in ['unknown', 'unavailable'] else '–' }}{% endmacro %}
          | | Now | To ventilate |
          | :-- | --: | --: |
          | Indoor PM2.5 (μg/m³) | {{ v(state_attr(r, 'indoor_pm25')) }} | from {{ v(state_attr(r, 'indoor_pm25_threshold')) }} |
          | Outdoor PM2.5 (μg/m³) | {{ v(state_attr(r, 'outdoor_pm25')) }} | up to {{ v(state_attr(r, 'outdoor_pm25_clean_threshold')) }} |
          | Outdoors ({{ u }}) | {{ v(state_attr(r, 'outdoor_temperature')) }} | from {{ v(states(m)) }} |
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
        heading: Your feedback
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
            state:
              - active
              - previous
        grid_options:
          columns: 12
      - type: markdown
        content: |-
          {% set c = 'sensor.skyluma_home_too_cold_ratings' %}
          {% set needed = state_attr(c, 'ratings_needed') | int(3) %}
          {% set m = 'sensor.skyluma_home_minimum_outdoor_temperature' %}
          {% set u = state_attr(m, 'temperature_unit') or '' %}
          **"Too cold" ratings: {{ states(c) ~ ' of ' ~ needed if has_value(c) else '–' }}**

          After {{ needed }}, each on a different recommendation, the minimum outdoor temperature rises by one step.
          {% if has_value(m) %}
          It is **{{ states(m) }} {{ u }}** now: {{ state_attr(m, 'configured_minimum') }} {{ u }} configured + {{ state_attr(m, 'learned_adjustment') }} {{ u }} learned.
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
      - type: heading
        heading: Data source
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
        content: Outdoor values are model output for the area, not measurements at your address.
```

## What the views show

- **Now**: the advice on ventilating and on drying laundry, and the "It was too
  cold" tile while a rating is possible.
- **Outdoors now** and **Forecast**: temperature, how it feels, humidity, wind
  and the chance of rain in the present hour, then the days ahead.
- **Air quality and sun**: the European AQI and the UV index with their
  categories, and the particulate values. The last card credits the sources of
  the data, in the words the entities give in their `attribution` attribute,
  with links to Open-Meteo and to the licence.
- **Details**: both explanations in full, with what could not be checked; the
  present values beside the limits; what a rating would be about and how many
  count so far; how the minimum outdoor temperature is composed, and the reset,
  which asks before it acts; and whether the data source is working.

A value that is missing shows as *Unavailable* or *Unknown* on its tile, and
the advice turns grey when it cannot be given.

Texts written in the views themselves, such as the headlines and the feedback
messages, are in English. Entity states and names follow your language where a
translation exists.

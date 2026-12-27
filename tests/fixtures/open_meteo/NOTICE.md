# Data in this folder

The files here are test data, not code. The MIT licence of this repository
covers the code; it does not cover the weather and air-quality data below,
which stays under its own licence.

## Where it comes from

- `weather/longyearbyen_polar_night`, `weather/mcmurdo_midnight_sun`: answers
  of the Open-Meteo Weather Forecast API.
- `air_quality/belgium`, `air_quality/kiritimati`,
  `air_quality/longyearbyen`: answers of the Open-Meteo Air Quality API.

Weather data by [Open-Meteo.com](https://open-meteo.com/), licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

The air-quality, UV and pollen values are from the Copernicus Atmosphere
Monitoring Service (CAMS) as provided by Open-Meteo.com under CC BY 4.0.
Contains modified Copernicus Atmosphere Monitoring Service information 2026;
neither the European Commission nor ECMWF is responsible for any use that may
be made of it.

## What was changed

- The files are stored gzipped and are otherwise the answers as the SkyLuma
  server project keeps them for its own tests.
- `weather/belgium_three_hours` and `weather/conditions_*` are not provider
  data: they are short synthetic answers in Open-Meteo's format, written to
  test how values and weather codes are assigned to an hour. Their place
  names only pick coordinates and a time zone.
- `air_quality/variant_*` are copies of the recorded answers above with
  values removed, replaced, set to chosen numbers or moved in time, as
  `cases.json` says for each. They are no longer what the provider said.
- `weather/variant_*` are synthetic like `weather/conditions_*`, with parts
  removed or changed.
- `*.expected.json.gz` are not provider data either: they are what the
  SkyLuma server's code makes of the answer beside them, for comparison.

The labels name a country or a place only to tell the files apart. An answer
is for the model grid cell its own `latitude` and `longitude` state.

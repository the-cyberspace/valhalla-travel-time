# Third-party notices

This repository contains only original code under the MIT license. It does not
bundle third-party code or data. At runtime it talks to software and data that
the user provides:

## Valhalla

- Project: https://github.com/valhalla/valhalla
- License: MIT ("Copyright (c) 2018 Valhalla contributors; Copyright (c)
  2015-2017 Mapillary AB, Mapzen")
- Use: the integration sends HTTP requests to the `/status` and `/route`
  endpoints of a Valhalla server run by the user. No Valhalla code is copied.

## OpenStreetMap data

- Routes, travel times and distances are derived from OpenStreetMap data
  loaded into the user's Valhalla server.
- License: Open Database License 1.0 (https://opendatacommons.org/licenses/odbl/).
- Attribution: "© OpenStreetMap contributors", see
  https://www.openstreetmap.org/copyright and the OSMF attribution guidelines
  (https://osmfoundation.org/wiki/Licence/Attribution_Guidelines). The sensors
  show "Route data © OpenStreetMap contributors (ODbL)" as their attribution.

## Brand icon

`custom_components/valhalla_travel_time/brand/*icon*.png` and `assets/icon-*.svg`
are an original drawing made for this project (MIT). They do not use the
Valhalla or OpenStreetMap logos.

## Test fixtures

`tests/fixtures/*.json` are shortened responses of a self-hosted Valhalla
3.9.3 server for a route between two public places (Utrecht and Amersfoort,
Netherlands), derived from OpenStreetMap data, © OpenStreetMap contributors (ODbL).

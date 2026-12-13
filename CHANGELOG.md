# Changelog

## 0.1.0 (2026-12-13)

First release.

- Config flow: server URL (tested with `/status`), origin and destination as
  entity or coordinates, travel mode car/bicycle/walking; one test route
  before the entry is created.
- Travel time (min) and distance (km) sensors on a service device.
- Options: travel mode and update interval (default 10 min, minimum 5).
- Reconfigure flow for the server URL.
- Action `valhalla_travel_time.get_travel_times` (response only).
- Diagnostics with the server address and all locations redacted.
- English and Dutch translations, brand icon.

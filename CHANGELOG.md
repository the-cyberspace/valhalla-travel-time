# Changelog

## 0.1.2 (2026-12-13)

- Manifest: `categories` set (`vehicles_transport`), so the Marketplace and the integrations page can
  group the integration. No functional changes.

## 0.1.1 (2026-12-13)

- German and French translations, next to English and Dutch.
- English and Dutch texts reviewed: Home Assistant terminology ("config
  entry", "configuratie-item"), clearer field descriptions.
- Error messages for invalid coordinates now name the origin or the
  destination in the user's language instead of an English word.
- Test that checks all translations for missing or extra keys and for
  matching placeholders.
- README: supported languages, how to contribute a translation, and a short
  Dutch section.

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

# Changelog

## 0.1.5 (2026-12-20)

- Fix: the User-Agent header that the integration sends to your Valhalla server said version 0.1.0, because the
  version was also written in `const.py` and was not updated. The version now comes from `manifest.json` (read with
  `async_get_integration`), so there is only one place to change it. Thanks to the Marketplace review for the tip.
- Test that the User-Agent carries the version from `manifest.json`.
- No other changes.

## 0.1.4 (2026-12-14)

- Fix: a server address that is not a URL (for example `not a url`) gave the misleading error "Could not reach a
  Valhalla server". The setup and **Reconfigure** now check the address first and show the new error `invalid_url`
  ("Enter a full web address that starts with http or https …") at the URL field, without sending a request. Only
  `http` and `https` addresses with a host name or IP address and a valid port are accepted. The error is translated
  in English, Dutch, German and French. (The options only hold the travel mode and the update interval; the server
  address is changed with Reconfigure.)
- Tests for the URL check in the setup, in Reconfigure, and for `is_valid_url` itself.
- README: status and statistics badges, the main screenshot and a short "See it in action" gallery at the top.
  Documentation only.

## 0.1.3 (2026-12-13)

- New icon in a light and a dark variant (`brand/icon.png`, `icon@2x.png`, `dark_icon.png`, `dark_icon@2x.png`),
  part of one calm icon family for all projects of the-cyberspace. SVG sources in `assets/` (they replace `docs/icon.svg`), rendered with
  `scripts/render_icons.py`.
- README: the icon at the top (light or dark, following the colour scheme of the reader), My Home Assistant badges
  to open the repository in the Marketplace and to start the setup, and a new screenshot of the integration page.
- No functional changes.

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

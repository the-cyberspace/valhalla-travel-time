# Compliance audit valhalla-travel-time — 13 December 2026

Licences, terms of use, data usage, privacy, Marketplace and the Home Assistant guidelines.
Checked against version 0.1.0. All sources were consulted on **2026-12-13**. This is not legal
advice, but a check against the primary sources.

Legend: **OK** = compliant · **OPEN** = not done yet · **n/a** = not applicable.

## 0. Summary

| # | Topic | Verdict |
|---|---|---|
| 1 | Code licence (MIT) and dependencies | OK — no requirements, no copied code |
| 2 | OpenStreetMap data licence (ODbL) and attribution | OK — attribution on every sensor, in the README and THIRD_PARTY_NOTICES |
| 3 | Terms of use of public Valhalla servers (FOSSGIS) | OK — no default URL, the README warns explicitly |
| 4 | Data usage | OK — only the user's own server, 1 request per route per interval (min. 5 min) |
| 5 | Privacy | OK — locations only go to the user's own server; diagnostics redact URL and locations; privacy check in CI |
| 6 | Marketplace | OK as far as it can be tested in a private repo — the validation action only runs after making it public |
| 7 | HA guidelines (Integration Quality Scale) | OK — Bronze and Silver complete; Gold mostly (repair issues open); Platinum: strict typing open |

## 1. Code licence and dependencies

| Requirement | Source | Status |
|---|---|---|
| OSI licence without restrictions on commercial use | https://www.hacs.xyz/docs/publish/include/ | OK — `LICENSE` MIT |
| Valhalla licence | https://github.com/valhalla/valhalla/blob/master/COPYING ("The MIT License (MIT) … Copyright (c) 2018 Valhalla contributors, Copyright (c) 2015-2017 Mapillary AB, Mapzen") | OK — no Valhalla code is bundled; only HTTP calls to `/status` and `/route`. Mentioned in THIRD_PARTY_NOTICES. |
| Python dependencies | `manifest.json` `requirements: []` | OK — only aiohttp from HA core (dependency-transparency) |
| Brand icon | own drawing (`assets/icon-light.svg`, `assets/icon-dark.svg`) | OK — no Valhalla or OSM logo used |
| Test fixtures | own Valhalla 3.9.3, route between two public points (Utrecht → Amersfoort), shortened | OK — derived from OSM, credited with ODbL attribution |

## 2. OpenStreetMap data (ODbL)

- **Licence:** Open Database License 1.0 — https://www.openstreetmap.org/copyright. Travel times and distances are
  a "Produced Work" of the database; for that the ODbL requires the source to be credited.
- **OSMF guideline:** https://osmfoundation.org/wiki/Licence/Attribution_Guidelines — the text "© OpenStreetMap
  contributors" and a reference to the licence/copyright page where the user sees the data.
- **Implementation:**
  - every sensor has `attribution: "Route data © OpenStreetMap contributors (ODbL)"` (HA shows this in the
    more-info dialog; checked in an empty HA 2026.12.2);
  - README section "Data and attribution" with links to openstreetmap.org/copyright, the ODbL and
    openstreetmap.org/fixthemap;
  - THIRD_PARTY_NOTICES describes the origin.
- **Verdict:** OK. The OSM data itself lives on the user's server; the user is responsible for their own
  extract (as with any self-hosted Valhalla).

## 3. Terms of use of public servers

FOSSGIS e.V. Nutzungsbedingungen (https://fossgis.de/arbeitsgruppen/osm-server/nutzungsbedingungen/), applies to
`valhalla1.openstreetmap.de` and `routing.openstreetmap.de`:

| Requirement (verbatim) | Status |
|---|---|
| "Maximum one request per second." | n/a for the integration (no default server); the README warns |
| "Explicitly recommended: The URLs of our services should not be hardcoded into the app." | OK — no URL in code, translations or README; only the example `http://valhalla.local:8002` |
| "Valid HTTP User-Agent identifying the application. User agents of libraries are not sufficient." | OK — `HomeAssistant-ValhallaTravelTime/0.1.0 (+https://github.com/the-cyberspace/valhalla-travel-time)`, checked in the request log of the test server |
| Attribution "Data: © OpenStreetMap contributors (ODbL)" + fixthemap link | OK — see §2 |

The README says explicitly: host it yourself; do not use public demo servers. There is no code that knows the FOSSGIS
hosts (`grep -ri openstreetmap.de` → 0 hits in the code).

## 4. Data usage

- Per config entry one POST `/route` per interval (default 10 min, minimum 5 min, enforced in
  `update_interval()` and in the NumberSelector), ~1–2 kB response with `directions_type: none` (no
  turn-by-turn directions).
- `/status` only during the config flow and the reconfigure step.
- No retry storm: on errors the DataUpdateCoordinator simply waits for the next interval; setup errors go
  through HA's own ConfigEntryNotReady back-off.
- No external services: no geocoding (Nominatim etc.), no telemetry, no map tiles.

## 5. Privacy

| Item | Status |
|---|---|
| Locations of persons/trackers only go to the server the user enters | OK |
| No locations in state attributes (recorder) — only travel time and distance | OK |
| Diagnostics: `url`, `origin_*`, `destination_*` → `**REDACTED**`; only the type (entity/coordinates) and the URL scheme remain | OK — tested (pytest + sandbox download) |
| No personal data of the author in repo/history | OK — `scripts/privacy_check.py` (CI job "privacy") rejects private IPs, `/config` paths, personal place/domain names and home coordinates (stored only as a hash); demos and tests use Utrecht/Amersfoort |

## 6. Marketplace

| Requirement | Source | Status |
|---|---|---|
| `hacs.json` with `name`, `homeassistant` | https://www.hacs.xyz/docs/publish/start/ | OK — `homeassistant: 2026.12.0`, `zip_release` with `valhalla_travel_time.zip` |
| One integration in `custom_components/<domain>/` | https://www.hacs.xyz/docs/publish/integration/ | OK |
| Brand icon in the repo | since HA 2026.x via `custom_components/<domain>/brand/icon.png` | OK — 256 px + 512 px (`icon@2x.png`); in the sandbox visible in "Add integration" and on the integration card |
| hassfest green | https://developers.home-assistant.io/blog/2020/04/16/hassfest/ | OK — locally (`ghcr.io/home-assistant/hassfest`) and in CI |
| Validation action (`hacs/action`, category integration) without errors | https://www.hacs.xyz/docs/publish/action/ | OPEN — the action refuses private repos; the job is ready with `if: !github.event.repository.private` |
| Real GitHub release | same | OK — v0.1.0 (private) via the release workflow on tag |
| Public repo, description, topics, issues enabled | https://www.hacs.xyz/docs/publish/include/ | OPEN — only after the owner's approval |
| No domain conflict with core | list of core components (dev) | OK — `valhalla_travel_time` does not exist in core |

## 7. Home Assistant Integration Quality Scale

Source: https://developers.home-assistant.io/docs/core/integration-quality-scale/ and the rule list in
`script/hassfest/quality_scale.py`. The full status per rule is in
`custom_components/valhalla_travel_time/quality_scale.yaml` (validated by hassfest).

- **Bronze — all done:** config flow with UI (`config-flow`), 100 % tested config flow
  (`config-flow-test-coverage`), `test-before-configure` (`/status` + one test route), `test-before-setup`
  (first refresh → retry), `unique-config-entry` (same server+route is aborted), `runtime-data`,
  `entity-unique-id`, `has-entity-name`, `action-setup` (action in `async_setup`), `appropriate-polling`
  (≥ 5 min), `brands`, `common-modules` (`coordinator.py`), `dependency-transparency`, `docs-*` in the README.
  `entity-event-setup` exempt (no event subscriptions).
- **Silver — all done:** `action-exceptions` (ServiceValidationError with translation keys), `config-entry-unloading`,
  `entity-unavailable` + `log-when-unavailable` (coordinator: one ERROR on failure, one INFO on recovery —
  seen in the sandbox), `parallel-updates` (0), `integration-owner`, `test-coverage` (100 %),
  `docs-configuration-parameters`/`docs-installation-parameters`. `reauthentication-flow` exempt (no
  authentication).
- **Gold — mostly:** `devices` (service device), `diagnostics`, `entity-device-class` (duration/distance),
  `entity-translations`, `exception-translations`, `icon-translations`, `reconfiguration-flow`,
  `docs-data-update`, `docs-examples`, `docs-known-limitations`, `docs-troubleshooting`, `docs-use-cases`,
  `docs-supported-functions`. **Open:** `repair-issues`.
- **Platinum:** `async-dependency` and `inject-websession` done (aiohttp via `async_get_clientsession`);
  **open:** `strict-typing`.

Manifest: `quality_scale: silver`, `integration_type: service`, `iot_class: local_polling`, `config_flow: true`.

## 8. Tests

| Test | Result |
|---|---|
| pytest (pytest-homeassistant-custom-component 0.13.375 = HA 2026.10.4, Python 3.14) | 40 passed, coverage 100 % (config flow, options, reconfigure, coordinator, sensors, unload, diagnostics, action, helpers) |
| ruff check + format | clean |
| hassfest (local, image `ghcr.io/home-assistant/hassfest`) | 0 errors |
| Empty HA **2026.12.2** in sandbox LXC 107 (container `valhalla-ha`, own port, no internet) with a Valhalla test server (`valhalla-mock`: `/status` + `/route` in Valhalla 3.9.3 format) | Config flow via the real UI (Playwright) in **en** and **nl**: error message for an unreachable server, route with coordinates (bicycle) and with a zone entity (walking), entry loaded, 2 sensors per route, service device, action `get_travel_times` responds, options flow, diagnostics redacted, failure + recovery. **0 console errors** from the integration (the only 404s were `/api/brands` of core integrations: the sandbox has no internet). |
| The administrator's real Valhalla | not reachable from the sandbox (the sandbox blocks the LAN; no firewall changed). The response format of the fixtures was recorded from a real Valhalla 3.9.3. |

## 9. Open items before making the repo public

1. Make the repo public (only after approval); the validation action (`hacs/action`) must then be green;
   then a new release (v0.1.1) so that the latest release comes after a green run.
2. Test installation via the real Marketplace (custom repository); requires a linked GitHub account in HA.
3. Optional: `repair-issues` (e.g. a notice when the server is unreachable for a long time) and `strict-typing`.
4. Known limitation: servers behind authentication (API key header/basic auth) are not supported.

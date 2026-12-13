# Compliance-audit valhalla-travel-time — 13 december 2026

Licenties, gebruiksvoorwaarden, dataverbruik, privacy, Marketplace en de Home Assistant-richtlijnen.
Gecontroleerd tegen versie 0.1.0. Alle bronnen zijn geraadpleegd op **13-12-2026**. Dit is geen juridisch
advies, maar een controle tegen de primaire bronnen.

Legenda: **OK** = voldoet · **OPEN** = nog niet gedaan · **N.v.t.** = niet van toepassing.

## 0. Samenvatting

| # | Onderwerp | Oordeel |
|---|---|---|
| 1 | Code-licentie (MIT) en afhankelijkheden | OK — geen requirements, geen gekopieerde code |
| 2 | Datalicentie OpenStreetMap (ODbL) en naamsvermelding | OK — attributie op elke sensor, in README en THIRD_PARTY_NOTICES |
| 3 | Gebruiksvoorwaarden openbare Valhalla-servers (FOSSGIS) | OK — geen standaard-URL, README waarschuwt expliciet |
| 4 | Dataverbruik | OK — alleen de eigen server, 1 request per route per interval (min. 5 min) |
| 5 | Privacy | OK — locaties gaan alleen naar de eigen server; diagnostics redigeren URL en locaties; privacy-check in CI |
| 6 | Marketplace | OK voor zover te testen in een privérepo — validatie-action draait pas na openbaar maken |
| 7 | HA-richtlijnen (Integration Quality Scale) | OK — Bronze en Silver volledig; Gold grotendeels (repair-issues open); Platinum: strict-typing open |

## 1. Code-licentie en afhankelijkheden

| Eis | Bron | Status |
|---|---|---|
| OSI-licentie zonder beperking op commercieel gebruik | https://www.hacs.xyz/docs/publish/include/ | OK — `LICENSE` MIT |
| Valhalla-licentie | https://github.com/valhalla/valhalla/blob/master/COPYING ("The MIT License (MIT) … Copyright (c) 2018 Valhalla contributors, Copyright (c) 2015-2017 Mapillary AB, Mapzen") | OK — er wordt geen Valhalla-code meegeleverd; alleen HTTP-aanroepen naar `/status` en `/route`. Vermeld in THIRD_PARTY_NOTICES. |
| Python-afhankelijkheden | `manifest.json` `requirements: []` | OK — alleen aiohttp uit HA core (dependency-transparency) |
| Merkicoon | eigen tekening (`docs/icon.svg`) | OK — geen Valhalla- of OSM-logo gebruikt |
| Testfixtures | eigen Valhalla 3.9.3, route tussen twee openbare punten (Utrecht → Amersfoort), ingekort | OK — afgeleid van OSM, vermeld met ODbL-attributie |

## 2. OpenStreetMap-data (ODbL)

- **Licentie:** Open Database License 1.0 — https://www.openstreetmap.org/copyright. Reistijden en afstanden zijn
  een "Produced Work" van de database; daarvoor vraagt de ODbL een vermelding van de bron.
- **OSMF-richtlijn:** https://osmfoundation.org/wiki/Licence/Attribution_Guidelines — tekst "© OpenStreetMap
  contributors" en een verwijzing naar de licentie/copyrightpagina waar de gebruiker de data ziet.
- **Uitvoering:**
  - elke sensor heeft `attribution: "Route data © OpenStreetMap contributors (ODbL)"` (HA toont dit in het
    meer-info-venster; gecontroleerd in een lege HA 2026.12.2);
  - README-sectie "Data and attribution" met links naar openstreetmap.org/copyright, de ODbL en
    openstreetmap.org/fixthemap;
  - THIRD_PARTY_NOTICES beschrijft de herkomst.
- **Oordeel:** OK. De OSM-data zelf staat op de server van de gebruiker; die is verantwoordelijk voor zijn eigen
  extract (zoals bij elke zelf-gehoste Valhalla).

## 3. Gebruiksvoorwaarden openbare servers

FOSSGIS e.V. Nutzungsbedingungen (https://fossgis.de/arbeitsgruppen/osm-server/nutzungsbedingungen/), geldt voor
`valhalla1.openstreetmap.de` en `routing.openstreetmap.de`:

| Eis (letterlijk) | Status |
|---|---|
| "Maximum one request per second." | N.v.t. voor de integratie (geen standaardserver); README waarschuwt |
| "Explicitly recommended: The URLs of our services should not be hardcoded into the app." | OK — geen URL in code, vertalingen of README; alleen het voorbeeld `http://valhalla.local:8002` |
| "Valid HTTP User-Agent identifying the application. User agents of libraries are not sufficient." | OK — `HomeAssistant-ValhallaTravelTime/0.1.0 (+https://github.com/the-cyberspace/valhalla-travel-time)`, gecontroleerd in het requestlog van de testserver |
| Attributie "Data: © OpenStreetMap contributors (ODbL)" + fixthemap-link | OK — zie §2 |

De README zegt expliciet: zelf hosten; openbare demoservers niet gebruiken. Er is geen code die de FOSSGIS-hosts
kent (`grep -ri openstreetmap.de` → 0 treffers in de code).

## 4. Dataverbruik

- Per config entry één POST `/route` per interval (standaard 10 min, minimum 5 min, afgedwongen in
  `update_interval()` en in de NumberSelector), ~1–2 kB antwoord met `directions_type: none` (geen
  routebeschrijving).
- `/status` alleen tijdens de config flow en de reconfigure-stap.
- Geen retry-storm: bij fouten wacht de DataUpdateCoordinator gewoon het volgende interval af; setup-fouten gaan
  via HA's eigen ConfigEntryNotReady-backoff.
- Geen externe diensten: geen geocoding (Nominatim e.d.), geen telemetrie, geen kaarttegels.

## 5. Privacy

| Punt | Status |
|---|---|
| Locaties van personen/trackers gaan alleen naar de server die de gebruiker zelf invult | OK |
| Geen locaties in state-attributen (recorder) — alleen reistijd en afstand | OK |
| Diagnostics: `url`, `origin_*`, `destination_*` → `**REDACTED**`; alleen het type (entity/coördinaten) en het URL-schema blijven over | OK — getest (pytest + sandbox-download) |
| Geen persoonsgegevens van de maker in repo/historie | OK — `scripts/privacy_check.py` (CI-job "privacy") weigert privé-IP's, `/config`-paden, persoonlijke plaats-/domeinnamen en thuiscoördinaten (alleen als hash opgeslagen); demo's en tests gebruiken Utrecht/Amersfoort |

## 6. Marketplace

| Eis | Bron | Status |
|---|---|---|
| `hacs.json` met `name`, `homeassistant` | https://www.hacs.xyz/docs/publish/start/ | OK — `homeassistant: 2026.12.0`, `zip_release` met `valhalla_travel_time.zip` |
| Eén integratie in `custom_components/<domain>/` | https://www.hacs.xyz/docs/publish/integration/ | OK |
| Merkicoon in de repo | sinds HA 2026.x via `custom_components/<domain>/brand/icon.png` | OK — 256 px + 512 px (`icon@2x.png`); in de sandbox zichtbaar in "Integratie toevoegen" en op de integratiekaart |
| hassfest groen | https://developers.home-assistant.io/blog/2020/04/16/hassfest/ | OK — lokaal (`ghcr.io/home-assistant/hassfest`) en in CI |
| Validatie-action (`hacs/action`, category integration) zonder fouten | https://www.hacs.xyz/docs/publish/action/ | OPEN — de action weigert privérepo's; de job staat klaar met `if: !github.event.repository.private` |
| Echte GitHub-release | idem | OK — v0.1.0 (privé) via release-workflow op tag |
| Openbare repo, beschrijving, topics, issues aan | https://www.hacs.xyz/docs/publish/include/ | OPEN — pas na akkoord van de eigenaar |
| Geen domeinconflict met core | lijst core-componenten (dev) | OK — `valhalla_travel_time` bestaat niet in core |

## 7. Home Assistant Integration Quality Scale

Bron: https://developers.home-assistant.io/docs/core/integration-quality-scale/ en de regellijst in
`script/hassfest/quality_scale.py`. De volledige status per regel staat in
`custom_components/valhalla_travel_time/quality_scale.yaml` (door hassfest gevalideerd).

- **Bronze — alles done:** config flow met UI (`config-flow`), 100 % geteste config flow
  (`config-flow-test-coverage`), `test-before-configure` (`/status` + één testroute), `test-before-setup`
  (eerste refresh → retry), `unique-config-entry` (zelfde server+route wordt afgebroken), `runtime-data`,
  `entity-unique-id`, `has-entity-name`, `action-setup` (actie in `async_setup`), `appropriate-polling`
  (≥ 5 min), `brands`, `common-modules` (`coordinator.py`), `dependency-transparency`, `docs-*` in README.
  `entity-event-setup` exempt (geen event-abonnementen).
- **Silver — alles done:** `action-exceptions` (ServiceValidationError met vertaalsleutels), `config-entry-unloading`,
  `entity-unavailable` + `log-when-unavailable` (coordinator: één ERROR bij uitval, één INFO bij herstel —
  gezien in de sandbox), `parallel-updates` (0), `integration-owner`, `test-coverage` (100 %),
  `docs-configuration-parameters`/`docs-installation-parameters`. `reauthentication-flow` exempt (geen
  authenticatie).
- **Gold — grotendeels:** `devices` (service-device), `diagnostics`, `entity-device-class` (duration/distance),
  `entity-translations`, `exception-translations`, `icon-translations`, `reconfiguration-flow`,
  `docs-data-update`, `docs-examples`, `docs-known-limitations`, `docs-troubleshooting`, `docs-use-cases`,
  `docs-supported-functions`. **Open:** `repair-issues`.
- **Platinum:** `async-dependency` en `inject-websession` done (aiohttp via `async_get_clientsession`);
  **open:** `strict-typing`.

Manifest: `quality_scale: silver`, `integration_type: service`, `iot_class: local_polling`, `config_flow: true`.

## 8. Tests

| Test | Resultaat |
|---|---|
| pytest (pytest-homeassistant-custom-component 0.13.375 = HA 2026.10.4, Python 3.14) | 40 geslaagd, dekking 100 % (config flow, options, reconfigure, coordinator, sensoren, unload, diagnostics, actie, helpers) |
| ruff check + format | schoon |
| hassfest (lokaal, image `ghcr.io/home-assistant/hassfest`) | 0 fouten |
| Lege HA **2026.12.2** in sandbox-LXC 107 (container `valhalla-ha`, eigen poort, geen internet) met een Valhalla-testserver (`valhalla-mock`: `/status` + `/route` in Valhalla-3.9.3-formaat) | Config flow via de echte UI (Playwright) in **en** en **nl**: foutmelding bij onbereikbare server, route met coördinaten (fiets) en met een zone-entiteit (lopen), entry geladen, 2 sensoren per route, service-device, actie `get_travel_times` geeft antwoord, options flow, diagnostics geredigeerd, uitval + herstel. **0 console-fouten** door de integratie (de enige 404's waren `/api/brands` van core-integraties: de sandbox heeft geen internet). |
| Echte Valhalla van de beheerder | vanuit de sandbox niet bereikbaar (sandbox blokkeert LAN; geen firewall aangepast). Het antwoordformaat van de fixtures is wel opgenomen van een echte Valhalla 3.9.3. |

## 9. Open punten vóór openbaar maken

1. Repo openbaar maken (alleen na akkoord), daarna moet de validatie-action (`hacs/action`) groen zijn;
   daarna een nieuwe release (v0.1.1) zodat de laatste release na een groene run komt.
2. Installatie via de echte Marketplace (aangepaste repository) testen; vereist een gekoppeld GitHub-account in HA.
3. Eventueel: `repair-issues` (bijv. melding als de server langdurig onbereikbaar is) en `strict-typing`.
4. Bekende beperking: servers achter authenticatie (API-sleutel-header/basic auth) worden niet ondersteund.

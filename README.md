# Valhalla Travel Time

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/valhalla_travel_time/brand/dark_icon.png">
  <img src="custom_components/valhalla_travel_time/brand/icon.png" alt="Valhalla Travel Time icon: a clock and a route from a start point to a destination" width="96">
</picture>

Travel time and distance sensors for Home Assistant, calculated by **your own
[Valhalla](https://github.com/valhalla/valhalla) routing server**. Car, bicycle
and walking routes between zones, people, device trackers or fixed coordinates,
without a cloud service and without an API key.

> **Self-host Valhalla.** This integration has no default server. You enter the
> address of a Valhalla server that you run yourself (for example with the
> official Docker image). Public demo servers, such as the one run by FOSSGIS
> e.V. for the OpenStreetMap community, are run by volunteers, allow at most
> one request per second and ask that their address is **not hardcoded** into
> apps. Do not point this integration at them.

## What you can do with it

- Get a phone notification when the drive to work takes longer than usual, so you leave on time.
- Compare bike and car time for the same trip on your dashboard and pick the faster one.
- Show how long the walk to the bus stop or station takes from wherever you are right now.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/travel-time-cards-dark.png">
  <img alt="Tile cards with the travel time and distance by bike and by car from Utrecht Centraal to Amersfoort Centraal" src="docs/images/travel-time-cards-light.png">
</picture>

Each route is one entry: a name, the origin and destination (an entity or coordinates) and the travel mode.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/setup-route-dark.png">
  <img alt="Setup dialog for a route: name, origin and destination as an entity or as coordinates, and the travel mode" src="docs/images/setup-route-light.png" width="480">
</picture>

*Example dashboard: two routes between Utrecht Centraal and Amersfoort station (bicycle and car), shown with
standard tile and entities cards. The numbers come from a test server.*

Minimal example: a template sensor that tells you which mode is faster.

```yaml
template:
  - sensor:
      - name: "Fastest to Amersfoort"
        state: >
          {% set bike = states('sensor.utrecht_centraal_to_amersfoort_travel_time') | float(0) %}
          {% set car = states('sensor.utrecht_centraal_to_amersfoort_by_car_travel_time') | float(0) %}
          {{ 'bike' if bike <= car else 'car' }}
```

## What you get

Each configured route becomes one service device with two sensors:

| Entity | Unit | Description |
| --- | --- | --- |
| Travel time | min (device class `duration`) | Travel time from Valhalla for the chosen travel mode |
| Distance | km (device class `distance`) | Length of the route |

And one action, `valhalla_travel_time.get_travel_times`, that calculates a
route on demand and returns the result (see [Actions](#actions)).

Use cases: "time to leave" notifications, comparing bike and car time for a
trip, showing the walking time to the station on a dashboard, or automations
that wait until somebody is within ten minutes of home.

## Requirements

- Home Assistant 2026.12 or newer.
- A running Valhalla server reachable from Home Assistant, with map data that
  covers your routes. The Valhalla project documents how to run it with Docker,
  for example the `ghcr.io/valhalla/valhalla-scripted` image with an
  OpenStreetMap extract of your country. Expect a few GB of disk space and
  some time to build the routing tiles.

## How it looks in Home Assistant

Screenshots from a clean Home Assistant 2026.12 test instance, with public demo locations only.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/integration-page-dark.png">
  <img alt="The Valhalla Travel Time integration page in Home Assistant with its icon and two demo routes (Utrecht Centraal to Amersfoort by bike and by car)" src="docs/images/integration-page-light.png" width="720">
</picture>

*The integration page, with the integration's own icon.*

## Installation

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=the-cyberspace&repository=valhalla-travel-time&category=integration)
[![Open your Home Assistant instance and start setting up this integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=valhalla_travel_time)

### Marketplace (custom repository)

1. Open **Settings → Marketplace**, open the menu and choose **Custom
   repositories**.
2. Add `https://github.com/the-cyberspace/valhalla-travel-time` with type
   **Integration**.
3. Install **Valhalla Travel Time** and restart Home Assistant.

### Manual

Copy `custom_components/valhalla_travel_time` into the
`custom_components` folder of your Home Assistant configuration and restart.

## Configuration

**Settings → Devices & services → Add integration → Valhalla Travel Time.**

1. **Server URL** (required): the base URL of your Valhalla server, for example
   `http://valhalla.local:8002`. The integration checks `/status` before it
   continues.
2. **Route**:
   - **Name**: name of the device; the sensors are called "<name> Travel time"
     and "<name> Distance".
   - **Origin** and **Destination**: for each, either pick an entity (zone,
     person, device tracker, or a sensor with `latitude`/`longitude`
     attributes or a `lat,lon` state) **or** type coordinates as
     `latitude,longitude`. A person or tracker inside a zone without GPS
     coordinates uses the location of that zone.
   - **Travel mode**: car (`auto`), bicycle (`bicycle`) or walking
     (`pedestrian`).

   One test route is calculated before the entry is created.

Add the integration again for every extra route. The same route on the same
server can be added once.

### Options

**Configure** on the entry:

| Option | Default | Description |
| --- | --- | --- |
| Travel mode | as chosen during setup | `auto`, `bicycle` or `pedestrian` |
| Update interval | 10 min | Minutes between two calculations, at least 5 |

**Reconfigure** changes the server URL, for example after moving the server.

## Actions

`valhalla_travel_time.get_travel_times` (returns a response, no side effects):

| Field | Required | Description |
| --- | --- | --- |
| `config_entry_id` | yes | Entry whose server is used |
| `origin` | yes | Entity ID or `latitude,longitude` |
| `destination` | yes | Entity ID or `latitude,longitude` |
| `costing` | no | `auto`, `bicycle` or `pedestrian`; default is the mode of the entry |

Example:

```yaml
action: valhalla_travel_time.get_travel_times
data:
  config_entry_id: 01JEXAMPLEENTRYID
  origin: person.alex
  destination: "52.0907,5.1214"
  costing: bicycle
response_variable: trip
```

Response: `{"costing": "bicycle", "duration": 18.4, "distance": 5.12}`
(minutes and kilometres).

### Automation example: leave on time

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.work_travel_time
    above: 35
conditions:
  - condition: time
    after: "07:00:00"
    before: "09:00:00"
actions:
  - action: notify.notify
    data:
      message: "Travel time to work is now {{ states('sensor.work_travel_time') }} min."
```

## How data is updated

A coordinator asks your Valhalla server for one route per entry every update
interval (default 10 minutes, minimum 5). Each request is about 1–2 kB. The
origin and destination are read from Home Assistant at that moment, so a
moving person or tracker is followed. Requests carry the User-Agent
`HomeAssistant-ValhallaTravelTime/<version>`. Nothing is sent anywhere else:
no geocoding service, no telemetry.

## Known limitations

- Valhalla's car times do not include live traffic. They are based on road
  types and speed limits from OpenStreetMap.
- Addresses are not geocoded; use zones, entities or coordinates.
- A route outside the map data of your server, or not reachable with the
  chosen mode, makes the sensors unavailable (`No path could be found`).
- Servers behind authentication (API key header or basic auth) are not
  supported yet.

## Troubleshooting

- **"Could not reach a Valhalla server"**: open `<url>/status` in a browser
  from the Home Assistant host; it must return JSON with a `version`.
- **"No route"**: check that both points lie inside the area of your OSM
  extract and that the travel mode can reach them (for example no walking on
  motorways).
- **Sensors unavailable**: the log shows the reason once and again when the
  server is back. Download the diagnostics of the entry; the server address
  and all locations are redacted.

## Removal

1. **Settings → Devices & services → Valhalla Travel Time**, open the menu of
   each entry and choose **Delete**.
2. Uninstall the integration in the Marketplace (or delete
   `custom_components/valhalla_travel_time`) and restart Home Assistant.

## Languages

The configuration dialogs, entity names, options, action and error messages
are available in **English**, **Dutch (Nederlands)**, **German (Deutsch)** and
**French (Français)**. Home Assistant picks the language of your user profile;
other languages fall back to English.

### Contributing a translation

Translations live in
[`custom_components/valhalla_travel_time/translations/`](custom_components/valhalla_travel_time/translations/).
To add or improve a language:

1. Copy `en.json` to `<language code>.json` (for example `es.json`), or edit
   the existing file.
2. Translate the values only. Keep every key and every placeholder such as
   `{name}` or `{example_url}` exactly as in English.
3. Follow the wording of Home Assistant itself in that language (for German
   the informal "du", for French "vous").
4. Run `pytest tests/test_translations.py`: it fails on missing or extra keys
   and on changed placeholders. Add the new code to `LANGUAGES` in that test.
5. Open a pull request.

## Nederlands

Valhalla Travel Time maakt sensoren voor reistijd en afstand die je **eigen
Valhalla-routeserver** berekent: met de auto, de fiets of te voet, tussen zones,
personen, apparaattrackers of vaste coördinaten. Er is geen clouddienst en geen
API-sleutel nodig, en er is bewust geen standaardserver ingesteld: draai
Valhalla zelf. Installeren gaat via **Instellingen → Marketplace → Aangepaste
repositories** of door de map `custom_components/valhalla_travel_time` handmatig
te kopiëren. Alle schermen en meldingen zijn in het Nederlands vertaald. Vragen
of fouten kun je melden via de
[issues](https://github.com/the-cyberspace/valhalla-travel-time/issues).

## Data and attribution

Routes are calculated from OpenStreetMap data:
**© OpenStreetMap contributors**, available under the
[Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/)
— see [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright).
Errors in the map can be reported and fixed at
[openstreetmap.org/fixthemap](https://www.openstreetmap.org/fixthemap).
The sensors carry this attribution in their `attribution` attribute.

Valhalla is MIT licensed. This integration does not include Valhalla code or
OSM data; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

MIT, see [LICENSE](LICENSE).

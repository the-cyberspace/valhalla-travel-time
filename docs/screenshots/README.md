# README images

The images in `docs/images/` are made with `scripts/screenshots.py` (page helpers in `scripts/screenshots_page.js`) from the description in `docs/screenshots/shots.json`. Every
image exists twice, `<name>-light.png` and `<name>-dark.png`, rendered with the default Home Assistant theme in light
and dark mode. The README shows the right one with `<picture>` and `prefers-color-scheme`.

Style, the same in all repositories of the-cyberspace:

- 1200 CSS pixels wide including a 32 px margin in the page colour, device scale factor 2 (2400 px PNG files);
- cards in a grid with a 16 px gap and equal heights per row; nothing cut off, no browser chrome, no scroll bars;
- only public demo locations or generated demo data, never personal data;
- metadata stripped and the files optimised (lossless first, a 256-colour palette only above 250 KB).

## How to make them again

1. Start a **throwaway** Home Assistant test instance (for example the `ghcr.io/home-assistant/home-assistant`
   container with an empty configuration) and finish onboarding with language English. Never use your own Home
   Assistant: the script overwrites the dashboard `readme-shots` and may post demo states.
2. Set it up as described under "Test instance" below, and create a long-lived access token (profile → Security).
3. Run, with Playwright (Chromium) and Pillow installed (imagequant and pyoxipng are optional):

   ```bash
   HA_URL=http://test-ha:8123 HA_TOKEN=<token of the test instance> python3 scripts/screenshots.py
   ```

   `--only <name>` renders one image, `--optimize` only re-optimises the PNG files.
4. Look at every image in light and dark before you commit.

## Test instance

- Copy `custom_components/valhalla_travel_time` to `<config>/custom_components/` and restart.
- Start the stand-in Valhalla server inside the test instance: `python3 docs/screenshots/mock_valhalla.py`
  (listens on localhost:8132; it returns route values that were computed with a real Valhalla server and
  OpenStreetMap data for this route).
- Add two entries with server URL `http://localhost:8132`, origin `52.0894,5.1100` (Utrecht Centraal) and
  destination `52.1532,5.3736` (Amersfoort Centraal): "Utrecht Centraal → Amersfoort by bike" (bicycle) and
  "Utrecht Centraal → Amersfoort by car" (car).

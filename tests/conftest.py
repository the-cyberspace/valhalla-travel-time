"""Fixtures for Valhalla travel time tests.

The JSON fixtures were recorded from a self-hosted Valhalla 3.9.3 server
(route between two public points in Utrecht and Amersfoort) and shortened.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.valhalla_travel_time.const import (
    CONF_COSTING,
    CONF_DESTINATION_COORDINATES,
    CONF_ORIGIN_ENTITY,
    DOMAIN,
)
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant

FIXTURES = Path(__file__).parent / "fixtures"
URL = "http://valhalla.test:8002"


def load(name: str) -> dict:
    """Load a JSON fixture."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in every test."""
    return


@pytest.fixture
def zone_work(hass: HomeAssistant) -> None:
    """A zone with a public location."""
    hass.states.async_set(
        "zone.work",
        "0",
        {
            "latitude": 52.0907,
            "longitude": 5.1214,
            "radius": 100,
            "friendly_name": "Work",
        },
    )


@pytest.fixture
def entry_data() -> dict:
    """Config entry data with one entity and one coordinate end."""
    return {
        CONF_URL: URL,
        CONF_ORIGIN_ENTITY: "zone.work",
        CONF_DESTINATION_COORDINATES: "52.1561,5.3878",
        CONF_COSTING: "bicycle",
    }


@pytest.fixture
def mock_entry(hass: HomeAssistant, entry_data: dict) -> MockConfigEntry:
    """Add a config entry to hass."""
    entry = MockConfigEntry(domain=DOMAIN, title="To the station", data=entry_data)
    entry.add_to_hass(hass)
    return entry


@pytest.fixture
def mock_server(aioclient_mock):
    """A Valhalla server that answers /status and /route."""
    aioclient_mock.get(f"{URL}/status", json=load("status.json"))
    aioclient_mock.post(f"{URL}/route", json=load("route.json"))
    return aioclient_mock

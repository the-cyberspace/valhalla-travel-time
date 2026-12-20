"""Tests for setup, sensors, unload and diagnostics."""

from __future__ import annotations

from datetime import timedelta
import json
from pathlib import Path

import aiohttp
from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed
from pytest_homeassistant_custom_component.components.diagnostics import (
    get_diagnostics_for_config_entry,
)

from custom_components.valhalla_travel_time.const import ATTRIBUTION
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import URL, load


@pytest.mark.usefixtures("zone_work")
async def test_setup_sensors_and_unload(
    hass: HomeAssistant, mock_server, mock_entry
) -> None:
    """Setting up creates two sensors on one service device; unload works."""
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_entry.state is ConfigEntryState.LOADED

    duration = hass.states.get("sensor.to_the_station_travel_time")
    distance = hass.states.get("sensor.to_the_station_distance")
    assert float(duration.state) == 74.9
    assert duration.attributes["unit_of_measurement"] == "min"
    assert duration.attributes["device_class"] == "duration"
    assert duration.attributes["attribution"] == ATTRIBUTION
    assert float(distance.state) == 21.21
    assert distance.attributes["unit_of_measurement"] == "km"

    ent_reg = er.async_get(hass)
    entity = ent_reg.async_get("sensor.to_the_station_travel_time")
    assert entity.unique_id == f"{mock_entry.entry_id}_duration"
    device = dr.async_get(hass).async_get(entity.device_id)
    assert device.entry_type is dr.DeviceEntryType.SERVICE
    assert device.name == "To the station"

    assert await hass.config_entries.async_unload(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.usefixtures("zone_work")
async def test_setup_retry_when_server_down(
    hass: HomeAssistant, aioclient_mock, mock_entry
) -> None:
    """A server that is down at startup makes the entry retry."""
    aioclient_mock.post(f"{URL}/route", exc=aiohttp.ClientError())
    await hass.config_entries.async_setup(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


async def test_setup_retry_without_location(
    hass: HomeAssistant, mock_server, mock_entry
) -> None:
    """A missing origin entity makes the entry retry instead of failing."""
    await hass.config_entries.async_setup(mock_entry.entry_id)
    assert mock_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("zone_work")
async def test_unavailable_and_recovery(
    hass: HomeAssistant, aioclient_mock, mock_entry, freezer: FrozenDateTimeFactory
) -> None:
    """Sensors go unavailable on errors and come back afterwards."""
    aioclient_mock.post(f"{URL}/route", json=load("route.json"))
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{URL}/route", status=400, json=load("no_route.json"))
    freezer.tick(timedelta(minutes=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert (
        hass.states.get("sensor.to_the_station_travel_time").state == STATE_UNAVAILABLE
    )

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{URL}/route", json=load("route.json"))
    freezer.tick(timedelta(minutes=11))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert float(hass.states.get("sensor.to_the_station_travel_time").state) == 74.9


@pytest.mark.usefixtures("zone_work")
async def test_diagnostics_redacts_locations(
    hass: HomeAssistant, hass_client, mock_server, mock_entry
) -> None:
    """Diagnostics do not contain the server address or any location."""
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    diag = await get_diagnostics_for_config_entry(hass, hass_client, mock_entry)
    text = str(diag)
    assert "valhalla.test" not in text
    assert "52.1561" not in text and "zone.work" not in text
    assert diag["entry"]["origin_type"] == "entity"
    assert diag["entry"]["destination_type"] == "coordinates"
    assert diag["entry"]["url_scheme"] == "http"
    assert diag["route"] == {
        "duration_minutes": pytest.approx(74.874, abs=0.01),
        "distance_km": 21.214,
    }
    assert diag["update_interval_s"] == 600


@pytest.mark.usefixtures("zone_work")
async def test_user_agent_uses_manifest_version(
    hass: HomeAssistant, mock_server, mock_entry
) -> None:
    """The User-Agent carries the version from manifest.json, not a copy in code."""
    manifest = json.loads(
        (
            Path(__file__).parents[1]
            / "custom_components"
            / "valhalla_travel_time"
            / "manifest.json"
        ).read_text()
    )
    assert await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    agents = {call[3]["User-Agent"] for call in mock_server.mock_calls}
    assert agents == {
        f"HomeAssistant-ValhallaTravelTime/{manifest['version']} "
        "(+https://github.com/the-cyberspace/valhalla-travel-time)"
    }

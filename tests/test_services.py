"""Tests for the get_travel_times action."""

from __future__ import annotations

import aiohttp
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.valhalla_travel_time.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from .conftest import URL, load


async def _call(hass: HomeAssistant, **data):
    return await hass.services.async_call(
        DOMAIN, "get_travel_times", data, blocking=True, return_response=True
    )


@pytest.mark.usefixtures("zone_work")
async def test_get_travel_times(hass: HomeAssistant, mock_server, mock_entry) -> None:
    """The action returns duration and distance."""
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await _call(
        hass,
        config_entry_id=mock_entry.entry_id,
        origin="zone.work",
        destination="52.1561,5.3878",
        costing="auto",
    )
    assert result == {"costing": "auto", "duration": 74.9, "distance": 21.21}
    assert mock_server.mock_calls[-1][2]["costing"] == "auto"
    # default costing is the one of the entry
    result = await _call(
        hass,
        config_entry_id=mock_entry.entry_id,
        origin="52.09 5.12",
        destination="zone.work",
    )
    assert result["costing"] == "bicycle"


@pytest.mark.usefixtures("zone_work")
async def test_get_travel_times_errors(
    hass: HomeAssistant, aioclient_mock, mock_entry
) -> None:
    """Bad input and server errors raise validation errors."""
    aioclient_mock.post(f"{URL}/route", json=load("route.json"))
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass, config_entry_id="missing", origin="zone.work", destination="zone.work"
        )
    assert err.value.translation_key == "entry_not_found"

    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            config_entry_id=mock_entry.entry_id,
            origin="zone.nowhere",
            destination="zone.work",
        )
    assert err.value.translation_key == "entity_not_found"

    hass.states.async_set("device_tracker.phone", "not_home", {})
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            config_entry_id=mock_entry.entry_id,
            origin="device_tracker.phone",
            destination="zone.work",
        )
    assert err.value.translation_key == "no_location"

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{URL}/route", status=400, json=load("no_route.json"))
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            config_entry_id=mock_entry.entry_id,
            origin="zone.work",
            destination="52,5",
        )
    assert err.value.translation_key == "no_route"

    aioclient_mock.clear_requests()
    aioclient_mock.post(f"{URL}/route", exc=aiohttp.ClientError())
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass,
            config_entry_id=mock_entry.entry_id,
            origin="zone.work",
            destination="52,5",
        )
    assert err.value.translation_key == "cannot_connect"


async def test_get_travel_times_not_loaded(hass: HomeAssistant) -> None:
    """An entry that is not loaded raises a validation error."""
    entry = MockConfigEntry(domain=DOMAIN, data={"url": URL})
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, DOMAIN, {})
    with pytest.raises(ServiceValidationError) as err:
        await _call(
            hass, config_entry_id=entry.entry_id, origin="52,5", destination="52,5"
        )
    assert err.value.translation_key == "entry_not_loaded"


async def test_invalid_entry_coordinates(hass: HomeAssistant, mock_server) -> None:
    """Broken stored coordinates make the entry retry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="x",
        data={
            "url": URL,
            "origin_coordinates": "bad",
            "destination_coordinates": "52,5",
            "costing": "auto",
        },
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state.name == "SETUP_RETRY"

"""Tests for the config, reconfigure and options flows."""

from __future__ import annotations

import aiohttp
import pytest

from custom_components.valhalla_travel_time.const import (
    CONF_COSTING,
    CONF_DESTINATION_COORDINATES,
    CONF_DESTINATION_ENTITY,
    CONF_ORIGIN_COORDINATES,
    CONF_ORIGIN_ENTITY,
    CONF_UPDATE_MINUTES,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import URL, load

ROUTE = {
    CONF_NAME: "To the station",
    CONF_ORIGIN_ENTITY: "zone.work",
    CONF_DESTINATION_COORDINATES: " 52.1561, 5.3878 ",
    CONF_COSTING: "bicycle",
}


async def _to_route_step(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL + "/"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "route"
    return result["flow_id"]


@pytest.mark.usefixtures("zone_work")
async def test_full_flow(hass: HomeAssistant, mock_server) -> None:
    """A working server and route create an entry."""
    flow_id = await _to_route_step(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, ROUTE)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "To the station"
    assert result["data"] == {
        CONF_URL: URL,
        CONF_ORIGIN_ENTITY: "zone.work",
        CONF_DESTINATION_COORDINATES: "52.1561, 5.3878",
        CONF_COSTING: "bicycle",
    }
    # the route request carried our own user agent
    _method, _url, payload, headers = mock_server.mock_calls[-1]
    assert payload["costing"] == "bicycle"
    assert headers["User-Agent"].startswith("HomeAssistant-ValhallaTravelTime/")


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"exc": aiohttp.ClientError()}, "cannot_connect"),
        ({"exc": TimeoutError()}, "cannot_connect"),
        ({"json": {"no": "version"}}, "cannot_connect"),
        ({"text": "<html>not json</html>"}, "cannot_connect"),
        ({"json": ["list"]}, "cannot_connect"),
        ({"status": 500, "json": {"error": "boom"}}, "cannot_connect"),
        ({"exc": RuntimeError()}, "unknown"),
    ],
)
async def test_user_step_errors(
    hass: HomeAssistant, aioclient_mock, kwargs, error
) -> None:
    """Server problems show an error and the flow can recover."""
    aioclient_mock.get(f"{URL}/status", **kwargs)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/status", json=load("status.json"))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL}
    )
    assert result["step_id"] == "route"


@pytest.mark.usefixtures("zone_work")
@pytest.mark.parametrize(
    ("route", "errors"),
    [
        (
            {
                CONF_NAME: "x",
                CONF_COSTING: "auto",
                CONF_DESTINATION_COORDINATES: "52,5",
            },
            {CONF_ORIGIN_COORDINATES: "location_missing"},
        ),
        (
            {
                CONF_NAME: "x",
                CONF_COSTING: "auto",
                CONF_ORIGIN_ENTITY: "zone.work",
                CONF_ORIGIN_COORDINATES: "52,5",
                CONF_DESTINATION_COORDINATES: "52,5",
            },
            {CONF_ORIGIN_COORDINATES: "entity_and_coordinates"},
        ),
        (
            {
                CONF_NAME: "x",
                CONF_COSTING: "auto",
                CONF_ORIGIN_ENTITY: "zone.work",
                CONF_DESTINATION_COORDINATES: "north",
            },
            {CONF_DESTINATION_COORDINATES: "invalid_coordinates"},
        ),
        (
            {
                CONF_NAME: "x",
                CONF_COSTING: "auto",
                CONF_ORIGIN_ENTITY: "zone.work",
                CONF_DESTINATION_COORDINATES: "95,5",
            },
            {CONF_DESTINATION_COORDINATES: "invalid_coordinates"},
        ),
        (
            {
                CONF_NAME: "x",
                CONF_COSTING: "auto",
                CONF_ORIGIN_ENTITY: "person.nobody",
                CONF_DESTINATION_COORDINATES: "52,5",
            },
            {"base": "no_location"},
        ),
    ],
)
async def test_route_step_validation(
    hass: HomeAssistant, mock_server, route, errors
) -> None:
    """Invalid origin/destination input shows field errors and keeps the input."""
    flow_id = await _to_route_step(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, route)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors
    # recover
    result = await hass.config_entries.flow.async_configure(flow_id, ROUTE)
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.usefixtures("zone_work")
@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"status": 400, "json": load("no_route.json")}, "no_route"),
        ({"exc": aiohttp.ClientError()}, "cannot_connect"),
        ({"json": {"trip": {}}}, "cannot_connect"),
        ({"exc": RuntimeError()}, "unknown"),
    ],
)
async def test_route_step_route_errors(
    hass: HomeAssistant, aioclient_mock, kwargs, error
) -> None:
    """Route errors from the server show an error."""
    aioclient_mock.get(f"{URL}/status", json=load("status.json"))
    aioclient_mock.post(f"{URL}/route", **kwargs)
    flow_id = await _to_route_step(hass)
    result = await hass.config_entries.flow.async_configure(flow_id, ROUTE)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": error}


@pytest.mark.usefixtures("zone_work")
async def test_duplicate_route_aborts(
    hass: HomeAssistant, mock_server, mock_entry
) -> None:
    """The same route on the same server can be set up once."""
    flow_id = await _to_route_step(hass)
    route = dict(ROUTE, **{CONF_DESTINATION_COORDINATES: "52.1561,5.3878"})
    result = await hass.config_entries.flow.async_configure(flow_id, route)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.usefixtures("zone_work")
async def test_reconfigure(hass: HomeAssistant, aioclient_mock, mock_entry) -> None:
    """The server URL can be changed; a bad URL shows an error first."""
    new = "http://router.test:8002"
    aioclient_mock.get(f"{new}/status", exc=aiohttp.ClientError())
    result = await mock_entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: new}
    )
    assert result["errors"] == {"base": "cannot_connect"}

    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{new}/status", json=load("status.json"))
    aioclient_mock.post(f"{new}/route", json=load("route.json"))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: new + "/"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_entry.data[CONF_URL] == new


@pytest.mark.usefixtures("zone_work")
async def test_options(hass: HomeAssistant, mock_server, mock_entry) -> None:
    """Options change the travel mode and interval and reload the entry."""
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_COSTING: "pedestrian", CONF_UPDATE_MINUTES: 15.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert mock_entry.options == {CONF_COSTING: "pedestrian", CONF_UPDATE_MINUTES: 15}
    coordinator = mock_entry.runtime_data
    assert coordinator.costing == "pedestrian"
    assert coordinator.update_interval.total_seconds() == 900


async def test_destination_entity_is_supported(
    hass: HomeAssistant, mock_server
) -> None:
    """A person in a named zone without GPS uses the zone location."""
    hass.states.async_set(
        "zone.office",
        "0",
        {"latitude": 52.1, "longitude": 5.2, "friendly_name": "Office"},
    )
    hass.states.async_set("person.someone", "Office", {})
    hass.states.async_set("sensor.spot", "52.1561,5.3878", {})
    flow_id = await _to_route_step(hass)
    result = await hass.config_entries.flow.async_configure(
        flow_id,
        {
            CONF_NAME: "Someone",
            CONF_COSTING: "auto",
            CONF_ORIGIN_ENTITY: "person.someone",
            CONF_DESTINATION_ENTITY: "sensor.spot",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    payload = mock_server.mock_calls[-1][2]
    assert payload["locations"] == [
        {"lat": 52.1, "lon": 5.2},
        {"lat": 52.1561, "lon": 5.3878},
    ]


@pytest.mark.parametrize(
    "bad_url",
    [
        "not a url",
        "valhalla.local:8002",
        "ftp://valhalla.local",
        "http://",
        "http://valhalla.local:99999",
        "http://valhalla.local:port",
        "http://valhalla local:8002",
        "   ",
    ],
)
async def test_user_step_invalid_url(
    hass: HomeAssistant, aioclient_mock, bad_url: str
) -> None:
    """A text that is not an http(s) URL gives invalid_url, without a request."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: bad_url}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {CONF_URL: "invalid_url"}
    assert aioclient_mock.call_count == 0

    aioclient_mock.get(f"{URL}/status", json=load("status.json"))
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL}
    )
    assert result["step_id"] == "route"


async def test_reconfigure_invalid_url(
    hass: HomeAssistant, aioclient_mock, mock_entry
) -> None:
    """Reconfigure checks the URL too and keeps the old one on an error."""
    old = mock_entry.data[CONF_URL]
    result = await mock_entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "not a url"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_URL: "invalid_url"}
    assert aioclient_mock.call_count == 0
    assert mock_entry.data[CONF_URL] == old

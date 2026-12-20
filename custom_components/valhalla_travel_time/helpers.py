"""Resolve origins and destinations to coordinates."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import location as location_helper
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_integration

from .api import ValhallaClient
from .const import (
    CONF_DESTINATION_COORDINATES,
    CONF_DESTINATION_ENTITY,
    CONF_ORIGIN_COORDINATES,
    CONF_ORIGIN_ENTITY,
    DOMAIN,
    USER_AGENT,
)


async def async_create_client(hass: HomeAssistant, url: str) -> ValhallaClient:
    """Return a client whose User-Agent carries the version from manifest.json."""
    integration = await async_get_integration(hass, DOMAIN)
    return ValhallaClient(
        async_get_clientsession(hass),
        url,
        USER_AGENT.format(version=integration.version),
    )


class LocationError(Exception):
    """A location could not be resolved."""

    def __init__(self, translation_key: str, name: str) -> None:
        """Store the reason and the entity or text that failed."""
        super().__init__(f"{translation_key}: {name}")
        self.translation_key = translation_key
        self.name = name


def parse_coordinates(text: str) -> tuple[float, float] | None:
    """Parse "lat,lon" (also "lat, lon" or "lat lon"); None when invalid."""
    parts = text.replace(";", ",").replace(",", " ").split()
    if len(parts) != 2:
        return None
    try:
        lat, lon = float(parts[0]), float(parts[1])
    except ValueError:
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    return lat, lon


def resolve_entity(hass: HomeAssistant, entity_id: str) -> tuple[float, float]:
    """Return the location of an entity (zone, person, tracker or sensor)."""
    state = hass.states.get(entity_id)
    if state is None:
        raise LocationError("entity_not_found", entity_id)
    if location_helper.has_location(state):
        return float(state.attributes[ATTR_LATITUDE]), float(
            state.attributes[ATTR_LONGITUDE]
        )
    # A person or tracker that is in a zone without GPS: use the zone.
    zone = hass.states.get(f"zone.{state.state}")
    if zone is None:
        zone = next(
            (z for z in hass.states.async_all("zone") if z.name == state.state),
            None,
        )
    if zone is not None and location_helper.has_location(zone):
        return float(zone.attributes[ATTR_LATITUDE]), float(
            zone.attributes[ATTR_LONGITUDE]
        )
    # A sensor whose state is "lat,lon".
    if (coords := parse_coordinates(state.state)) is not None:
        return coords
    raise LocationError("no_location", entity_id)


def resolve_text(hass: HomeAssistant, text: str) -> tuple[float, float]:
    """Resolve free text: coordinates or an entity ID."""
    if (coords := parse_coordinates(text)) is not None:
        return coords
    return resolve_entity(hass, text.strip())


def resolve_end(
    hass: HomeAssistant, data: Mapping[str, Any], which: str
) -> tuple[float, float]:
    """Resolve the origin or destination of a config entry."""
    if which == "origin":
        entity, coords = CONF_ORIGIN_ENTITY, CONF_ORIGIN_COORDINATES
    else:
        entity, coords = CONF_DESTINATION_ENTITY, CONF_DESTINATION_COORDINATES
    if data.get(entity):
        return resolve_entity(hass, data[entity])
    parsed = parse_coordinates(data.get(coords) or "")
    if parsed is None:
        raise LocationError(f"invalid_{which}_coordinates", which)
    return parsed

"""Actions for Valhalla travel time."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
import homeassistant.helpers.config_validation as cv

from .api import ValhallaConnectionError, ValhallaNoRouteError
from .const import COSTINGS, DOMAIN
from .coordinator import ValhallaConfigEntry
from .helpers import LocationError, resolve_text

SERVICE_GET_TRAVEL_TIMES = "get_travel_times"
ATTR_ORIGIN = "origin"
ATTR_DESTINATION = "destination"
ATTR_COSTING = "costing"

SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_CONFIG_ENTRY_ID): cv.string,
        vol.Required(ATTR_ORIGIN): cv.string,
        vol.Required(ATTR_DESTINATION): cv.string,
        vol.Optional(ATTR_COSTING): vol.In(COSTINGS),
    }
)


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the get_travel_times action."""

    async def get_travel_times(call: ServiceCall) -> ServiceResponse:
        entry: ValhallaConfigEntry | None = hass.config_entries.async_get_entry(
            call.data[ATTR_CONFIG_ENTRY_ID]
        )
        if entry is None or entry.domain != DOMAIN:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_found"
            )
        if entry.state is not ConfigEntryState.LOADED:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="entry_not_loaded"
            )
        coordinator = entry.runtime_data
        try:
            origin = resolve_text(hass, call.data[ATTR_ORIGIN])
            destination = resolve_text(hass, call.data[ATTR_DESTINATION])
        except LocationError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=err.translation_key,
                translation_placeholders={"name": err.name},
            ) from err
        costing = call.data.get(ATTR_COSTING, coordinator.costing)
        try:
            route = await coordinator.client.route(origin, destination, costing)
        except ValhallaNoRouteError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="no_route"
            ) from err
        except ValhallaConnectionError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err
        return {
            "costing": costing,
            "duration": round(route.duration_minutes, 1),
            "distance": round(route.distance_km, 2),
        }

    hass.services.async_register(
        DOMAIN,
        SERVICE_GET_TRAVEL_TIMES,
        get_travel_times,
        schema=SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )

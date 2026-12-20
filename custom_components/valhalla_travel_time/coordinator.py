"""Data update coordinator for Valhalla travel time."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import Route, ValhallaClient, ValhallaConnectionError, ValhallaNoRouteError
from .const import (
    CONF_COSTING,
    CONF_UPDATE_MINUTES,
    DEFAULT_COSTING,
    DEFAULT_UPDATE_MINUTES,
    DOMAIN,
    update_interval,
)
from .helpers import LocationError, async_create_client, resolve_end

_LOGGER = logging.getLogger(__name__)

type ValhallaConfigEntry = ConfigEntry[ValhallaCoordinator]


class ValhallaCoordinator(DataUpdateCoordinator[Route]):
    """Calculate one route on a schedule."""

    config_entry: ValhallaConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ValhallaConfigEntry) -> None:
        """Set up the coordinator for one config entry."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=update_interval(
                entry.options.get(CONF_UPDATE_MINUTES, DEFAULT_UPDATE_MINUTES)
            ),
        )
        self.client: ValhallaClient

    async def _async_setup(self) -> None:
        """Create the client once, before the first refresh."""
        self.client = await async_create_client(
            self.hass, self.config_entry.data[CONF_URL]
        )

    @property
    def costing(self) -> str:
        """Return the costing model (auto, bicycle or pedestrian)."""
        return self.config_entry.options.get(
            CONF_COSTING, self.config_entry.data.get(CONF_COSTING, DEFAULT_COSTING)
        )

    async def _async_update_data(self) -> Route:
        data = self.config_entry.data
        try:
            origin = resolve_end(self.hass, data, "origin")
            destination = resolve_end(self.hass, data, "destination")
        except LocationError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key=err.translation_key,
                translation_placeholders={"name": err.name},
            ) from err
        try:
            return await self.client.route(origin, destination, self.costing)
        except ValhallaNoRouteError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="no_route"
            ) from err
        except ValhallaConnectionError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="cannot_connect",
                translation_placeholders={"error": str(err)},
            ) from err

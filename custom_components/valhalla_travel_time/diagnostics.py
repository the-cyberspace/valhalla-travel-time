"""Diagnostics for Valhalla travel time (locations and server address are redacted)."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant

from .const import (
    CONF_DESTINATION_COORDINATES,
    CONF_DESTINATION_ENTITY,
    CONF_ORIGIN_COORDINATES,
    CONF_ORIGIN_ENTITY,
)
from .coordinator import ValhallaConfigEntry

TO_REDACT = {
    CONF_URL,
    CONF_ORIGIN_ENTITY,
    CONF_ORIGIN_COORDINATES,
    CONF_DESTINATION_ENTITY,
    CONF_DESTINATION_COORDINATES,
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ValhallaConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = dict(entry.data)
    return {
        "entry": {
            "data": async_redact_data(data, TO_REDACT),
            "options": dict(entry.options),
            "origin_type": "entity" if data.get(CONF_ORIGIN_ENTITY) else "coordinates",
            "destination_type": "entity"
            if data.get(CONF_DESTINATION_ENTITY)
            else "coordinates",
            "url_scheme": str(data.get(CONF_URL, "")).split(":", 1)[0],
        },
        "costing": coordinator.costing,
        "last_update_success": coordinator.last_update_success,
        "update_interval_s": coordinator.update_interval.total_seconds()
        if coordinator.update_interval
        else None,
        "route": asdict(coordinator.data) if coordinator.data else None,
    }

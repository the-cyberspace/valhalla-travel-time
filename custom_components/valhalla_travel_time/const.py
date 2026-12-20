"""Constants for the Valhalla travel time integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "valhalla_travel_time"

CONF_ORIGIN_ENTITY: Final = "origin_entity"
CONF_ORIGIN_COORDINATES: Final = "origin_coordinates"
CONF_DESTINATION_ENTITY: Final = "destination_entity"
CONF_DESTINATION_COORDINATES: Final = "destination_coordinates"
CONF_COSTING: Final = "costing"
CONF_UPDATE_MINUTES: Final = "update_minutes"

COSTING_AUTO: Final = "auto"
COSTING_BICYCLE: Final = "bicycle"
COSTING_PEDESTRIAN: Final = "pedestrian"
COSTINGS: Final = [COSTING_AUTO, COSTING_BICYCLE, COSTING_PEDESTRIAN]

DEFAULT_COSTING: Final = COSTING_AUTO
DEFAULT_UPDATE_MINUTES: Final = 10
MIN_UPDATE_MINUTES: Final = 5
MAX_UPDATE_MINUTES: Final = 1440

REQUEST_TIMEOUT: Final = 30
# The version is filled in from manifest.json (see helpers.async_create_client).
USER_AGENT: Final = (
    "HomeAssistant-ValhallaTravelTime/{version} "
    "(+https://github.com/the-cyberspace/valhalla-travel-time)"
)
ATTRIBUTION: Final = "Route data © OpenStreetMap contributors (ODbL)"

# Domains whose states can carry a location (latitude/longitude attributes).
LOCATION_DOMAINS: Final = ["zone", "person", "device_tracker", "sensor"]


def update_interval(minutes: int) -> timedelta:
    """Return the polling interval, never shorter than the minimum."""
    return timedelta(minutes=max(MIN_UPDATE_MINUTES, int(minutes)))

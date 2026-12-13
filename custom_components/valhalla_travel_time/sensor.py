"""Travel time and distance sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import UnitOfLength, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import Route
from .const import ATTRIBUTION, DOMAIN
from .coordinator import ValhallaConfigEntry, ValhallaCoordinator

# The coordinator does all requests; entities only read its data.
PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class ValhallaSensorDescription(SensorEntityDescription):
    """Describe a Valhalla sensor."""

    value_fn: Callable[[Route], float]


SENSORS: tuple[ValhallaSensorDescription, ...] = (
    ValhallaSensorDescription(
        key="duration",
        translation_key="duration",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
        value_fn=lambda route: round(route.duration_minutes, 1),
    ),
    ValhallaSensorDescription(
        key="distance",
        translation_key="distance",
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        suggested_display_precision=1,
        value_fn=lambda route: round(route.distance_km, 2),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ValhallaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors for one route."""
    coordinator = entry.runtime_data
    async_add_entities(ValhallaSensor(coordinator, d) for d in SENSORS)


class ValhallaSensor(CoordinatorEntity[ValhallaCoordinator], SensorEntity):
    """A travel time or distance sensor."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION
    entity_description: ValhallaSensorDescription

    def __init__(
        self, coordinator: ValhallaCoordinator, description: ValhallaSensorDescription
    ) -> None:
        """Set up the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Valhalla",
            model="Route",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> float:
        """Return the value from the latest route."""
        return self.entity_description.value_fn(self.coordinator.data)

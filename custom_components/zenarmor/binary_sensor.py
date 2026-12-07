"""Binary sensor platform for Zenarmor (OPNsense)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ZenarmorDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class ZenarmorBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a Zenarmor binary sensor."""

    is_on_fn: Callable[[dict[str, Any]], bool]


BINARY_SENSORS: tuple[ZenarmorBinarySensorDescription, ...] = (
    ZenarmorBinarySensorDescription(
        key="engine_running",
        name="Engine",
        device_class=BinarySensorDeviceClass.RUNNING,
        icon="mdi:engine",
        is_on_fn=lambda d: bool(d.get("engine_running", False)),
    ),
    ZenarmorBinarySensorDescription(
        key="database_running",
        name="Reporting Database",
        device_class=BinarySensorDeviceClass.RUNNING,
        icon="mdi:database-check",
        is_on_fn=lambda d: bool(d.get("db_running", False)),
    ),
    ZenarmorBinarySensorDescription(
        key="cti_healthy",
        name="Cloud Threat Intelligence",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        icon="mdi:cloud-check",
        is_on_fn=lambda d: bool(d.get("cti_healthy", False)),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Zenarmor binary sensors."""
    coordinator: ZenarmorDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ZenarmorBinarySensor(coordinator, entry, desc) for desc in BINARY_SENSORS
    )


class ZenarmorBinarySensor(
    CoordinatorEntity[ZenarmorDataUpdateCoordinator], BinarySensorEntity
):
    """Representation of a Zenarmor binary sensor."""

    entity_description: ZenarmorBinarySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ZenarmorDataUpdateCoordinator,
        entry: ConfigEntry,
        description: ZenarmorBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        hostname = coordinator.data.get("hostname", "OPNsense")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Zenarmor ({hostname})",
            manufacturer="Sunny Valley Networks",
            model=f"Zenarmor {coordinator.data.get('engine_version', '')}".strip(),
            sw_version=coordinator.data.get("engine_version") or None,
        )

    @property
    def is_on(self) -> bool:
        """Return true if the component is healthy/running."""
        return self.entity_description.is_on_fn(self.coordinator.data)

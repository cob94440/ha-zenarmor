"""Sensor platform for Zenarmor (OPNsense)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ZenarmorDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class ZenarmorSensorDescription(SensorEntityDescription):
    """Describe a Zenarmor sensor."""

    value_fn: Callable[[dict[str, Any]], Any]
    attrs_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _summary_attrs(data: dict[str, Any]) -> dict[str, Any]:
    """Full dashboard attributes exposed on the primary sensor for custom:zenarmor-card."""
    return {
        "hostname": data.get("hostname"),
        "platform": data.get("platform"),
        "deployment_mode": data.get("deployment_mode"),
        "engine_running": data.get("engine_running"),
        "engine_version": data.get("engine_version"),
        "app_db_version": data.get("app_db_version"),
        "db_running": data.get("db_running"),
        "db_name": data.get("db_name"),
        "db_version": data.get("db_version"),
        "db_size_mb": data.get("db_size_mb"),
        "cti_healthy": data.get("cti_healthy"),
        "cti_server": data.get("cti_server"),
        "cti_rtt": data.get("cti_rtt"),
        "cti_success_rate": data.get("cti_success_rate"),
        "cti_queries": data.get("cti_queries"),
        "threats_detected": data.get("threats_detected"),
        "threats_blocked": data.get("threats_blocked"),
        "active_devices": data.get("active_devices"),
        "top_threats": data.get("top_threats", []),
        "top_hosts": data.get("top_hosts", []),
        "top_apps": data.get("top_apps", []),
        "interface_name": data.get("interface_name"),
        "tput_in": data.get("tput_in"),
        "tput_out": data.get("tput_out"),
        "bytes_in": data.get("bytes_in"),
        "bytes_out": data.get("bytes_out"),
        "cpu_usage": data.get("cpu_usage"),
        "memory_pct": data.get("memory_pct"),
        "disk_pct": data.get("disk_pct"),
    }


SENSORS: tuple[ZenarmorSensorDescription, ...] = (
    ZenarmorSensorDescription(
        key="threats_detected",
        name="Threats Detected",
        icon="mdi:shield-alert",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("threats_detected", 0),
        attrs_fn=_summary_attrs,
    ),
    ZenarmorSensorDescription(
        key="threats_blocked",
        name="Threats Blocked",
        icon="mdi:shield-lock",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("threats_blocked", 0),
    ),
    ZenarmorSensorDescription(
        key="active_devices",
        name="Active Devices",
        icon="mdi:devices",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("active_devices", 0),
    ),
    ZenarmorSensorDescription(
        key="cti_rtt",
        name="CTI Latency",
        icon="mdi:cloud-check",
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("cti_rtt", 0),
    ),
    ZenarmorSensorDescription(
        key="cti_queries",
        name="CTI Queries",
        icon="mdi:cloud-search",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.get("cti_queries", 0),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Zenarmor sensors."""
    coordinator: ZenarmorDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        ZenarmorSensor(coordinator, entry, desc) for desc in SENSORS
    )


class ZenarmorSensor(CoordinatorEntity[ZenarmorDataUpdateCoordinator], SensorEntity):
    """Representation of a Zenarmor sensor."""

    entity_description: ZenarmorSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ZenarmorDataUpdateCoordinator,
        entry: ConfigEntry,
        description: ZenarmorSensorDescription,
    ) -> None:
        """Initialize the sensor."""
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
    def native_value(self) -> Any:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes if defined."""
        if self.entity_description.attrs_fn:
            return self.entity_description.attrs_fn(self.coordinator.data)
        return None

"""DataUpdateCoordinator for Zenarmor."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ZenarmorApiClient, ZenarmorApiError, ZenarmorAuthError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _parse_chart_list(chart: Any, limit: int = 8) -> list[dict[str, Any]]:
    """Convert Zenarmor {labels: [...], datasets: [{data: [...]}]} into a clean list."""
    if not isinstance(chart, dict):
        return []
    labels = chart.get("labels") or []
    datasets = chart.get("datasets") or []
    values = datasets[0].get("data", []) if datasets and isinstance(datasets[0], dict) else []
    items = []
    for label, value in zip(labels, values):
        if label is None:
            continue
        items.append({"name": str(label), "value": value})
    return items[:limit]


def _normalize_status(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize raw /api/zenarmor/status payload for sensors and the Lovelace card."""
    eastpect = raw.get("eastpect") or {}
    engine = raw.get("engine") or {}
    database = raw.get("database") or {}
    db_info = database.get("info") or {}
    db_version = raw.get("database_version") or {}
    cpu = raw.get("cpu") or {}
    mem = raw.get("memory_usage") or [0, 0]
    disk = raw.get("disk_usage") or [0, 0]

    cti_list = raw.get("cti") or []
    if isinstance(cti_list, dict):
        cti_list = [cti_list]
    cti = cti_list[0] if cti_list else {}

    ifaces = raw.get("interfaces") or []
    if isinstance(ifaces, dict):
        ifaces = [ifaces]
    iface = ifaces[0] if ifaces else {}

    mem_pct = round((mem[0] / mem[1]) * 100, 1) if len(mem) == 2 and mem[1] else 0.0
    disk_pct = round((disk[0] / disk[1]) * 100, 1) if len(disk) == 2 and disk[1] else 0.0

    # Root disk capacity if available
    disks = raw.get("disks") or []
    root_disk = next((d for d in disks if isinstance(d, dict) and d.get("mount_point") == "/"), None)
    if root_disk and root_disk.get("capacity") is not None:
        disk_pct = float(root_disk["capacity"])

    return {
        "hostname": raw.get("hostname", "OPNsense"),
        "platform": raw.get("platform", ""),
        "deployment_mode": raw.get("deployment_mode", ""),
        "engine_running": bool(eastpect.get("status", False)),
        "engine_onboot": bool(eastpect.get("onboot", False)),
        "engine_version": engine.get("version", ""),
        "app_db_version": db_version.get("version", ""),
        "db_running": bool(database.get("status", False)),
        "db_name": db_info.get("name", "SQLite"),
        "db_version": db_info.get("version", ""),
        "db_size_mb": round((database.get("disksize") or 0) / (1024 * 1024), 1),
        "cti_enabled": bool(raw.get("cloud_threat_intel", False)),
        "cti_healthy": bool(cti.get("isHealthy", False)),
        "cti_server": cti.get("server", "Global CTI"),
        "cti_rtt": cti.get("rtt", 0),
        "cti_success_rate": cti.get("success_rate", 0),
        "cti_queries": cti.get("total_queries", 0),
        "threats_detected": int(raw.get("threat_detected") or 0),
        "threats_blocked": int(raw.get("threat_detected_blocked") or 0),
        "active_devices": int(raw.get("active_device") or 0),
        "untrusted_blocked_devices": int(raw.get("untrusted_blocked_devices") or 0),
        "untrusted_blocked_connections": int(raw.get("untrusted_blocked_connections") or 0),
        "top_threats": _parse_chart_list(raw.get("top_detect_threats")),
        "top_hosts": _parse_chart_list(raw.get("top_local_hosts")),
        "top_apps": _parse_chart_list(raw.get("top_apps_categories")),
        "interface_name": iface.get("interface", "lan"),
        "tput_in": int(iface.get("tput_in") or 0),
        "tput_out": int(iface.get("tput_out") or 0),
        "bytes_in": int(iface.get("bytes_in") or 0),
        "bytes_out": int(iface.get("bytes_out") or 0),
        "pps_in": int(iface.get("pps_in") or 0),
        "pps_out": int(iface.get("pps_out") or 0),
        "cpu_usage": cpu.get("usage", 0),
        "memory_pct": mem_pct,
        "disk_pct": disk_pct,
    }


class ZenarmorDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to poll Zenarmor status."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ZenarmorApiClient,
        scan_interval: int,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest data from Zenarmor."""
        try:
            raw = await self.client.async_get_status()
        except ZenarmorAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ZenarmorApiError as err:
            raise UpdateFailed(str(err)) from err
        return _normalize_status(raw)

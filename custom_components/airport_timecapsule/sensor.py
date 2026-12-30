"""Sensoren für AirPort Time Capsule."""
from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfInformation
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import TimeCapsuleConfigEntry
from .entity import TimeCapsuleEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: TimeCapsuleConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [
            BootTimeSensor(c, "boot_time"),
            FirmwareSensor(c, "firmware"),
            ClientsSensor(c, "clients"),
            DiskSizeSensor(c, "disk_size"),
            DiskFreeSensor(c, "disk_free"),
            DiskUsedPercentSensor(c, "disk_used_percent"),
            ProblemsSensor(c, "status_problems"),
            RouterModeSensor(c, "router_mode"),
            StatusLightSensor(c, "status_light"),
            WifiNameSensor(c, "wifi_name"),
            WifiModeSensor(c, "wifi_mode"),
        ]
    )


class BootTimeSensor(TimeCapsuleEntity, SensorEntity):
    _attr_translation_key = "boot_time"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _last: datetime | None = None

    @property
    def native_value(self) -> datetime | None:
        p = self.coordinator.prop("syUT")
        uptime = p.as_int() if p else None
        if uptime is None:
            return None
        boot = (dt_util.utcnow() - timedelta(seconds=uptime)).replace(second=0, microsecond=0)
        # Nur bei echtem Neustart springen, nicht bei Rundungsrauschen
        if self._last is None or abs((boot - self._last).total_seconds()) > 120:
            self._last = boot
        return self._last


class FirmwareSensor(TimeCapsuleEntity, SensorEntity):
    _attr_translation_key = "firmware"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> str | None:
        p = self.coordinator.prop("syVs")
        return p.as_str() if p else None


class _DiskSensor(TimeCapsuleEntity, SensorEntity):
    """Basis für Festplatten-Sensoren; Größen kommen vom Gerät in MiB."""

    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = UnitOfInformation.MEBIBYTES
    _attr_suggested_unit_of_measurement = UnitOfInformation.GIBIBYTES
    _attr_suggested_display_precision = 0

    @property
    def extra_state_attributes(self) -> dict | None:
        d = self.coordinator.disk()
        if d is None:
            return None
        disk, part = d
        return {"model": disk.get("vendor"), "volume": part.get("name")}


class DiskSizeSensor(_DiskSensor):
    _attr_translation_key = "disk_size"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self) -> int | None:
        d = self.coordinator.disk()
        return d[0].get("size") if d else None


class DiskFreeSensor(_DiskSensor):
    _attr_translation_key = "disk_free"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int | None:
        d = self.coordinator.disk()
        return d[1].get("sizeFree") if d else None


class DiskUsedPercentSensor(TimeCapsuleEntity, SensorEntity):
    _attr_translation_key = "disk_used_percent"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_suggested_display_precision = 1
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:harddisk"

    @property
    def native_value(self) -> float | None:
        d = self.coordinator.disk()
        if not d:
            return None
        size, free = d[1].get("size"), d[1].get("sizeFree")
        if not size or free is None:
            return None
        return round((size - free) / size * 100, 1)


class ProblemsSensor(TimeCapsuleEntity, SensorEntity):
    """Anzahl der vom Gerät gemeldeten Probleme; die Codes stehen in den Attributen."""

    _attr_translation_key = "status_problems"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:alert-circle-outline"

    @property
    def _codes(self) -> list[str] | None:
        data = self.coordinator.cfb("sySt")
        if not isinstance(data, dict):
            return None
        return [p.get("code", "?") for p in data.get("problems", []) if isinstance(p, dict)]

    @property
    def native_value(self) -> int | None:
        codes = self._codes
        return None if codes is None else len(codes)

    @property
    def extra_state_attributes(self) -> dict | None:
        codes = self._codes
        return None if codes is None else {"codes": codes}


class RouterModeSensor(TimeCapsuleEntity, SensorEntity):
    """Bridge, nur DHCP oder Router mit NAT (aus raDS und raNA)."""

    _attr_translation_key = "router_mode"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["bridge", "dhcp_only", "router"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:router-network"

    @property
    def native_value(self) -> str | None:
        dhcp, nat = self.coordinator.prop("raDS"), self.coordinator.prop("raNA")
        if dhcp is None or nat is None:
            return None
        if nat.as_int():
            return "router"
        return "dhcp_only" if dhcp.as_int() else "bridge"


class StatusLightSensor(TimeCapsuleEntity, SensorEntity):
    """Status-LED: immer an oder blinkt bei Aktivität."""

    _attr_translation_key = "status_light"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["always_on", "flash_on_activity"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:led-on"

    @property
    def native_value(self) -> str | None:
        p = self.coordinator.prop("leAc")
        return {1: "always_on", 2: "flash_on_activity"}.get(p.as_int()) if p else None


class WifiNameSensor(TimeCapsuleEntity, SensorEntity):
    """Name des WLANs (SSID)."""

    _attr_translation_key = "wifi_name"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:wifi-cog"

    @property
    def native_value(self) -> str | None:
        info = self.coordinator.wifi_info
        return info.get("ssid") if info else None

    @property
    def extra_state_attributes(self) -> dict | None:
        info = self.coordinator.wifi_info
        return {"guest_network_name": info.get("guest_ssid")} if info else None


class WifiModeSensor(TimeCapsuleEntity, SensorEntity):
    """Netzwerkmodus des Funkmoduls."""

    _attr_translation_key = "wifi_mode"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["create", "join_or_extend", "off"]
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:wifi-settings"

    @property
    def native_value(self) -> str | None:
        info = self.coordinator.wifi_info
        return {0: "create", 1: "join_or_extend", 3: "off"}.get(info.get("mode")) if info else None


class ClientsSensor(TimeCapsuleEntity, SensorEntity):
    """Anzahl der per WLAN verbundenen Geräte (aus raSL: Schnittstelle -> Clientliste)."""

    _attr_translation_key = "clients"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:wifi"

    @property
    def _stations(self) -> dict | None:
        data = self.coordinator.cfb("raSL")
        return data if isinstance(data, dict) else None

    @property
    def native_value(self) -> int | None:
        s = self._stations
        if s is None:
            return None
        return sum(len(v) for v in s.values() if isinstance(v, list))

    @property
    def extra_state_attributes(self) -> dict | None:
        s = self._stations
        if s is None:
            return None
        return {"per_interface": {k: len(v) for k, v in s.items() if isinstance(v, list)}}

"""Binäre Sensoren für AirPort Time Capsule."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import TimeCapsuleConfigEntry
from .entity import TimeCapsuleEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: TimeCapsuleConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    async_add_entities(
        [
            DiskAsleepSensor(c, "disk_asleep"),
            SmartProblemSensor(c, "smart_problem"),
            AutoUpdateSensor(c, "auto_update"),
        ]
    )


class AutoUpdateSensor(TimeCapsuleEntity, BinarySensorEntity):
    """An = die Basisstation sucht selbst nach Firmware-Updates."""

    _attr_translation_key = "auto_update"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        p = self.coordinator.prop("SUEn")
        return None if p is None else bool(p.as_int())


class SmartProblemSensor(TimeCapsuleEntity, BinarySensorEntity):
    """An = SMART meldet etwas anderes als „verified“."""

    _attr_translation_key = "smart_problem"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def is_on(self) -> bool | None:
        d = self.coordinator.disk()
        status = d[0].get("smartStatus") if d else None
        return None if status is None else status != "verified"

    @property
    def extra_state_attributes(self) -> dict | None:
        d = self.coordinator.disk()
        return {"smart_status": d[0].get("smartStatus")} if d else None


class DiskAsleepSensor(TimeCapsuleEntity, BinarySensorEntity):
    """An = Festplatte im Ruhezustand (heruntergefahren)."""

    _attr_translation_key = "disk_asleep"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:harddisk"

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.cfb("dSpn")
        if isinstance(data, dict) and "DiskHasSpunDown" in data:
            return bool(data["DiskHasSpunDown"])
        return None

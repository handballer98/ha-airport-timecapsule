"""Basis-Entität."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import TimeCapsuleCoordinator


class TimeCapsuleEntity(CoordinatorEntity[TimeCapsuleCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: TimeCapsuleCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        name = coordinator.prop("syNm")
        model = coordinator.prop("syAP")
        fw = coordinator.prop("syVs")
        serial = coordinator.prop("sySN")
        desc = coordinator.prop("syDs")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=(name.as_str() if name else None) or "Time Capsule",
            manufacturer="Apple",
            model=(
                desc.as_str().replace("Apple ", "").rsplit(" V", 1)[0]
                if desc
                else (f"AirPort (Produkt-ID {model.as_int()})" if model else "AirPort")
            ),
            sw_version=fw.as_str() if fw else None,
            serial_number=serial.as_str() if serial else None,
        )

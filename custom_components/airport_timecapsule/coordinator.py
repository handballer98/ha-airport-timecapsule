"""Datenabruf für AirPort Time Capsule."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .acp import AcpClient, AcpError, AcpProperty
from .cfb import CfbError, parse_cfb
from .const import DOMAIN, POLL_PROPS

_LOGGER = logging.getLogger(__name__)

type TimeCapsuleConfigEntry = ConfigEntry["TimeCapsuleCoordinator"]


def _wifi_summary(prop: AcpProperty | None) -> dict | None:
    """Netzwerkname und Modus aus der WiFi-Eigenschaft; Passwörter bleiben draußen."""
    if prop is None or prop.value is None:
        return None
    try:
        radio = parse_cfb(prop.value)["radios"][0]
        vaps = radio.get("vaps")
        guest = vaps[0] if isinstance(vaps, list) and vaps and isinstance(vaps[0], dict) else {}
        return {"ssid": radio.get("raNm"), "mode": radio.get("raSt"), "guest_ssid": guest.get("raNm")}
    except (CfbError, KeyError, IndexError, TypeError, AttributeError):
        return None


class TimeCapsuleCoordinator(DataUpdateCoordinator[dict[str, AcpProperty]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: AcpClient) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(seconds=60),
        )
        self.client = client
        self.wifi_info: dict | None = None

    async def _async_update_data(self) -> dict[str, AcpProperty]:
        try:
            props = await self.client.get_properties(POLL_PROPS)
        except AcpError as err:
            raise UpdateFailed(str(err)) from err
        # Die WiFi-Eigenschaft enthält das WLAN-Passwort: nur Unkritisches behalten.
        self.wifi_info = _wifi_summary(props.pop("WiFi", None))
        return props

    def prop(self, name: str) -> AcpProperty | None:
        p = (self.data or {}).get(name)
        return p if p is not None and p.value is not None else None

    def disk(self) -> tuple[dict, dict] | None:
        """Erste Festplatte und deren erste Partition mit Größenangaben (Werte in MiB)."""
        data = self.cfb("MaSt")
        if not isinstance(data, list) or not data or not isinstance(data[0], dict):
            return None
        disk = data[0]
        parts = [p for p in disk.get("partitions", []) if isinstance(p, dict) and "sizeFree" in p]
        return (disk, parts[0]) if parts else None

    def cfb(self, name: str) -> Any | None:
        """Eigenschaft als CFB0-Struktur, None wenn nicht vorhanden oder unlesbar."""
        p = self.prop(name)
        if p is None:
            return None
        try:
            return parse_cfb(p.value)
        except CfbError as err:
            _LOGGER.debug("%s nicht lesbar: %s", name, err)
            return None

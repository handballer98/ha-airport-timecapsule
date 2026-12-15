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


class TimeCapsuleCoordinator(DataUpdateCoordinator[dict[str, AcpProperty]]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: AcpClient) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN,
            update_interval=timedelta(seconds=60),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, AcpProperty]:
        try:
            return await self.client.get_properties(POLL_PROPS)
        except AcpError as err:
            raise UpdateFailed(str(err)) from err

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

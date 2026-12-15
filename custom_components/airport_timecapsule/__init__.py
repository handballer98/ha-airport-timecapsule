"""AirPort Time Capsule Integration."""
from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, Platform
from homeassistant.core import HomeAssistant

from .acp import AcpClient
from .coordinator import TimeCapsuleConfigEntry, TimeCapsuleCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON]


async def async_setup_entry(hass: HomeAssistant, entry: TimeCapsuleConfigEntry) -> bool:
    client = AcpClient(entry.data[CONF_HOST], entry.data[CONF_PASSWORD])
    coordinator = TimeCapsuleCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TimeCapsuleConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

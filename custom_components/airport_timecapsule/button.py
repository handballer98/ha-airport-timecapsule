"""Buttons für AirPort Time Capsule."""
from __future__ import annotations

import logging
import os
import string

from homeassistant.components import persistent_notification
from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .acp import AcpError, AcpProperty
from .cfb import CfbError, parse_cfb, redact
from .const import PROBE_PROPS, SECRET_PROPS, WIFI_SAFE_KEYS
from .coordinator import TimeCapsuleConfigEntry
from .entity import TimeCapsuleEntity

_LOGGER = logging.getLogger(__name__)
DIR = "custom_components/airport_timecapsule/"
DUMP_FILE = DIR + "dump.txt"
PROBE_FILE = DIR + "probe.txt"
_ALNUM = string.digits + string.ascii_letters
BATCH = 20


async def async_setup_entry(
    hass: HomeAssistant, entry: TimeCapsuleConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    c = entry.runtime_data
    async_add_entities([RestartButton(c, "restart"), DumpButton(c, "dump")])


class RestartButton(TimeCapsuleEntity, ButtonEntity):
    _attr_translation_key = "restart"
    _attr_device_class = ButtonDeviceClass.RESTART

    async def async_press(self) -> None:
        try:
            await self.coordinator.client.reboot()
        except AcpError as err:
            raise HomeAssistantError(f"Neustart fehlgeschlagen: {err}") from err


class DumpButton(TimeCapsuleEntity, ButtonEntity):
    """Liest Kandidaten-Eigenschaften und schreibt sie nach dump.txt (ohne Passwörter)."""

    _attr_translation_key = "dump"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    async def async_press(self) -> None:
        client = self.coordinator.client
        extra = await self.hass.async_add_executor_job(_read_probe, self.hass.config.path(PROBE_FILE))
        names = [n for n in dict.fromkeys(PROBE_PROPS + extra) if len(n) == 4 and n not in SECRET_PROPS]
        lines: list[str] = []
        supported = 0
        for i in range(0, len(names), BATCH):
            batch = names[i : i + BATCH]
            try:
                result = await client.get_properties(batch)
            except AcpError:
                result = {}
                for name in batch:
                    try:
                        result.update(await client.get_properties([name]))
                    except AcpError as err:
                        lines.append(f"{name}: FEHLER {err}")
            for name in batch:
                p = result.get(name)
                if p is not None and p.error is None and p.value is not None:
                    supported += 1
                    lines.append(_describe(p))
        try:
            wifi = (await client.get_properties(["WiFi"])).get("WiFi")
            if wifi is not None and wifi.value is not None:
                lines.append(_describe_wifi(wifi))
        except AcpError as err:
            lines.append(f"WiFi: FEHLER {err}")
        lines.append(f"# {supported} von {len(names)} Namen unterstützt")
        path = self.hass.config.path(DUMP_FILE)
        await self.hass.async_add_executor_job(_write, path, "\n".join(lines))
        persistent_notification.async_create(
            self.hass,
            f"{supported} von {len(names)} Eigenschaften gelesen.\n\nGespeichert unter `/config/{DUMP_FILE}`.",
            title="Time Capsule: Diagnose",
            notification_id="airport_timecapsule_dump",
        )


def _describe(p: AcpProperty) -> str:
    v = p.value or b""
    head = f"{p.name}: {len(v)} Byte | "
    if v.startswith(b"CFB0"):
        try:
            return head + "CFB " + repr(redact(parse_cfb(v)))
        except CfbError as err:
            return head + f"CFB nicht lesbar ({err}) | hex {v[:600].hex()}"
    parts = [f"hex {v[:64].hex()}"]
    if len(v) in (1, 2, 4, 8):
        parts.append(f"int {int.from_bytes(v, 'big')}")
    txt = v.rstrip(b"\x00")
    if txt and all(32 <= c < 127 for c in txt):
        parts.append(f"text {txt.decode()}")
    return head + " | ".join(parts)


def _safe(value, key=""):
    """Zeigt Struktur und unkritische Werte; Texte außerhalb der Whitelist werden verdeckt."""
    if isinstance(value, dict):
        return {k: _safe(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [_safe(v, key) for v in value]
    if isinstance(value, str) and key not in WIFI_SAFE_KEYS:
        return f"<Text, {len(value)} Zeichen>"
    return value


def _mask(data: bytes) -> str:
    """Hex-Ausgabe, bei der längere Textstücke (mögliche Passwörter) durch * ersetzt sind."""
    out, run = bytearray(), bytearray()
    for c in data + b"\x00":
        if 32 <= c < 127:
            run.append(c)
            continue
        out += b"*" * len(run) if len(run) >= 8 else run
        run.clear()
        out.append(c)
    return bytes(out[:-1]).hex()


def _describe_wifi(p: AcpProperty) -> str:
    v = p.value or b""
    head = f"WiFi: {len(v)} Byte | "
    try:
        return head + "CFB " + repr(_safe(parse_cfb(v)))
    except CfbError as err:
        return head + f"CFB nicht lesbar ({err}) | maskiert {_mask(v)[:1200]}"


def _read_probe(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    names: list[str] = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("scan:") and len(line) == 7:
                names += [line[5:7] + c for c in _ALNUM]
            else:
                names.append(line)
    return names


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")

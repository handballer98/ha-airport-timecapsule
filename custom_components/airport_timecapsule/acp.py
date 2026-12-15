"""Schlanker Client für Apples AirPort-Verwaltungsprotokoll ACP (TCP 5009).

Nutzt die klassische ACP-Authentifizierung (Schlüssel im Header), die alle
AirPort-Firmwares 7.x verstehen. Das Passwort ist dabei nur schwach verschleiert,
deshalb nur im lokalen Netz verwenden.
"""
from __future__ import annotations

import asyncio
import contextlib
import struct
import zlib
from dataclasses import dataclass

PORT = 5009
_TIMEOUT = 10
_MAGIC = b"acpp"
_VERSION = 0x00030001
_HDR = struct.Struct("!4sIIIiIIIi12x32s48x")  # 128 Byte
_ELEM = struct.Struct("!4sII")  # Name, Flags, Größe
_STATIC_KEY = bytes.fromhex("5b6faf5d9d5b0e1351f2da1de7e8d673")
_NULL = b"\x00" * 4
CMD_GETPROP = 0x14
CMD_SETPROP = 0x15


class AcpError(Exception):
    """Allgemeiner ACP-Fehler."""


class AcpAuthError(AcpError):
    """Gerät hat die Anfrage abgelehnt (meist falsches Passwort)."""


class AcpConnectionError(AcpError):
    """Gerät nicht erreichbar oder Verbindung abgebrochen."""


@dataclass
class AcpProperty:
    name: str
    value: bytes | None
    error: int | None = None

    def as_str(self) -> str | None:
        if self.value is None:
            return None
        return self.value.rstrip(b"\x00").decode("utf-8", "replace")

    def as_int(self) -> int | None:
        if self.value is None or len(self.value) not in (1, 2, 4, 8):
            return None
        return int.from_bytes(self.value, "big")


def _header_key(password: str) -> bytes:
    pw = password.encode("utf-8")[:32].ljust(32, b"\x00")
    return bytes(b ^ (((i + 0x55) & 0xFF) ^ _STATIC_KEY[i % 16]) for i, b in enumerate(pw))


def _message(command: int, flags: int, body: bytes, key: bytes) -> bytes:
    body_ck = zlib.adler32(body) if body else 1
    fields = [_MAGIC, _VERSION, 0, body_ck, len(body), flags, 0, command, 0, key]
    fields[2] = zlib.adler32(_HDR.pack(*fields))
    return _HDR.pack(*fields) + body


def _element(name: str, value: bytes = _NULL, flags: int = 0) -> bytes:
    return _ELEM.pack(name.encode("ascii"), flags, len(value)) + value


class AcpClient:
    """Eine TCP-Verbindung pro Anfrage – robust gegen Neustarts des Geräts."""

    def __init__(self, host: str, password: str, port: int = PORT) -> None:
        self.host = host
        self.port = port
        self._key = _header_key(password)
        self._lock = asyncio.Lock()

    async def _open(self):
        try:
            return await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port), _TIMEOUT
            )
        except (OSError, asyncio.TimeoutError) as err:
            raise AcpConnectionError(f"{self.host}:{self.port} nicht erreichbar: {err}") from err

    @staticmethod
    async def _close(writer) -> None:
        writer.close()
        with contextlib.suppress(Exception):
            await writer.wait_closed()

    async def get_properties(self, names: list[str]) -> dict[str, AcpProperty]:
        async with self._lock:
            reader, writer = await self._open()
            try:
                body = b"".join(_element(n) for n in names)
                writer.write(_message(CMD_GETPROP, 4, body, self._key))
                await writer.drain()
                return await asyncio.wait_for(self._read_props(reader), _TIMEOUT)
            except asyncio.TimeoutError as err:
                raise AcpConnectionError("Zeitüberschreitung beim Lesen") from err
            except (asyncio.IncompleteReadError, ConnectionError) as err:
                raise AcpConnectionError("Verbindung abgebrochen") from err
            finally:
                await self._close(writer)

    @staticmethod
    async def _read_props(reader) -> dict[str, AcpProperty]:
        hdr = _HDR.unpack(await reader.readexactly(_HDR.size))
        if hdr[0] != _MAGIC:
            raise AcpError("Ungültige Antwort (kein ACP-Gerät?)")
        if hdr[8] != 0:
            raise AcpAuthError(f"Anfrage abgelehnt, Fehlercode {hdr[8]} (Passwort prüfen)")
        result: dict[str, AcpProperty] = {}
        while True:
            name, flags, size = _ELEM.unpack(await reader.readexactly(_ELEM.size))
            value = await reader.readexactly(size) if size else b""
            if name == _NULL:
                return result
            key = name.decode("ascii", "replace")
            if flags & 1:
                code = struct.unpack("!i", value[:4])[0] if len(value) >= 4 else -1
                result[key] = AcpProperty(key, None, code)
            else:
                result[key] = AcpProperty(key, value)

    async def reboot(self) -> None:
        async with self._lock:
            reader, writer = await self._open()
            try:
                body = _element("acRB", struct.pack("!I", 0))
                writer.write(_message(CMD_SETPROP, 0, body, self._key))
                await writer.drain()
                # Das Gerät startet oft neu, bevor es antwortet – das ist ok.
                with contextlib.suppress(
                    asyncio.TimeoutError, asyncio.IncompleteReadError, ConnectionError
                ):
                    hdr = _HDR.unpack(await asyncio.wait_for(reader.readexactly(_HDR.size), 5))
                    if hdr[8] != 0:
                        raise AcpAuthError(f"Neustart abgelehnt, Fehlercode {hdr[8]}")
            finally:
                await self._close(writer)

"""Parser für das CFB0-Binärformat der AirPort-Basisstationen (nur bekannte Marker)."""
from __future__ import annotations

import re
from typing import Any

_SECRET = re.compile(r"pass|pw|secret|psk|key", re.I)


class CfbError(ValueError):
    """Unbekanntes oder defektes CFB0-Format."""


def parse_cfb(data: bytes) -> Any:
    if not (data.startswith(b"CFB0") and data.endswith(b"END!")):
        raise CfbError("kein CFB0")
    try:
        return _value(data[4:-4], 0)[0]
    except IndexError as err:
        raise CfbError("unerwartetes Ende") from err


def _value(b: bytes, pos: int) -> tuple[Any, int]:
    m = b[pos]
    pos += 1
    if m == 0xD0:  # Dictionary
        out: dict[str, Any] = {}
        while b[pos] != 0:
            k, pos = _value(b, pos)
            v, pos = _value(b, pos)
            out[str(k)] = v
        return out, pos + 1
    if m == 0xA0:  # Array
        items: list[Any] = []
        while b[pos] != 0:
            v, pos = _value(b, pos)
            items.append(v)
        return items, pos + 1
    if m == 0x70:  # String, nullterminiert
        end = b.index(b"\x00", pos)
        return b[pos:end].decode("utf-8", "replace"), end + 1
    if m == 0x08:  # false
        return False, pos
    if m == 0x09:  # true
        return True, pos
    if 0x10 <= m <= 0x13:  # Ganzzahl mit 1, 2, 4 oder 8 Byte (big endian)
        n = 1 << (m - 0x10)
        if pos + n > len(b):
            raise CfbError("Zahl ragt über das Ende")
        return int.from_bytes(b[pos : pos + n], "big"), pos + n
    if m == 0x46:  # MAC-Adresse, 6 Byte
        if pos + 6 > len(b):
            raise CfbError("MAC ragt über das Ende")
        return ":".join(f"{x:02x}" for x in b[pos : pos + 6]), pos + 6
    if m == 0x4F:  # Binärdaten: Länge als Zahl, dann Bytes
        length, pos = _value(b, pos)
        if not isinstance(length, int) or pos + length > len(b):
            raise CfbError("ungültige Datenlänge")
        return f"<{length} Byte>", pos + length
    raise CfbError(f"unbekannter Marker 0x{m:02x} an Position {pos - 1}")


def redact(value: Any) -> Any:
    """Ersetzt Werte unter Schlüsseln, die nach Passwort aussehen."""
    if isinstance(value, dict):
        return {k: "***" if _SECRET.search(k) else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value

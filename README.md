<p align="center">
  <img src="https://raw.githubusercontent.com/Handballer98/ha-airport-timecapsule/main/custom_components/airport_timecapsule/brand/icon.png" width="128" alt="AirPort Time Capsule icon">
</p>

# AirPort Time Capsule for Home Assistant

Local integration for Apple **Time Capsule / AirPort** base stations. It talks to the device's management interface (ACP, TCP port 5009) – no cloud, no extra software on the device.

> Not affiliated with Apple. Apple discontinued these devices in 2018, and macOS 27 drops Time Capsule support – this integration helps you keep an eye on yours while it still runs.

## Features

| Entity | Description |
|---|---|
| Disk used (%), disk free, disk capacity | Fill level of the internal disk – handy for a "backup disk almost full" notification |
| Disk SMART problem | On if SMART reports anything other than "verified" |
| Disk asleep | Whether the disk has spun down |
| Wi-Fi clients | Number of devices connected to the base station's Wi-Fi |
| Reported problems | Number of problems the device reports (codes in attributes) |
| Wi-Fi network name, Wi-Fi mode | Name (guest network name as attribute) and mode: create / join or extend / off. The Wi-Fi password is **never** read or stored |
| Router mode | Bridge, DHCP only or router (NAT) |
| Status light, automatic firmware updates | Read-only settings of the base station |
| Last boot, Firmware | Diagnostic sensors; serial number appears on the device page |
| Restart button | Reboots the base station |
| Read properties button | Writes raw device data to `dump.txt` for bug reports (passwords are left out) |

## Installation

### HACS (custom repository)

1. HACS → ⋮ → **Custom repositories**
2. Repository: `https://github.com/Handballer98/ha-airport-timecapsule`, category **Integration**
3. Download, restart Home Assistant
4. **Settings → Devices & services → Add integration → AirPort Time Capsule**

### Manual

Copy `custom_components/airport_timecapsule` to `/config/custom_components/` and restart.

## Setup

Enter the base station's IP address and its **base station password** (the admin password from AirPort Utility – not the Wi-Fi password).

## Notes and limitations

- Tested only on one Time Capsule (802.11ac, product ID 119, firmware 7.9.1). Reports from other models are welcome – please attach `dump.txt` (check it first; it contains network details).
- The classic ACP authentication only lightly obscures the password on the wire. Use it on a trusted local network only.
- A device tracker for Wi-Fi clients is not available yet; the client list format is only partly known.
- The protocol was reverse-engineered by the community; Apple does not document it.

## Deutsch

Lokale Integration für Apple Time Capsule und AirPort-Basisstationen: Plattenbelegung, SMART-Status, Ruhezustand, WLAN-Clients, Firmware, Neustart-Button. Einrichtung über HACS als benutzerdefiniertes Repository, danach IP-Adresse und **Basisstations-Passwort** eintragen (nicht das WLAN-Passwort).

## License

MIT

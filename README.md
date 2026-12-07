<div align="center">

<img src="icon.png" alt="Komeco Connect LAN" width="128" />

# Komeco Connect LAN (`komeco-connect-lan`)

**100% Local (LAN-only) Home Assistant Add-on & Integration for Komeco Wi-Fi devices — zero cloud, zero internet dependency.**

🇺🇸 **English** | [🇧🇷 Português (Brasil)](README.pt-BR.md)

[![Release](https://img.shields.io/github/v/release/rubensflinco/komeco-connect-lan?style=flat-square&color=orange)](https://github.com/rubensflinco/komeco-connect-lan/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-green?style=flat-square)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.8%2B-41BDF5?style=flat-square&logo=home-assistant)](https://www.home-assistant.io/)
[![IoT Class: Local Polling](https://img.shields.io/badge/IoT%20class-local__polling-2ea44f?style=flat-square)](custom_components/komeco_connect/manifest.json)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange?style=flat-square)](https://hacs.xyz/)
[![Validate](https://github.com/rubensflinco/komeco-connect-lan/actions/workflows/validate.yml/badge.svg)](https://github.com/rubensflinco/komeco-connect-lan/actions/workflows/validate.yml)

<br />

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Frubensflinco%2Fkomeco-connect-lan)
[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=komeco_connect)

</div>

**Keywords:** Home Assistant · Komeco · Aquecedor a gás · Gas Water Heater · LAN-only · Local Polling · Add-on · HACS · Reverse Engineering · Open Source

---

## About the Project

**Komeco Connect LAN** (`komeco-connect-lan`) is an open-source Home Assistant Add-on and Local Integration designed to control and monitor Komeco Wi-Fi devices **exclusively over your local network (LAN)** — with **no internet connection or manufacturer cloud required**.

- **Current Primary Focus:** **Komeco Gas Water Heater** (*Aquecedor a gás*, `device_type = 4`), including power switch, target temperature (`35°C+`), temperature presets, zero-cold-water mode (model-dependent), and telemetry/diagnostics.
- **Open-Source Community Architecture:** Built with a modular device registry (`custom_components/komeco_connect/const.py` and `komeco_connect_lan/app/main.py`) so contributors can map and add new Komeco devices (heat pumps, solar heaters, pressurizers, air conditioners, pool equipment, etc.) over LAN.
- **AI-Ready Reverse Engineering Context (`.agents/`):** Ships with structured agent rules, reverse-engineering skills, and a persistent `.agents/learnings/` knowledge base so every new packet capture, port scan, or protocol discovery is preserved for future contributors and AI assistants.
- **Legacy Cloud Code Archived:** All previous AWS Cognito / API Gateway / AWS IoT cloud code has been **disabled** and moved to [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) strictly as historical schema reference.

---

## Repository Structure

| Path | Purpose |
| --- | --- |
| [`komeco_connect_lan/`](komeco_connect_lan/DOCS.md) | Home Assistant Add-on (`config.yaml`, `Dockerfile`, `run.sh`, `app/main.py`) |
| [`repository.yaml`](repository.yaml) | Home Assistant Add-on Store repository metadata |
| [`custom_components/komeco_connect/`](custom_components/komeco_connect/manifest.json) | Local-polling Home Assistant integration (`iot_class: local_polling`) |
| [`tools/lan_mapper.py`](tools/lan_mapper.py) | Zero-dependency LAN discovery & reverse-engineering scanner (Hi-Flying UDP `48899`, Tuya UDP `6666`/`6667`, IoT TCP ports) |
| [`.agents/`](.agents/learnings/README.md) | Agent rules, skills (`lan-reverse-engineering`, `ha-addon-development`), and persistent `.md` learnings |
| [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) | Disabled historical cloud code (reference only, never imported at runtime) |
| [`tests/`](tests/) | Unit tests for LAN client, temperature presets, and usage aggregation |

---

## Installation

### Option 1: Home Assistant Add-on (Recommended)

1. Click the **Add Add-on Repository** button above, or in Home Assistant go to **Settings → Add-ons → Add-on Store → ⋮ → Repositories** and add:
   ```text
   https://github.com/rubensflinco/komeco-connect-lan
   ```
2. Install **Komeco Connect LAN**, configure your `lan_host` / `lan_port` (or leave `lan_host` empty with `discovery_on_start: true`), and start the add-on.

### Option 2: Custom Integration via HACS

1. Open **HACS → Integrations → ⋮ → Custom repositories**.
2. Add `https://github.com/rubensflinco/komeco-connect-lan` with category **Integration**.
3. Install **Komeco Connect LAN** and restart Home Assistant.
4. Go to **Settings → Devices & Services → Add Integration → Komeco Connect LAN** and enter your device's LAN IP/port.

---

## LAN Discovery & Reverse Engineering

To map a Komeco device on your own local network, run the built-in zero-dependency mapper from the repository root:

```bash
python tools/lan_mapper.py --subnet auto
```

It checks:
- **Hi-Flying UDP `48899`** (`HF-A11ASSISTHREAD` broadcast, used by `HF-LPT130B` modules)
- **Tuya UDP `6666` / `6667`** passive broadcast beacons
- **Common IoT TCP ports** (`80`, `443`, `1883`, `6668`, `8000`, `8080`, `8883`, `8899`, `10001`)

For deep packet capture (`tcpdump` / Wireshark), APK inspection (`jadx`), and local protocol reproduction, follow [`.agents/skills/lan-reverse-engineering/SKILL.md`](.agents/skills/lan-reverse-engineering/SKILL.md).

> [!IMPORTANT]
> Only inspect, capture, or probe devices you own and local networks you are authorized to audit.

---

## Contributing

Contributions from the community are the core of **Komeco Connect LAN**! Whether you want to help map the Gas Water Heater's local protocol or add support for another Komeco appliance, here is how to contribute:

### 1. Fork & Set Up Locally

```bash
git clone https://github.com/rubensflinco/komeco-connect-lan.git
cd komeco-connect-lan
python -m unittest discover -s tests -v
```

### 2. Map Your Komeco Device on Your LAN

1. Run `python tools/lan_mapper.py --subnet auto` on the same Wi-Fi/LAN as your device.
2. Follow the workflow in [`.agents/skills/lan-reverse-engineering/SKILL.md`](.agents/skills/lan-reverse-engineering/SKILL.md).
3. **Document every finding** (sanitized MAC OUI, open ports, UDP/TCP payloads, PCAP notes, hardware module) in [`.agents/learnings/`](.agents/learnings/README.md) — for example [`komeco-gas-heater-lan.md`](.agents/learnings/komeco-gas-heater-lan.md) or a new `<device-name>.md`.

### 3. Add a New Komeco Device Type

1. Register the new device type in [`custom_components/komeco_connect/const.py`](custom_components/komeco_connect/const.py) (`SUPPORTED_DEVICE_TYPES`) and [`komeco_connect_lan/app/main.py`](komeco_connect_lan/app/main.py) (`DEVICE_REGISTRY`).
2. Keep **100% LAN-only** behavior — never add internet or cloud API calls (see [`.agents/rules/00-lan-only-architecture.md`](.agents/rules/00-lan-only-architecture.md)).
3. Add unit tests in `tests/` using local mock servers or fixtures, and make sure all tests pass:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Open a Pull Request targeting `main` describing your device model, test results, and updated `.agents/learnings/` documentation.

---

## Disclaimer & License

- This is an **unofficial**, community-driven open-source project and is **not affiliated with Komeco**.
- Licensed under the [MIT License](LICENSE). See [CHANGELOG.md](CHANGELOG.md) for release history.

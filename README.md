# Komeco Connect LAN (`komeco-connect-lan`)

**100% LAN-only** Home Assistant Add-on & Local Integration for Komeco devices — **zero internet or cloud dependency**.

> [!NOTE]
> **Project Pivot**: This project has been converted from a cloud-dependent integration to a **100% local (LAN) architecture**.
> Legacy cloud/AWS code has been disabled and archived in [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) strictly for historical reference.

## Scope & Open-Source Roadmap

- **Primary Device**: **Komeco Gas Water Heater** (`Aquecedor a gás`, `device_type = 4`).
- **Community Extensible**: Built with a modular device registry (`custom_components/komeco_connect/const.py` and `komeco_connect_lan/app/main.py`) so community contributors can map and add other Komeco Wi-Fi devices over LAN.

## Project Structure

- [`komeco_connect_lan/`](komeco_connect_lan/DOCS.md) — Home Assistant Add-on (`config.yaml`, `Dockerfile`, `run.sh`, `app/main.py`).
- [`repository.yaml`](repository.yaml) — Home Assistant Add-on Store repository descriptor.
- [`custom_components/komeco_connect/`](custom_components/komeco_connect/manifest.json) — Local-polling Home Assistant integration (`iot_class: local_polling`).
- [`tools/lan_mapper.py`](tools/lan_mapper.py) — Zero-dependency LAN discovery & reverse-engineering mapper (Hi-Flying UDP `48899`, Tuya UDP `6666`/`6667`, IoT TCP port scan).
- [`.agents/`](.agents/learnings/README.md) — AI agent rules, skills (`lan-reverse-engineering`, `ha-addon-development`), and continuous learnings.
- [`docs/legacy_cloud_reference/`](docs/legacy_cloud_reference/README.md) — Disabled historical cloud implementation (reference only).

## LAN Reverse Engineering & Discovery

To map your Komeco device on your local network:

```bash
python tools/lan_mapper.py --subnet auto
```

Follow the full workflow in [`.agents/skills/lan-reverse-engineering/SKILL.md`](.agents/skills/lan-reverse-engineering/SKILL.md) and record all findings in [`.agents/learnings/komeco-gas-heater-lan.md`](.agents/learnings/komeco-gas-heater-lan.md).

## Running Tests

```bash
python -m unittest discover -s tests -v
```

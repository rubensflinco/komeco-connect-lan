---
name: ha-addon-development
description: Guide for building, testing, and extending the komeco-connect-lan Home Assistant Addon and adding new Komeco device types in an open-source, 100% LAN-only architecture.
---

# Skill: Home Assistant Addon & Open-Source Device Registry

Use this skill when modifying the `komeco_connect_lan/` Home Assistant Addon, updating `custom_components/komeco_connect/`, or adding support for a new Komeco device type.

## Project Structure

- `repository.yaml` — Home Assistant Add-on Store repository metadata.
- `komeco_connect_lan/` — The Home Assistant Addon:
  - `config.yaml` — Addon manifest (`host_network: true`, options schema, supported architectures).
  - `Dockerfile` — Lightweight Python container with zero cloud/AWS dependencies.
  - `run.sh` — Container entrypoint.
  - `app/main.py` — Local LAN bridge / poller & device registry.
  - `DOCS.md` — User-facing Home Assistant Addon documentation.
- `custom_components/komeco_connect/` — Local-polling HA custom integration (`iot_class: local_polling`).
- `docs/legacy_cloud_reference/` — Archived cloud code (disabled, reference only).

## Adding a New Komeco Device Type (Community Guide)

1. **Map the device on LAN** using `.agents/skills/lan-reverse-engineering/SKILL.md` and document its state/command payload in `.agents/learnings/<device-name>.md`.
2. **Register the device type** in `custom_components/komeco_connect/const.py` (`SUPPORTED_DEVICE_TYPES`) and in `komeco_connect_lan/app/main.py` (`DEVICE_REGISTRY`).
3. **Add unit tests** in `tests/` mocking the local LAN HTTP/TCP response (no internet/cloud mocks).
4. **Verify**:
   ```bash
   python -m unittest discover -s tests -v
   ```

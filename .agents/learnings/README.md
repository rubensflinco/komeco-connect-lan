# `.agents/learnings/` — Continuous Reverse-Engineering Knowledge Base

This directory stores all verified discoveries, network captures, protocol schemas, hardware notes, and Home Assistant Addon learnings for `komeco-connect-lan`.

## Index

- [`komeco-gas-heater-lan.md`](./komeco-gas-heater-lan.md) — Baseline hardware, Wi-Fi module, historical payload fields, and LAN reverse-engineering log for the Komeco Gas Water Heater (`device_type = 4`).

## Contributing a New Device Learning

1. Copy the entry template in `komeco-gas-heater-lan.md`.
2. Name the file `<komeco-device-slug>.md` (e.g., `komeco-heat-pump.md`).
3. Record only observed evidence (ports, UDP/TCP payloads, MAC OUI, PCAP summaries) and mark unverified ideas as `[HYPOTHESIS]`.

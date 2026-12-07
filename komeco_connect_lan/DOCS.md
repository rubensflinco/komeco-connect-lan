# Home Assistant Add-on: Komeco Connect LAN

**100% LAN-only** Home Assistant Add-on for Komeco devices — zero cloud or internet dependency.

## Current Device Support

- **Gas Water Heater (`gas_heater`)** — Primary supported device.
- Designed as an open-source, modular project so community contributors can add more Komeco devices over LAN.

## Configuration

| Option | Description | Default |
| --- | --- | --- |
| `lan_host` | IP or hostname of your Komeco device / local bridge on LAN | `""` |
| `lan_port` | Local TCP/HTTP port | `80` |
| `lan_ssl` | Use HTTPS for local HTTP JSON requests | `false` |
| `device_type` | Komeco device profile (`gas_heater`) | `gas_heater` |
| `scan_interval` | Polling interval in seconds (`5`–`3600`) | `30` |
| `discovery_on_start` | Run local UDP/TCP discovery probe on startup when `lan_host` is empty | `true` |
| `log_level` | `debug`, `info`, `warning`, or `error` | `info` |

## Reverse Engineering Your Device on LAN

If your stock Komeco device has not been mapped on LAN yet, run the discovery script from the repository root on your local machine:

```bash
python tools/lan_mapper.py --subnet auto
```

Save all findings in `.agents/learnings/` following `.agents/skills/lan-reverse-engineering/SKILL.md`.

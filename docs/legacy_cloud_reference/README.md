# Legacy Cloud Reference (Disabled / Historical Only)

> [!WARNING]
> **100% LAN Mode Policy**: The files in this directory are **disabled** and MUST NOT be imported, executed, or re-enabled in runtime code.
> `komeco-connect-lan` operates exclusively on the local network (LAN) with zero internet dependency.

## Purpose

These archived files preserve historical knowledge from the original cloud-based `komeco-connect` integration for AI agents and open-source contributors:

- `api.py.legacy` — Historical AWS Cognito / API Gateway / SigV4 client. Useful only as a reference for **payload schemas, field names, and device semantics** (e.g. `switch`, `temp_set`, `zero_cold_water_mode`, `zero_cold_water_mode_status`, `temp_current_output`, `temp_current_input`, `gas_consumption_m3_s`, `water_L_s`, `DEVICE_TYPE_LABELS`).
- `realtime.py.legacy` — Historical AWS IoT Shadow MQTT-over-WebSocket listener. Useful only as a reference for `$aws/things/<thing>/shadow` reported field names.

## What Replaced Them

- Local LAN transport: `custom_components/komeco_connect/lan.py`
- Pure data normalization helpers: `custom_components/komeco_connect/utils.py`
- Home Assistant Addon (LAN bridge & discovery): `komeco_connect_lan/`
- LAN reverse-engineering skills & learnings: `.agents/`

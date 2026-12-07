# Learnings: Komeco Gas Water Heater (`device_type = 4`) — LAN Mode

## Baseline Knowledge (from project history & `docs/legacy_cloud_reference/`)

### Hardware & Wi-Fi Module
- **Known Module Class**: Hi-Flying `HF-LPT130B` (seen on stock Connect Komeco gas heaters such as KO 38D Prime Wi-Fi).
- **Historical Metadata Note**: `tuyaId` was observed in cloud device metadata, though it was not directly usable as a standard local Tuya device in earlier tests.
- **Stock Network Behavior Observed Previously**:
  - Stock units scanned on a typical home LAN appeared to talk **outbound to AWS IoT** only and did not expose an obvious inbound HTTP/MQTT control API on ports `80/443/1883/8883/8899/8080/8000/502/10001`.
  - **Open Investigation**: Check Hi-Flying AT/UDP discovery port `48899/udp` (`HF-A11ASSISTHREAD`), Tuya UDP `6666/6667`, mDNS `5353/udp`, and PCAP during power-on / provisioning / app control.

### Known State & Command Fields (from historical shadow & dashboard schemas)
- **Control Commands**:
  - `switch`: `bool` (`true` / `false`)
  - `temp_set`: `int` (min `35` °C)
  - `zero_cold_water_mode`: `int` (model-dependent)
  - `zero_cold_water_mode_status`: `bool` (model-dependent)
- **Telemetry Fields**:
  - Temperatures: `current_temp`, `temp_current_output`, `temp_current_input`
  - States: flame, motor, water, antifreeze, flow, productivity, mode (`Device Mode Code`), error code
  - Usage buckets (historical): `gas_consumption_m3_s` (total m³), `water_L_s` (total liters), `usage_time_min`, `turned_on_times`

### Local Bridge Protocol (`komeco-connect-lan` standard shape)
- HTTP JSON:
  - `GET /api/v1/state` (also `/komeco/state`, `/api/state`, `/state`)
  - `POST /api/v1/command` (also `/komeco/command`, `/api/command`, `/command`)
- TCP JSON-lines (e.g. port `8899`):
  - `{"type": "get_state"}`
  - `{"type": "command", "payload": {"switch": true, "temp_set": 40}}`

---

## Reverse Engineering Log

### Entry Template
- **Date**: YYYY-MM-DD
- **Device / Model**: e.g. Komeco KO 38D Prime Wi-Fi
- **Evidence**: Command run, sanitized IP/MAC OUI, open ports, PCAP/UDP output
- **Conclusion**: Verified behavior or `[HYPOTHESIS]`
- **Next Step**: What to test or implement next

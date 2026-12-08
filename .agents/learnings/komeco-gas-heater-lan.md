# Learnings: Komeco Gas Water Heater (`device_type = 4`) — LAN Mode

## Baseline Knowledge (from project history & `docs/legacy_cloud_reference/`)

### Hardware & Wi-Fi Module
- **Confirmed Model**: Komeco **KO 38D Prime GN** (`KO38DPRIME1BFGN1`, batch `20250101`, `VW/005`, serial `001780`).
- **Known Module Class**: Hi-Flying `HF-LPT130B` (MAC OUI `D4:27:87`).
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

### 2026-12-07 — Initial LAN Discovery (`10.0.1.144`)
- **Device / Model**: Komeco Gas Water Heater (`Aquecedor de gás`, Hi-Flying `HF-LPT130B`)
- **Evidence**:
  - `python tools/lan_mapper.py --subnet auto` on `10.0.1.0/24`:
    - **UDP `48899` (`HF-A11ASSISTHREAD`)**: `10.0.1.144,D42787BE8712,HF-LPT130B` (OUI `D4:27:87`).
    - **TCP port probe** (`21, 22, 23, 80, 443, 502, 1883, 5000, 6668, 8000, 8080, 8883, 8899, 9000, 10001`): only port `80` open.
    - **HTTP `GET /status` on `10.0.1.144:80`**: `HTTP 401`, `Server: HTTPD`, `WWW-Authenticate: Basic realm="USER LOGIN"`, `Date: Thu, 01 Jan 1970 00:20:05 GMT`.
- **Conclusion**:
  - Auto-discovery of Komeco gas heaters on LAN works natively via Hi-Flying UDP `48899` (`HF-A11ASSISTHREAD`).
  - Port `80` runs the stock Hi-Flying embedded `HTTPD` admin interface (Basic Auth). No unauthenticated local REST state/command endpoint was found on the probed paths (`/`, `/index.html`, `/api/v1/state`, `/status`, `/info`).
- **Next Step**:
  - Capture LAN traffic (PCAP via router mirror / Wireshark) for `10.0.1.144` during boot and app control, and/or inspect the official APK (`jadx`) to confirm whether any local LAN control protocol exists or if `HF-LPT130B` only speaks outbound AWS IoT over UART.

### 2026-12-07 — TCP Scan & Wi-Fi Power-Save Behavior (`10.0.1.144`)
- **Device / Model**: Komeco Gas Water Heater (`HF-LPT130B`)
- **Evidence**:
  - Full TCP scan `1–65535` at high concurrency (`500`, `0.25s` timeout) returned `[]` and temporarily saturated the embedded LwIP TCP stack.
  - Gentle scan (`concurrency=5`, `0.6s` timeout) immediately afterward also returned `[]`.
  - `ping -n 1 10.0.1.144` returned `TTL=255, tempo=389ms` and unicast `UDP 48899` (`HF-A11ASSISTHREAD`) still answered immediately with `10.0.1.144,D42787BE8712,HF-LPT130B`.
- **Conclusion**:
  - `HF-LPT130B` operates in Wi-Fi power-save mode (~389ms wake latency) with a small embedded LwIP TCP socket table. High-concurrency TCP scans and short timeouts (`< 1.5s`) are unreliable against it; `tools/lan_mapper.py` should use higher timeouts / lower concurrency for `HF-LPT130B` targets, and `UDP 48899` is the most reliable discovery mechanism.
- **Next Step**:
  - Run a Wireshark/ER605 PCAP capture on `10.0.1.144` or inspect the official Komeco APK (`jadx`) to see the exact protocol used during normal operation.

### 2026-12-07 — Active HA Control + LAN Broadcast/Multicast Capture (`10.0.1.144`)
- **Device / Model**: Komeco Gas Water Heater (`HF-LPT130B`, `10.0.1.144`)
- **Evidence**:
  - Controlled via `ha-server` (`https://ha-lan.rubensflinco.com.br`): `switch.lavanderia_aquecedor_power` (`turn_on` -> `turn_off`) and `water_heater.lavanderia_aquecedor_heater` (`set_temperature` `38°C` -> `35°C`).
  - Simultaneous 18s LAN UDP listener on `5353/udp` (mDNS), `1900/udp` (SSDP), `6666/udp` & `6667/udp` (Tuya), `48899/udp` (Hi-Flying): captured `33` packets from other LAN devices, `0` packets from `10.0.1.144`.
  - HA diagnostic sensors during test: `binary_sensor.lavanderia_aquecedor_connected = on`, `binary_sensor.lavanderia_aquecedor_lan_reachable = off`.
- **Conclusion**:
  - During state changes and commands, `10.0.1.144` does not emit mDNS, SSDP, Tuya, or Hi-Flying LAN broadcasts. Unicast traffic between `10.0.1.144` and `10.0.1.1` is not visible to other hosts on a switched/Wi-Fi LAN without router port mirroring.
- **Next Step**:
  - Check router/AdGuard logs or capture unicast traffic via switch/router port mirror for `10.0.1.144`, and/or inspect the official APK (`jadx`) or UART bridge on `HF-LPT130B` to establish a 100% local LAN control path.

### 2026-12-07 — AdGuard DNS Querylog Check (`10.0.1.114`)
- **Evidence**:
  - Queried AdGuard Home (`http://10.0.1.114/control/querylog`) for `10.0.1.144` and `iot.us-east-1`: both returned `[]` (AdGuard `running=true`, `protection_enabled=true`, but LAN DHCP is in public DNS failover `1.1.1.1`/`8.8.8.8`).
- **Conclusion**:
  - DNS querylog is not currently capturing `10.0.1.144` because DHCP points to public DNS. To observe `10.0.1.144` unicast traffic, either enable Port Mirroring on the switch/router to a capture host (`tcpdump`/`Wireshark`), or proceed to APK static analysis (`jadx`) / UART inspection of `HF-LPT130B`.

### 2026-12-07 — HTTP Port 80 (`admin:admin`) Check on `10.0.1.144`
- **Evidence**:
  - `GET http://10.0.1.144/status` (and `/`, `/index.html`, `/index_en.html`, `/home.html`, `/system.html`, `/network.html`, `/serial.html`, `/uart.html`, `/sta.html`, `/mode.html`, `/main.html`, `/status.html`, `/en/index.html`, `/cn/index.html`, `/site.html`, `/left.html`, `/top.html`, `/do_cmd.html`, `/wifi.html`, `/ap.html`, `/cgi-bin/`) with `Basic admin:admin` passed `401` authentication and returned `HTTP 404 Not Found` (`charset=gb2312`).
- **Conclusion**:
  - The factory default `admin:admin` is accepted by the embedded `HTTPD`, but Komeco's `HF-LPT130B` firmware stripped out the standard Hi-Flying web configuration pages. Port 80 does not expose a usable admin UI or REST API.
- **Next Step**:
  - Either capture unicast traffic via switch/router Port Mirroring, inspect the official APK (`jadx`), or inspect the UART interface between `HF-LPT130B` and the heater mainboard.

### 2026-12-07/08 — Official Android APK (`br.com.connect.komeco`) Inspection
- **Evidence**:
  - Pulled `br.com.connect.komeco` (`base.apk`, 87 MB) from POCO X6 5G via `adb`.
  - App is React Native (Hermes bytecode `assets/index.android.bundle`) + Tuya SDK + Hi-Flying `SmartLink` SDK (`classes3.dex`..`classes5.dex`, `10.10.100.254`).
  - String scan of `assets/index.android.bundle`:
    - `HF-A11`: `0` hits; `10.10.100`: `0` hits; `48899` / `8899`: `0` protocol hits (only worklet IDs / hex colors).
    - `192.168.4.1/rpc`: EVSE (`Carregador veicular`) AP-mode setup only.
    - Gas heater endpoints in bundle: `/getGasHeaterParamsDash?deviceId=`, `/getDataset?name=session&deviceId=`, `/send-commmand`.
- **Conclusion (Confirmed)**:
  - The official Komeco app uses Hi-Flying `SmartLink` (`10.10.100.254`) **only** for Wi-Fi provisioning of the `HF-LPT130B` module.
  - There is **no hidden local LAN control protocol** in the stock `HF-LPT130B` firmware or the official app for the Gas Water Heater — stock firmware only communicates outbound to AWS IoT.
  - Therefore, a **100% LAN-only** solution for the Komeco Gas Water Heater requires either:
    1. **Hardware/UART bridge**: Tapping or replacing the `HF-LPT130B` module's UART link to the heater mainboard (e.g., ESP32 / ESPHome exposing the `komeco-connect-lan` local HTTP/TCP JSON protocol), **or**
    2. **Local DNS + TLS/MQTT MITM proxy** (only if custom CA / unpinned TLS is accepted by `HF-LPT130B`, which is unlikely if AWS IoT root CA + mutual TLS client cert is hardcoded in flash).
- **Next Step**:
  - Document the `HF-LPT130B` UART / ESP32 local bridge path as the primary 100% offline/LAN hardware target for `komeco-connect-lan` (while keeping `UDP 48899` discovery for stock module detection).

### Entry Template
- **Date**: YYYY-MM-DD
- **Device / Model**: e.g. Komeco KO 38D Prime Wi-Fi
- **Evidence**: Command run, sanitized IP/MAC OUI, open ports, PCAP/UDP output
- **Conclusion**: Verified behavior or `[HYPOTHESIS]`
- **Next Step**: What to test or implement next

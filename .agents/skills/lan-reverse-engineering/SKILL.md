---
name: lan-reverse-engineering
description: Structured workflow for discovering and reverse-engineering Komeco Wi-Fi devices (starting with the Gas Water Heater) on the developer's or contributor's local network (LAN) without cloud dependency.
---

# Skill: LAN Reverse Engineering for Komeco Wi-Fi Devices

Use this skill when mapping a developer's or contributor's local network (LAN) to discover a Komeco device, identify its Wi-Fi module/protocol, capture traffic, or test local control commands.

> **Scope Reminder**: Only inspect devices you own and local networks you are authorized to audit. Always save new discoveries to `.agents/learnings/`.

## Reference Repositories & Tools

This skill synthesizes patterns from:
1. **`smartworldarafath/REA_Skill`** — Agent skills for PCAP analysis, WebSockets, binary payloads, and APK protocol recovery.
2. **`smartworldarafath/Reverse-Engineer-WiFi-Router`** — Network discovery, admin APIs, and firmware inspection workflows.
3. **`morluto/rea`** — Evidence-driven reverse engineering (`reverse-engineer-anything`).
4. **`jasonacox/tinytuya`** — Python CLI/library for LAN Tuya discovery (`python -m tinytuya scan`), local key extraction, and local TCP/UDP control.
5. **`Geri-Borbas/.NET.Library.TuyaKit`** — .NET reference for local Tuya TCP framing.
6. **`akitaonrails/autohaus-reverse-engineer`** — Practical case study: APK decompilation (`jadx`) + mapping TCP/UDP/MQTT commands on LAN.

---

## Step 1: LAN Discovery & Device Fingerprinting

Run the built-in LAN mapper from the repo root:

```bash
python tools/lan_mapper.py --subnet auto
```

What it checks on your local `/24`:
1. **ARP / MAC OUI lookup**: Identify Wi-Fi module vendors (e.g., Hi-Flying `HF-LPT130B`, Espressif, Tuya/Realtek).
2. **Hi-Flying UDP Discovery (`48899/udp`)**: Sends `HF-A11ASSISTHREAD` broadcast (classic Hi-Flying AT+UDP discovery used by `HF-LPT130B` modules).
3. **Tuya UDP Broadcast Listener (`6666/udp`, `6667/udp`)**: Listens briefly for Tuya LAN broadcast beacons (relevant because `tuyaId` appeared in historical metadata).
4. **TCP Port Scan**: Probes `80, 443, 1883, 6668, 8000, 8080, 8883, 8899, 10001` (HTTP, MQTT, Tuya TCP, transparent serial-over-TCP).

Record the device IP, MAC, and any open ports/UDP responses in `.agents/learnings/komeco-gas-heater-lan.md`.

---

## Step 2: Passive Traffic Capture (PCAP)

If the device does not answer direct LAN probes, capture its traffic on the LAN (e.g., router mirror port, host AP, or local gateway):

```bash
# Isolate traffic for the heater's IP on Linux/macOS/WSL:
sudo tcpdump -i any -w komeco_heater.pcap host <HEATER_IP>
```

Inspect with `tshark` or Wireshark:
```bash
tshark -r komeco_heater.pcap -Y "ip.addr == <HEATER_IP>" -T fields -e frame.number -e ip.src -e ip.dst -e tcp.dstport -e udp.dstport -e _ws.col.Protocol
```

Look for:
- Outbound DNS queries (e.g. AWS IoT endpoints, NTP, OTA firmware URLs)
- TLS ClientHello SNI / MQTT / HTTP / raw TCP on `8899`, `6668`, `1883`, `8883`
- Local mDNS (`5353/udp`) or SSDP (`1900/udp`) announcements during boot/power-cycle

---

## Step 3: Static Analysis (APK / Firmware) — When Traffic Is Encrypted or Opaque

Following `akitaonrails/autohaus-reverse-engineer` and `smartworldarafath/REA_Skill`:
1. **APK Inspection** (using `jadx` / `apktool` on an officially obtained APK):
   - Search for local socket/UDP/mDNS/Hi-Flying strings (`HF-A11ASSISTHREAD`, `48899`, `8899`, `6668`, `tuyaId`, `localKey`, `SmartConfig`, `AirKiss`).
   - Check if the official app has any hidden LAN provisioning or local debug mode.
2. **Firmware / Hardware Inspection** (only if you have physical/authorized access to your own device):
   - `binwalk` on captured/local firmware images.
   - Check if the `HF-LPT130B` (or similar MCU+Wi-Fi bridge) uses a standard UART protocol between the Wi-Fi module and the heater mainboard.

---

## Step 4: Local Reproduction & Validation

1. Write a minimal Python reproduction script (`asyncio` / `socket` / `aiohttp` / `tinytuya`) in `tools/` or `tests/`.
2. Verify read state (`switch`, `temp_set`, `current_temp`, flow/flame status) and write commands (`switch`, `temp_set`).
3. If the stock firmware has **no** inbound LAN API (e.g., outbound-only AWS IoT), document the UART/Wi-Fi bridge findings so a local ESPHome / custom bridge firmware can expose the `komeco-connect-lan` local HTTP/TCP JSON protocol.
4. **Save all findings** in `.agents/learnings/komeco-gas-heater-lan.md` immediately!

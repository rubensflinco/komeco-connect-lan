# Rule 02: Authorized LAN Reverse Engineering Scope

1. **Authorized Devices & Networks Only**:
   - Perform LAN scanning, packet capture (`tcpdump`/`Wireshark`/`tshark`), APK inspection (`jadx`/`apktool`), and local protocol probing **only** on devices you own and local networks you are authorized to inspect.
   - Never target external cloud servers or third-party networks.

2. **Reference Repositories**:
   - Follow structured reverse-engineering practices from these community references:
     - `smartworldarafath/REA_Skill` — agent skills for PCAP, WebSocket, binary, and APK protocol recovery.
     - `smartworldarafath/Reverse-Engineer-WiFi-Router` — network/firmware/admin API auditing patterns.
     - `morluto/rea` — structured evidence-driven reverse engineering (`reverse-engineer-anything`).
     - `jasonacox/tinytuya` — Python CLI/library for local LAN Tuya device discovery & inspection.
     - `Geri-Borbas/.NET.Library.TuyaKit` — .NET local TCP Tuya protocol reference.
     - `akitaonrails/autohaus-reverse-engineer` — APK decompilation (`jadx`) + LAN TCP/UDP/MQTT command mapping case study.

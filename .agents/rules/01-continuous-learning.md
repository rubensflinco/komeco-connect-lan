# Rule 01: Continuous Learning & Context Persistence

1. **Always Persist New Discoveries**:
   - Whenever you discover new facts about the local network, device hardware, Wi-Fi module, open ports, mDNS/UDP broadcasts, packet payloads, protocol handshakes, or Home Assistant Addon quirks, you **MUST** record them in `.agents/learnings/`.
   - Use `.agents/learnings/komeco-gas-heater-lan.md` for gas water heater findings, or create a dedicated `.md` file per device/topic (e.g., `.agents/learnings/hf-lpt130b-protocol.md`).

2. **Format for Learnings**:
   - Include: **Date**, **Device / Model**, **Evidence** (command run, PCAP/probe output, sanitized IP/MAC), **Conclusion**, and **Next Step**.
   - Never invent or extrapolate unverified protocol behavior; mark hypotheses clearly as `[HYPOTHESIS]` until confirmed on a real LAN device.

3. **Update Documentation**:
   - When a protocol or device capability is confirmed, also update `komeco_connect_lan/DOCS.md` and `README.md` so community contributors benefit.

"""Komeco Connect LAN Add-on entrypoint (100% local network, zero internet)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
import socket
from typing import Any

from aiohttp import ClientSession, ClientTimeout

OPTIONS_PATH = Path("/data/options.json")

# Open-source device registry: start with Komeco Gas Water Heater,
# extensible by community contributors for additional Komeco devices.
DEVICE_REGISTRY: dict[str, dict[str, Any]] = {
    "gas_heater": {
        "device_type_id": 4,
        "label": "Aquecedor a gas",
        "http_state_paths": ("/api/v1/state", "/komeco/state", "/api/state", "/state"),
        "http_command_paths": ("/api/v1/command", "/komeco/command", "/api/command", "/command"),
        "probe_ports": (80, 443, 1883, 6668, 8000, 8080, 8883, 8899, 10001),
    }
}


def load_options() -> dict[str, Any]:
    """Load Home Assistant addon options or environment overrides."""
    if OPTIONS_PATH.exists():
        return json.loads(OPTIONS_PATH.read_text(encoding="utf-8"))
    return {
        "lan_host": os.getenv("KOMECO_LAN_HOST", ""),
        "lan_port": int(os.getenv("KOMECO_LAN_PORT", "80")),
        "lan_ssl": os.getenv("KOMECO_LAN_SSL", "false").lower() == "true",
        "device_type": os.getenv("KOMECO_DEVICE_TYPE", "gas_heater"),
        "scan_interval": int(os.getenv("KOMECO_SCAN_INTERVAL", "30")),
        "discovery_on_start": os.getenv("KOMECO_DISCOVERY_ON_START", "true").lower() == "true",
        "log_level": os.getenv("KOMECO_LOG_LEVEL", "info"),
    }


def probe_hiflying_udp(timeout: float = 2.0) -> list[dict[str, str]]:
    """Send Hi-Flying HF-A11ASSISTHREAD broadcast on UDP 48899 (LAN-only)."""
    hits: list[dict[str, str]] = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(timeout)
    try:
        sock.sendto(b"HF-A11ASSISTHREAD", ("255.255.255.255", 48899))
        while True:
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                break
            hits.append({"ip": addr[0], "response": data.decode("utf-8", errors="replace").strip()})
    finally:
        sock.close()
    return hits


async def poll_lan_device(
    session: ClientSession,
    *,
    host: str,
    port: int,
    use_ssl: bool,
    device_type: str,
    logger: logging.Logger,
) -> dict[str, Any] | None:
    """Poll a Komeco device or local bridge over LAN HTTP JSON."""
    profile = DEVICE_REGISTRY.get(device_type, DEVICE_REGISTRY["gas_heater"])
    scheme = "https" if use_ssl else "http"
    for path in profile["http_state_paths"]:
        url = f"{scheme}://{host}:{port}{path}"
        try:
            async with session.get(url, timeout=ClientTimeout(total=3.0)) as resp:
                if resp.status == 200:
                    payload = await resp.json(content_type=None)
                    if isinstance(payload, dict):
                        logger.debug("LAN state from %s: %s", url, payload)
                        return payload
        except Exception as err:  # noqa: BLE001
            logger.debug("LAN probe %s failed: %s", url, err)
    return None


async def async_main() -> None:
    options = load_options()
    level_name = str(options.get("log_level", "info")).upper()
    logging.basicConfig(
        level=getattr(logging, level_name, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("komeco_connect_lan")

    device_type = str(options.get("device_type", "gas_heater"))
    if device_type not in DEVICE_REGISTRY:
        logger.warning("Unknown device_type=%s; defaulting to gas_heater", device_type)
        device_type = "gas_heater"

    host = str(options.get("lan_host") or "").strip()
    port = int(options.get("lan_port") or 80)
    use_ssl = bool(options.get("lan_ssl", False))
    scan_interval = max(5, int(options.get("scan_interval") or 30))

    logger.info(
        "Starting Komeco Connect LAN Add-on (device_type=%s, host=%s, port=%s)",
        device_type,
        host or "<auto-discover>",
        port,
    )

    if not host and options.get("discovery_on_start", True):
        udp_hits = probe_hiflying_udp()
        logger.info("Hi-Flying UDP 48899 discovery hits: %s", udp_hits)

    async with ClientSession() as session:
        while True:
            if host:
                state = await poll_lan_device(
                    session,
                    host=host,
                    port=port,
                    use_ssl=use_ssl,
                    device_type=device_type,
                    logger=logger,
                )
                if state is None:
                    logger.warning("No LAN state response from %s:%s", host, port)
                else:
                    logger.info("LAN state received from %s:%s", host, port)
            else:
                logger.info("Waiting for lan_host configuration (running in discovery idle mode).")
            await asyncio.sleep(scan_interval)


if __name__ == "__main__":
    asyncio.run(async_main())

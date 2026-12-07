#!/usr/bin/env python3
"""LAN discovery & reverse-engineering mapper for Komeco Wi-Fi devices.

Runs 100% locally on your LAN (Python stdlib only, zero external dependencies).
Helps developers and community contributors discover:
1. Hi-Flying (HF-LPT130B) UDP 48899 broadcast responses (HF-A11ASSISTHREAD)
2. Tuya UDP 6666/6667 broadcast beacons (passive listener)
3. Open IoT TCP ports across the local /24 subnet
"""

from __future__ import annotations

import argparse
import asyncio
import ipaddress
import json
import socket
import time
from typing import Any

DEFAULT_PORTS: tuple[int, ...] = (80, 443, 1883, 6668, 8000, 8080, 8883, 8899, 10001)


def guess_local_cidr() -> str:
    """Guess the local /24 subnet from the primary LAN interface."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # UDP connect does not send packets; it only selects the outbound interface.
        sock.connect(("192.168.1.1", 80))
        ip = sock.getsockname()[0]
    except OSError:
        ip = "192.168.1.1"
    finally:
        sock.close()
    return str(ipaddress.ip_network(f"{ip}/24", strict=False))


def probe_hiflying_udp(timeout: float = 2.5) -> list[dict[str, str]]:
    """Probe UDP 48899 for Hi-Flying HF-LPT130B / HF-A11 modules."""
    results: list[dict[str, str]] = []
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.settimeout(timeout)
    try:
        sock.sendto(b"HF-A11ASSISTHREAD", ("255.255.255.255", 48899))
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                data, addr = sock.recvfrom(2048)
            except socket.timeout:
                break
            results.append(
                {
                    "ip": addr[0],
                    "port": str(addr[1]),
                    "payload": data.decode("utf-8", errors="replace").strip(),
                }
            )
    except OSError as err:
        results.append({"error": str(err)})
    finally:
        sock.close()
    return results


def listen_tuya_udp(duration: float = 3.0) -> list[dict[str, Any]]:
    """Passively listen on UDP 6666/6667 for Tuya LAN broadcast beacons."""
    hits: list[dict[str, Any]] = []
    sockets: list[tuple[int, socket.socket]] = []
    for port in (6666, 6667):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.setblocking(False)
        try:
            s.bind(("", port))
            sockets.append((port, s))
        except OSError:
            s.close()

    deadline = time.monotonic() + duration
    try:
        while time.monotonic() < deadline and sockets:
            for port, s in sockets:
                try:
                    data, addr = s.recvfrom(4096)
                    hits.append(
                        {
                            "udp_port": port,
                            "ip": addr[0],
                            "length": len(data),
                            "hex_prefix": data[:32].hex(),
                        }
                    )
                except BlockingIOError:
                    continue
            time.sleep(0.05)
    finally:
        for _, s in sockets:
            s.close()
    return hits


async def scan_subnet_ports(
    cidr: str,
    ports: tuple[int, ...] = DEFAULT_PORTS,
    concurrency: int = 64,
    timeout: float = 0.35,
) -> list[dict[str, Any]]:
    """Scan a /24 (<= 512 addresses) for open IoT TCP ports."""
    net = ipaddress.ip_network(cidr, strict=False)
    if net.num_addresses > 512:
        raise ValueError(f"Subnet {cidr} too large ({net.num_addresses} addresses; max 512)")

    sem = asyncio.Semaphore(concurrency)
    open_endpoints: list[dict[str, Any]] = []

    async def _probe(ip: str, port: int) -> None:
        async with sem:
            try:
                _, writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, port),
                    timeout=timeout,
                )
            except (OSError, asyncio.TimeoutError):
                return
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:  # noqa: BLE001
                pass
            open_endpoints.append({"ip": ip, "port": port})

    tasks = [
        asyncio.create_task(_probe(str(host), port))
        for host in net.hosts()
        for port in ports
    ]
    if tasks:
        await asyncio.gather(*tasks)
    open_endpoints.sort(key=lambda item: (item["ip"], item["port"]))
    return open_endpoints


def main() -> None:
    parser = argparse.ArgumentParser(description="Komeco Connect LAN Discovery & Mapper")
    parser.add_argument("--subnet", default="auto", help="CIDR to scan (e.g. 192.168.1.0/24 or 'auto')")
    parser.add_argument("--listen-tuya", type=float, default=3.0, help="Seconds to listen on UDP 6666/6667")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    cidr = guess_local_cidr() if args.subnet == "auto" else args.subnet
    hiflying = probe_hiflying_udp()
    tuya = listen_tuya_udp(duration=args.listen_tuya)
    tcp_hits = asyncio.run(scan_subnet_ports(cidr))

    report = {
        "subnet": cidr,
        "hiflying_udp_48899": hiflying,
        "tuya_udp_6666_6667": tuya,
        "open_tcp_ports": tcp_hits,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"=== Komeco LAN Mapper Report ({cidr}) ===")
        print(f"Hi-Flying UDP 48899 hits: {len(hiflying)}")
        for item in hiflying:
            print(f"  - {item}")
        print(f"Tuya UDP 6666/6667 beacons: {len(tuya)}")
        for item in tuya:
            print(f"  - {item}")
        print(f"Open IoT TCP endpoints: {len(tcp_hits)}")
        for item in tcp_hits:
            print(f"  - {item['ip']}:{item['port']}")


if __name__ == "__main__":
    main()

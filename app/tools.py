"""On-demand network utilities for a single device, mirroring Fing's toolbox:
ping, a deeper port scan, traceroute and Wake-on-LAN."""
import socket
import struct
import subprocess

from scanner import COMMON_PORTS, port_scan

EXTRA_PORTS = {
    21: "ftp", 25: "smtp", 53: "dns", 110: "pop3", 139: "netbios",
    143: "imap", 993: "imaps", 995: "pop3s", 1883: "mqtt", 5000: "upnp",
    5353: "mdns", 5900: "vnc", 6000: "x11", 8443: "https-alt", 49152: "upnp",
}


def ping(ip, count=4, timeout=1):
    try:
        out = subprocess.run(
            ["ping", "-c", str(count), "-W", str(timeout), ip],
            capture_output=True, text=True, timeout=count * timeout + 3,
        )
        return {"ok": out.returncode == 0, "output": out.stdout or out.stderr}
    except Exception as exc:
        return {"ok": False, "output": str(exc)}


def traceroute(ip, max_hops=15):
    try:
        out = subprocess.run(
            ["traceroute", "-m", str(max_hops), "-w", "1", ip],
            capture_output=True, text=True, timeout=30,
        )
        return out.stdout or out.stderr
    except FileNotFoundError:
        return "traceroute not available in this container image"
    except Exception as exc:
        return str(exc)


def deep_port_scan(ip):
    ports = {**COMMON_PORTS, **EXTRA_PORTS}
    open_ports = port_scan(ip, ports=ports, timeout=0.6)
    return [{"port": p, "service": ports.get(p, "?")} for p in sorted(open_ports)]


def wake_on_lan(mac):
    """Sends a magic packet so a sleeping device (PC, NAS) can be woken remotely."""
    mac_bytes = bytes.fromhex(mac.replace(":", "").replace("-", ""))
    packet = b"\xff" * 6 + mac_bytes * 16
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.sendto(packet, ("255.255.255.255", 9))
    sock.close()
    return True

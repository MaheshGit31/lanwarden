"""Passive-ish discovery of friendly names via mDNS/Bonjour and SSDP/UPnP.
Devices broadcast these themselves on the LAN to be found (printers, casters,
smart speakers, etc.) - this just listens, it doesn't probe anything new."""
import socket
import struct
import threading
import time

SSDP_ADDR = ("239.255.255.250", 1900)
SSDP_MSEARCH = (
    "M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\n"
    'MAN: "ssdp:discover"\r\nMX: 2\r\nST: ssdp:all\r\n\r\n'
).encode()


def ssdp_discover(timeout=3):
    """Returns {ip: {"hostname": str, "services": [str]}} from SSDP responses."""
    results = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.settimeout(timeout)
    try:
        sock.sendto(SSDP_MSEARCH, SSDP_ADDR)
        end = time.time() + timeout
        while time.time() < end:
            try:
                data, (ip, _) = sock.recvfrom(4096)
            except socket.timeout:
                break
            text = data.decode(errors="ignore")
            server = next((l.split(":", 1)[1].strip() for l in text.splitlines()
                           if l.lower().startswith("server:")), "")
            st = next((l.split(":", 1)[1].strip() for l in text.splitlines()
                       if l.lower().startswith("st:")), "")
            entry = results.setdefault(ip, {"hostname": "", "services": []})
            if server:
                entry["hostname"] = entry["hostname"] or server.split()[0]
                entry["services"].append(server)
            if st:
                entry["services"].append(st)
    finally:
        sock.close()
    return results


def by_mac(db, ssdp_results):
    """Maps the IP-keyed SSDP results onto the MACs already known from the ARP sweep."""
    ip_to_mac = {d["ip"]: d["mac"] for d in db.devices() if d.get("ip")}
    out = {}
    for ip, info in ssdp_results.items():
        mac = ip_to_mac.get(ip)
        if mac:
            out[mac] = info
    return out


def background_loop(db, interval=120):
    """Runs SSDP discovery on a timer and folds results back into the devices
    table between full scans, so printers/speakers/etc. pick up names faster."""
    while True:
        try:
            results = ssdp_discover()
            for mac, info in by_mac(db, results).items():
                existing = db.device(mac)
                if existing and not existing.get("hostname") and info["hostname"]:
                    db.update_device(mac, hostname=info["hostname"])
        except Exception as exc:
            db.add_event("error", "", f"mDNS/SSDP discovery error: {exc}")
        time.sleep(interval)


def start(db):
    t = threading.Thread(target=background_loop, args=(db,), daemon=True)
    t.start()
    return t

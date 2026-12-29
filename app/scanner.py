"""Discovers devices on the local LAN segment: ARP sweep for presence, then
light enrichment (reverse DNS, mDNS/SSDP names, a handful of common ports)
to help identify.py guess what each device is. Runs only on the subnet(s)
this host is directly attached to - it has no way to reach beyond the LAN."""
import ipaddress
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from scapy.all import ARP, Ether, srp, conf

from identify import identify

COMMON_PORTS = {
    22: "ssh", 23: "telnet", 80: "http", 443: "https", 445: "smb",
    515: "lpd", 548: "afp", 631: "ipp", 3389: "rdp", 8008: "cast",
    8009: "cast", 8080: "http-alt", 9100: "jetdirect", 32400: "plex",
}

# Shared across the background loop and any manually-triggered scan (e.g. the
# dashboard's "Scan now" button), so the two never run an ARP sweep at once
# and the UI can poll whether a scan is in progress right now.
_scan_lock = threading.Lock()
status = {"running": False, "last_started": None, "last_finished": None, "last_error": None}


def run_scan(db, mdns_names=None, dhcp_vendor=None, blocking=False):
    """Starts a scan in a background thread unless one is already running.
    Returns True if a scan was (or already is) in progress."""
    if status["running"]:
        return True
    if blocking:
        _run_locked(db, mdns_names, dhcp_vendor)
        return True
    threading.Thread(target=_run_locked, args=(db, mdns_names, dhcp_vendor), daemon=True).start()
    return True


def _run_locked(db, mdns_names, dhcp_vendor):
    if not _scan_lock.acquire(blocking=False):
        return
    status.update(running=True, last_started=time.time(), last_error=None)
    try:
        scan_once(db, mdns_names=mdns_names, dhcp_vendor=dhcp_vendor)
    except Exception as exc:
        status["last_error"] = str(exc)
        db.add_event("error", "", f"Scan error: {exc}")
    finally:
        status.update(running=False, last_finished=time.time())
        _scan_lock.release()


def local_networks():
    """CIDRs for every IPv4 interface on this host, skipping loopback/docker-internal."""
    nets = []
    try:
        out = subprocess.run(["ip", "-o", "-4", "addr", "show"], capture_output=True, text=True, timeout=5)
        for line in out.stdout.splitlines():
            parts = line.split()
            iface, cidr = parts[1], parts[3]
            if iface == "lo":
                continue
            net = ipaddress.ip_network(cidr, strict=False)
            if net.prefixlen >= 16 and not net.is_loopback:
                nets.append((iface, net))
    except Exception:
        pass
    return nets


def gateway_ip():
    try:
        out = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True, timeout=5)
        line = out.stdout.strip().splitlines()[0]
        return line.split()[2]
    except Exception:
        return None


def arp_sweep(iface, network, timeout=3):
    """Sends an ARP who-has for every host in `network` and collects replies.
    Returns {mac: ip}. This is the same mechanism every LAN device already
    uses just by being on the network; it does not cross into other subnets."""
    conf.verb = 0
    found = {}
    ether = Ether(dst="ff:ff:ff:ff:ff:ff")
    arp = ARP(pdst=str(network))
    try:
        answered, _ = srp(ether / arp, timeout=timeout, iface=iface, inter=0.01)
        for _, rcv in answered:
            found[rcv.hwsrc.lower()] = rcv.psrc
    except PermissionError:
        raise RuntimeError(
            "ARP scanning needs NET_RAW/NET_ADMIN and host networking - "
            "see the docker-compose.yml cap_add / network_mode settings."
        )
    return found


# socket.gethostbyaddr() has no timeout parameter - it calls into the system
# resolver, which can hang for a long time on an unresponsive PTR query (common
# on home routers for private IPs). Bounding it in a worker thread keeps one
# flaky device from stalling the whole scan.
_dns_executor = ThreadPoolExecutor(max_workers=32, thread_name_prefix="dns")


def reverse_dns(ip, timeout=1.5):
    try:
        future = _dns_executor.submit(socket.gethostbyaddr, ip)
        return future.result(timeout=timeout)[0].split(".")[0]
    except Exception:
        return ""


def oui_vendor(mac):
    """Best-effort manufacturer name from the MAC's OUI (vendor) prefix, using
    the manuf database scapy already ships - no extra dependency, no network
    call, and it works for every device (not just ones that happen to send a
    DHCP vendor class or an identifiable hostname)."""
    try:
        vendor = conf.manufdb._get_manuf(mac)
    except Exception:
        return ""
    return "" if vendor.lower() == mac.lower() else vendor


def port_scan(ip, ports=COMMON_PORTS, timeout=0.4):
    open_ports = []
    for port in ports:
        try:
            with socket.create_connection((ip, port), timeout=timeout):
                open_ports.append(port)
        except Exception:
            continue
    return open_ports


def scan_once(db, mdns_names=None, dhcp_vendor=None):
    """One full discovery pass: ARP sweep every attached subnet, then enrich
    and upsert each device row. mdns_names/dhcp_vendor are optional dicts
    (mac -> info) supplied by mdns.py and dhcp_sniff.py for better identification."""
    mdns_names = mdns_names or {}
    dhcp_vendor = dhcp_vendor or {}
    gw = gateway_ip()
    seen_macs = set()

    for iface, net in local_networks():
        try:
            replies = arp_sweep(iface, net)
        except RuntimeError as exc:
            db.add_event("error", "", str(exc))
            continue
        for mac, ip in replies.items():
            seen_macs.add(mac)
            existing = db.device(mac)
            hostname = (
                reverse_dns(ip) or mdns_names.get(mac, {}).get("hostname", "")
                or (existing or {}).get("hostname", "")
            )
            vendor = dhcp_vendor.get(mac, "") or oui_vendor(mac) or (existing or {}).get("vendor", "")
            open_ports = port_scan(ip)
            services = mdns_names.get(mac, {}).get("services", [])
            guess = identify(
                hostname=hostname,
                vendor=vendor,
                services=[*services, *(COMMON_PORTS[p] for p in open_ports)],
                is_gateway=(ip == gw),
            )
            now = time.time()
            fields = {
                "ip": ip, "hostname": hostname,
                "vendor": vendor,
                "ports": __import__("json").dumps(open_ports),
                "services": __import__("json").dumps(services),
                "last_seen": now, **guess,
            }
            if not existing:
                fields["first_seen"] = now
                db.execute(
                    "INSERT INTO devices (mac, online, online_since) VALUES (?,1,?)", (mac, now)
                )
                db.add_event("new_device", mac, f"New device seen: {hostname or ip} ({mac})")
            elif not existing["online"]:
                fields["online"] = 1
                fields["online_since"] = now
                db.add_event("online", mac, f"{existing.get('hostname') or existing.get('ip')} came online")
            db.update_device(mac, **fields)

    # anything not seen this pass, and overdue by its own threshold, goes offline
    now = time.time()
    for d in db.devices():
        if d["mac"] in seen_macs or not d["online"]:
            continue
        grace = d["offline_after"] or 90
        if now - (d["last_seen"] or 0) > grace:
            duration = now - (d["online_since"] or now)
            db.update_device(d["mac"], online=0)
            db.add_event(
                "offline", d["mac"],
                f"The device {d.get('hostname') or d.get('ip')} went offline. "
                f"It has been online since {time.strftime('%d %a, %I:%M %p', time.localtime(d['online_since'] or now))}, "
                f"for a duration of {int(duration // 86400)}d.",
            )
    return seen_macs

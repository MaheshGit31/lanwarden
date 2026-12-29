"""Per-device internet-access blocking for your own home LAN - the same
"pause a device" feature Fing/NetCut/router parental controls offer.

How it works: this host isn't the router, so it can't just firewall traffic
at the gateway. Instead, for each blocked device it keeps telling that one
device (and only that device, via a unicast ARP reply) "I am the gateway",
so its outbound packets arrive here instead of reaching the real router -
and here they're simply dropped. Stopping the spoofing (unblock) lets normal
ARP traffic correct the device's cache again within seconds.

IMPORTANT: Only ever point this at devices on a network you own or have
explicit permission to administer. Intercepting another person's traffic
without authorization is illegal in most places. This tool never attempts
to read, log or modify the dropped packets' contents - it only discards them.
"""
import threading
import time

from scapy.all import ARP, Ether, sendp, conf

from scanner import gateway_ip, local_networks

conf.verb = 0

_lock = threading.Lock()
_active = {}  # mac -> stop_event, one spoof thread per blocked device


def _spoof_loop(target_ip, target_mac, gw_ip, iface, stop_event):
    gw_mac = "aa:aa:aa:aa:aa:aa"  # our fabricated identity for the real gateway's address
    while not stop_event.is_set():
        pkt = Ether(dst=target_mac) / ARP(
            op=2, psrc=gw_ip, hwsrc=gw_mac, pdst=target_ip, hwdst=target_mac
        )
        try:
            sendp(pkt, iface=iface, verbose=0)
        except Exception:
            pass
        stop_event.wait(2)


def block(db, mac):
    device = db.device(mac)
    if not device or not device.get("ip"):
        return False, "Device has no known IP yet - wait for the next scan."
    gw = gateway_ip()
    ifaces = local_networks()
    if not gw or not ifaces:
        return False, "Could not determine this host's gateway/interface."
    iface = ifaces[0][0]

    with _lock:
        if mac in _active:
            return True, "Already blocked."
        stop_event = threading.Event()
        t = threading.Thread(
            target=_spoof_loop,
            args=(device["ip"], mac, gw, iface, stop_event),
            daemon=True,
        )
        _active[mac] = stop_event
        t.start()
    db.update_device(mac, blocked=1)
    db.add_event("blocked", mac, f"Internet access blocked for {device.get('hostname') or device['ip']}")
    return True, "Blocked."


def unblock(db, mac):
    with _lock:
        stop_event = _active.pop(mac, None)
    if stop_event:
        stop_event.set()
    device = db.device(mac) or {}
    db.update_device(mac, blocked=0, blocked_until=None)
    db.add_event("unblocked", mac, f"Internet access restored for {device.get('hostname') or device.get('ip')}")
    return True


def is_blocked(mac):
    return mac in _active


def restore_from_db(db):
    """Called on startup so blocks and schedules already in the DB keep being enforced."""
    for d in db.devices():
        if d.get("blocked"):
            block(db, d["mac"])


def enforce_schedules(db):
    """Call periodically. A device's `schedule` column is a JSON list of
    {"days":[0-6],"start":"HH:MM","end":"HH:MM"} windows during which it
    should be blocked (e.g. bedtime/school-hours rules), independent of any
    manual block/unblock the owner also toggles."""
    import json

    now = time.localtime()
    now_minutes = now.tm_hour * 60 + now.tm_min
    for d in db.devices():
        schedule = d.get("schedule")
        if not schedule:
            continue
        try:
            windows = json.loads(schedule)
        except Exception:
            continue
        should_block = False
        for w in windows:
            if now.tm_wday not in w.get("days", range(7)):
                continue
            start_h, start_m = map(int, w["start"].split(":"))
            end_h, end_m = map(int, w["end"].split(":"))
            start, end = start_h * 60 + start_m, end_h * 60 + end_m
            if start <= now_minutes < end:
                should_block = True
                break
        currently = is_blocked(d["mac"])
        if should_block and not currently:
            block(db, d["mac"])
        elif not should_block and currently and not d.get("manual_block"):
            unblock(db, d["mac"])

# LANWarden

A self-hosted, Docker-native alternative to Fing for your own home network.
Runs on your home server and watches your LAN from there - no cloud account,
no subscription, your data stays on your box.

## What it does

- **Discovery** - ARP-sweeps every subnet your server is directly attached to,
  every 60s (configurable), to find every device on the LAN.
- **Identification** - guesses device type/brand/OS from hostname, DHCP vendor
  string, mDNS/SSDP announcements and open ports (fridge, washer, phone,
  router, TV, camera, speaker, NAS, etc.) - same idea as Fing's recognition,
  fully local, no cloud lookup. You can always correct a guess by hand.
- **Timeline** - a feed of new-device, online/offline and block/unblock
  events, filterable by type, exactly like the "Timeline of My Sweet Home"
  view in Fing.
- **Users** - group devices under a household member.
- **Internet-access blocking** - pause a device's internet access from the
  dashboard, or schedule it (e.g. "kids' tablets off 9pm-7am").
- **Toolbox** - ping, port scan, traceroute, Wake-on-LAN per device.
- **A plain JSON API** (`/api/devices`, `/api/status`) if you want to pull
  this into Home Assistant, Grafana, etc.

## How blocking works (read this before you use it)

This server usually isn't your router, so it can't just firewall traffic at
the gateway. Instead, when you block a device, it keeps telling that one
device "I am your router" (a unicast ARP announcement) so its traffic arrives
here instead of the real gateway - and here it's simply dropped. Unblocking
stops the announcements and the device's ARP cache corrects itself within a
few seconds, same as it does for NetCut, Fing's own blocking feature, or most
router-based parental controls.

**Only ever point this at a network you own or are authorized to administer.**
It never inspects, logs, or stores the content of the traffic it drops - it
only discards packets addressed to a device you've explicitly blocked.

## Requirements

- Docker + Docker Compose on your home server (the server needs to be on the
  same physical/Wi-Fi LAN as the devices you want to see - a VM behind NAT or
  a cloud box won't see your home network).
- `network_mode: host` and `NET_ADMIN`/`NET_RAW` capabilities (already set in
  `docker-compose.yml`) - required for ARP scanning/blocking. There's no way
  around this; a regular Docker bridge network is isolated from your LAN.

## Setup

```powershell
git clone <this repo> lanwarden
cd lanwarden
```

Generate a dashboard password hash (recommended - the app is open on your LAN
otherwise) and put it in `docker-compose.yml`:

```powershell
docker compose run --rm lanwarden python -c "from werkzeug.security import generate_password_hash as g; print(g('your-password-here'))"
```

Paste the output into `LANWARDEN_PASSWORD_HASH` in `docker-compose.yml`, then:

```powershell
docker compose up -d --build
```

Open `http://<your-server-ip>:8420`. The first scan runs within a minute and
devices start appearing on the dashboard as they're found.

## Project layout

```
app/
  main.py      - entry point: background scan loop + web server
  scanner.py   - ARP sweep, reverse DNS, port scan, offline detection
  identify.py  - rule-based device type/brand/OS guessing
  mdns.py      - SSDP/mDNS passive name discovery
  block.py     - ARP-based per-device internet blocking + schedules
  tools.py     - ping/traceroute/port-scan/WOL toolbox
  db.py        - SQLite storage
  web.py       - Flask routes
  templates/   - dashboard, device detail, timeline, users, login
  static/      - CSS
```

## What's different from Fing

- Runs entirely on your own hardware - nothing leaves your network.
- No per-device limits or paid tier for blocking/scheduling.
- Easy to extend: it's a small, readable Flask + SQLite app.
- Device "fingerprinting" is simpler than Fing's proprietary database, so a
  few more devices will show up as "unknown" until you name them yourself -
  that correction is saved and shown next time.

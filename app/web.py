"""Flask dashboard - device list/detail, timeline, block controls, toolbox,
and a tiny JSON API the templates' fetch() calls hit."""
import os
import time

from flask import Flask, jsonify, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import block
import icons
import scanner
import tools
from db import DB

DB_PATH = os.environ.get("LANWARDEN_DB", "/data/lanwarden.db")
APP_PASSWORD_HASH = os.environ.get("LANWARDEN_PASSWORD_HASH", "")

app = Flask(__name__)
app.secret_key = os.environ.get("LANWARDEN_SECRET", os.urandom(24).hex())
app.config["TEMPLATES_AUTO_RELOAD"] = True
db = DB(DB_PATH)


def human_ago(ts):
    if not ts:
        return "never"
    delta = time.time() - ts
    for unit, secs in (("d", 86400), ("h", 3600), ("m", 60)):
        if delta >= secs:
            return f"{int(delta // secs)}{unit} ago"
    return "just now"


app.jinja_env.filters["ago"] = human_ago

ICONS = {
    "router": "radio-tower", "mobile": "smartphone", "tablet": "tablet", "computer": "laptop",
    "server": "server", "tv": "tv", "speaker": "speaker", "printer": "printer",
    "network_camera": "camera", "console": "gamepad", "wearable": "watch",
    "appliance_fridge": "fridge", "appliance_washer": "washer", "appliance_vacuum": "bot",
    "appliance_other": "plug", "smart_home": "bulb", "unknown": "help",
}
# One accent per device family, drawn from the design system's category palette.
CATEGORY_COLORS = {
    "mobile": "#3B82F6", "tablet": "#3B82F6", "wearable": "#D6538F",
    "computer": "#1EA672", "server": "#1EA672",
    "tv": "#D6538F", "speaker": "#D6538F", "console": "#8B5CF6",
    "router": "#8B5CF6", "network_camera": "#E05252",
    "appliance_fridge": "#E07B1A", "appliance_washer": "#E07B1A", "appliance_vacuum": "#E07B1A",
    "appliance_other": "#E07B1A", "printer": "#B8920F", "smart_home": "#0E9BB5",
    "unknown": "#647A91",
}


def device_icon(d):
    return ICONS.get(d.get("type") or d.get("auto_type"), "help")


def device_color(d):
    return CATEGORY_COLORS.get(d.get("type") or d.get("auto_type"), "#647A91")


app.jinja_env.filters["icon"] = device_icon
app.jinja_env.filters["catcolor"] = device_color
app.jinja_env.globals["lucide"] = icons.svg

CATEGORY_ORDER = [
    "router", "mobile", "tablet", "computer", "server", "tv", "speaker", "printer",
    "network_camera", "console", "wearable", "appliance_fridge", "appliance_washer",
    "appliance_vacuum", "appliance_other", "smart_home", "unknown",
]


@app.context_processor
def inject_categories():
    return {
        "categories": [
            {
                "value": c, "label": c.replace("_", " "), "icon": ICONS[c],
                "svg": str(icons.svg(ICONS[c], 20)), "color": CATEGORY_COLORS[c],
            }
            for c in CATEGORY_ORDER
        ]
    }


@app.before_request
def require_auth():
    if not APP_PASSWORD_HASH:
        return  # no password configured -> open on the trusted LAN
    if request.endpoint in ("login", "static"):
        return
    from flask import session
    if not session.get("authed"):
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    from flask import session
    error = None
    if request.method == "POST":
        if check_password_hash(APP_PASSWORD_HASH, request.form.get("password", "")):
            session["authed"] = True
            return redirect(url_for("dashboard"))
        error = "Wrong password."
    return render_template("login.html", error=error)


@app.route("/")
def dashboard():
    devices = sorted(
        db.devices(),
        key=lambda d: (not d["online"], (d.get("hostname") or d.get("ip") or "").lower()),
    )
    users = db.query("SELECT * FROM users")
    counts = {
        "total": len(devices),
        "online": sum(1 for d in devices if d["online"]),
        "blocked": sum(1 for d in devices if d["blocked"]),
        "new_today": sum(1 for d in devices if d.get("first_seen", 0) > time.time() - 86400),
    }
    return render_template("dashboard.html", devices=devices, users=users, counts=counts)


@app.route("/device/<mac>")
def device_detail(mac):
    d = db.device(mac)
    if not d:
        return "Not found", 404
    events = db.query("SELECT * FROM events WHERE mac=? ORDER BY ts DESC LIMIT 100", (mac,))
    users = db.query("SELECT * FROM users")
    return render_template("device.html", d=d, events=events, users=users)


@app.route("/device/<mac>/update", methods=["POST"])
def device_update(mac):
    allowed = {"name", "type", "brand", "model", "notes"}
    fields = {k: v for k, v in request.form.items() if k in allowed}
    user_id = request.form.get("user_id")
    if user_id is not None:
        fields["user_id"] = int(user_id) if user_id else None
    if "notify" in request.form:
        fields["notify"] = 1 if request.form.get("notify") == "on" else 0
    if "offline_after" in request.form:
        fields["offline_after"] = int(request.form.get("offline_after") or 90)
    fields["confirmed"] = 1
    db.update_device(mac, **fields)
    return redirect(url_for("device_detail", mac=mac))


@app.route("/device/<mac>/block", methods=["POST"])
def device_block(mac):
    ok, msg = block.block(db, mac)
    return jsonify({"ok": ok, "message": msg, "blocked": True})


@app.route("/device/<mac>/unblock", methods=["POST"])
def device_unblock(mac):
    block.unblock(db, mac)
    return jsonify({"ok": True, "blocked": False})


@app.route("/device/<mac>/schedule", methods=["POST"])
def device_schedule(mac):
    import json
    db.update_device(mac, schedule=json.dumps(request.get_json(silent=True) or []))
    return jsonify({"ok": True})


@app.route("/device/<mac>/tool/<name>", methods=["POST"])
def device_tool(mac, name):
    d = db.device(mac)
    if not d:
        return jsonify({"ok": False, "message": "not found"}), 404
    if name == "ping":
        return jsonify(tools.ping(d["ip"]))
    if name == "traceroute":
        return jsonify({"output": tools.traceroute(d["ip"])})
    if name == "scan":
        return jsonify({"ports": tools.deep_port_scan(d["ip"])})
    if name == "wake":
        tools.wake_on_lan(mac)
        return jsonify({"ok": True})
    return jsonify({"ok": False, "message": "unknown tool"}), 400


@app.route("/timeline")
def timeline():
    event_type = request.args.get("type")
    q = "SELECT events.*, devices.hostname, devices.ip FROM events LEFT JOIN devices ON devices.mac=events.mac"
    args = ()
    if event_type:
        q += " WHERE events.type=?"
        args = (event_type,)
    q += " ORDER BY ts DESC LIMIT 300"
    events = db.query(q, args)
    types = sorted({e["type"] for e in db.query("SELECT DISTINCT type FROM events")})
    return render_template("timeline.html", events=events, types=types, active_type=event_type)


@app.route("/users", methods=["GET", "POST"])
def users():
    if request.method == "POST":
        db.execute("INSERT INTO users (name) VALUES (?)", (request.form["name"],))
        return redirect(url_for("users"))
    all_users = db.query("SELECT * FROM users")
    devices = db.devices()
    for u in all_users:
        u["devices"] = [d for d in devices if d.get("user_id") == u["id"]]
    return render_template("users.html", users=all_users)


@app.route("/api/devices")
def api_devices():
    return jsonify(db.devices())


@app.route("/api/status")
def api_status():
    return jsonify({"ok": True, "time": time.time()})


@app.route("/scan/run", methods=["POST"])
def scan_run():
    scanner.run_scan(db)
    return jsonify({"ok": True, **scanner.status})


@app.route("/scan/status")
def scan_status():
    return jsonify(scanner.status)


@app.route("/device/<mac>/confirm", methods=["POST"])
def device_confirm(mac):
    db.update_device(mac, confirmed=1)
    return jsonify({"ok": True})


def create_app():
    block.restore_from_db(db)
    return app

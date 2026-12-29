"""Entry point: runs the background scan/enforce loop in a thread, serves
the dashboard with a production WSGI server (waitress - pure Python, no
compiled deps, works the same on every Docker base image)."""
import os
import threading
import time

import block
import mdns
from scanner import run_scan
from web import create_app, db

SCAN_INTERVAL = int(os.environ.get("LANWARDEN_SCAN_INTERVAL", "60"))


def background_loop():
    mdns.start(db)
    while True:
        try:
            run_scan(db, blocking=True)
            block.enforce_schedules(db)
        except Exception as exc:
            db.add_event("error", "", f"Scan loop error: {exc}")
        time.sleep(SCAN_INTERVAL)


def main():
    app = create_app()
    threading.Thread(target=background_loop, daemon=True).start()
    from waitress import serve
    serve(app, host="0.0.0.0", port=int(os.environ.get("LANWARDEN_PORT", "8420")))


if __name__ == "__main__":
    main()

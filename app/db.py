"""SQLite storage. One connection, guarded by a lock, shared by all threads."""
import json
import sqlite3
import threading
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
  mac TEXT PRIMARY KEY,
  ip TEXT, hostname TEXT DEFAULT '', vendor TEXT DEFAULT '',
  auto_type TEXT DEFAULT 'unknown', auto_brand TEXT DEFAULT '',
  auto_model TEXT DEFAULT '', auto_os TEXT DEFAULT '',
  services TEXT DEFAULT '[]', ports TEXT DEFAULT '[]',
  name TEXT DEFAULT '', type TEXT DEFAULT '', brand TEXT DEFAULT '',
  model TEXT DEFAULT '', notes TEXT DEFAULT '',
  user_id INTEGER, confirmed INTEGER DEFAULT 0, notify INTEGER DEFAULT 0,
  offline_after INTEGER DEFAULT 0,
  online INTEGER DEFAULT 0, online_since REAL, last_seen REAL, first_seen REAL,
  blocked INTEGER DEFAULT 0, blocked_until REAL, schedule TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
  blocked INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, type TEXT, mac TEXT,
  text TEXT
);
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
"""


class DB:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.con = sqlite3.connect(path, check_same_thread=False)
        self.con.row_factory = sqlite3.Row
        with self.lock:
            self.con.executescript(SCHEMA)

    def query(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.con.execute(sql, args)]

    def execute(self, sql, args=()):
        with self.lock, self.con:
            return self.con.execute(sql, args).lastrowid

    def device(self, mac):
        rows = self.query("SELECT * FROM devices WHERE mac=?", (mac,))
        return rows[0] if rows else None

    def devices(self):
        return self.query("SELECT * FROM devices")

    def update_device(self, mac, **fields):
        if not fields:
            return
        # Column names come from our own code, never from request bodies.
        cols = ", ".join(f"{k}=?" for k in fields)
        self.execute(f"UPDATE devices SET {cols} WHERE mac=?", (*fields.values(), mac))

    def add_event(self, type_, mac, text):
        self.execute(
            "INSERT INTO events (ts, type, mac, text) VALUES (?,?,?,?)",
            (time.time(), type_, mac, text),
        )

    def setting(self, key, default=None):
        rows = self.query("SELECT value FROM settings WHERE key=?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def set_setting(self, key, value):
        self.execute(
            "INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value)),
        )

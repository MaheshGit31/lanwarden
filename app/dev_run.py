"""Local (non-Docker) dev launcher: points the DB at a writable local path
since /data (the container's volume mount) doesn't exist outside Docker."""
import os

os.environ.setdefault("LANWARDEN_DB", os.path.join(os.path.dirname(__file__), "dev.db"))
os.environ.setdefault("LANWARDEN_PORT", "8420")

import main  # noqa: E402

main.main()

"""Refresh OpenSky OAuth2 credentials from credentials.json into the project .env.

Reads ``credentials.json`` (expected shape: ``{"clientId": "...", "clientSecret": "..."}``),
upserts ``OPENSKY_CLIENT_ID`` / ``OPENSKY_CLIENT_SECRET`` lines into ``.env``, and never
prints the values. Both files are gitignored.

    python scripts/sync_credentials.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREDENTIALS = ROOT / "credentials.json"
ENV_FILE = ROOT / ".env"


def _upsert(lines: list[str], key: str, value: str) -> list[str]:
    found = False
    out = []
    for ln in lines:
        if ln.lstrip().startswith(f"{key}="):
            out.append(f"{key}={value}\n")
            found = True
        else:
            out.append(ln if ln.endswith("\n") else ln + "\n")
    if not found:
        out.append(f"{key}={value}\n")
    return out


def main() -> int:
    if not CREDENTIALS.exists():
        print(f"credentials.json not found at {CREDENTIALS}", file=sys.stderr)
        return 1
    data = json.loads(CREDENTIALS.read_text(encoding="utf-8"))
    cid = data.get("clientId") or data.get("client_id") or data.get("username") or ""
    csec = data.get("clientSecret") or data.get("client_secret") or data.get("password") or ""
    if not cid or not csec:
        print("credentials.json missing clientId/clientSecret", file=sys.stderr)
        return 2

    lines = ENV_FILE.read_text(encoding="utf-8").splitlines(keepends=True) if ENV_FILE.exists() else []
    lines = _upsert(lines, "OPENSKY_CLIENT_ID", cid)
    lines = _upsert(lines, "OPENSKY_CLIENT_SECRET", csec)
    ENV_FILE.write_text("".join(lines), encoding="utf-8")

    try:
        os.chmod(ENV_FILE, 0o600)
    except (OSError, NotImplementedError):
        pass

    print(f"updated {ENV_FILE.name}: OPENSKY_CLIENT_ID (len={len(cid)}) "
          f"OPENSKY_CLIENT_SECRET (len={len(csec)})")
    print("Restart the ingestion service to pick up the new credentials:")
    print("  docker compose up -d --force-recreate ingestion")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

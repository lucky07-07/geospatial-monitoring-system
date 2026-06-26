"""Capture mode-by-mode dashboard screenshots into docs/assets/screenshots/.

Drives a headless Chrome via the DevTools Protocol — no browser automation
framework needed beyond the stdlib + the `websockets` package. Reusable: run
again any time you want to refresh the documentation screenshots.

    python scripts/capture_screenshots.py [--url http://localhost:3000]
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "assets" / "screenshots"
CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]

# Mode label -> { hotkey, scroll, dwell_s, basename }
SHOTS = [
    {"name": "space-mode",           "hotkey": "1", "scroll": 0,    "dwell": 9.0},
    {"name": "air-mode",             "hotkey": "2", "scroll": 0,    "dwell": 10.0},
    {"name": "weather-mode",         "hotkey": "3", "scroll": 0,    "dwell": 9.0},
    {"name": "analytics-top",        "hotkey": "4", "scroll": 0,    "dwell": 9.0},
    {"name": "analytics-heatmap",    "hotkey": None, "scroll": 700, "dwell": 2.0},
    {"name": "analytics-anomaly",    "hotkey": None, "scroll": 1450, "dwell": 2.0},
    {"name": "analytics-timeline",   "hotkey": None, "scroll": 2300, "dwell": 2.0},
]


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if os.path.exists(c):
            return c
    raise SystemExit("No Chrome/Edge binary found; install Chrome or set CHROME env.")


async def cdp(ws, method, params=None, _id=[0]):  # noqa: B006
    _id[0] += 1
    msg = {"id": _id[0], "method": method}
    if params:
        msg["params"] = params
    await ws.send(json.dumps(msg))
    while True:
        raw = await ws.recv()
        m = json.loads(raw)
        if m.get("id") == _id[0]:
            return m.get("result") or {}


async def dispatch_key(ws, key: str) -> None:
    # `key` is the character — feed it as a `char` event so React picks it up.
    for ev_type in ("keyDown", "char", "keyUp"):
        params = {"type": ev_type, "key": key, "text": key, "unmodifiedText": key}
        if ev_type == "char":
            params["text"] = key
        await cdp(ws, "Input.dispatchKeyEvent", params)


async def screenshot(ws, path: Path) -> None:
    result = await cdp(ws, "Page.captureScreenshot", {"format": "png"})
    data = result.get("data")
    if not data:
        raise RuntimeError("captureScreenshot returned no data")
    path.write_bytes(base64.b64decode(data))


async def drive(url: str) -> int:
    import websockets

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    chrome = os.environ.get("CHROME") or find_chrome()
    tmp = tempfile.mkdtemp(prefix="geo-chrome-")
    port = 9222
    args = [
        chrome,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        f"--user-data-dir={tmp}",
        f"--remote-debugging-port={port}",
        "--window-size=1600,1000",
        "--hide-scrollbars",
        "about:blank",
    ]
    print(f"launching: {' '.join(args[:3])} ...", flush=True)
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        # wait for the debugger to come up
        debugger_url = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
                    info = json.loads(r.read())
                    debugger_url = info["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.25)
        if not debugger_url:
            raise SystemExit("Chrome debugger never became ready")

        # browser-level CDP — open a new page
        async with websockets.connect(debugger_url, max_size=None) as br:
            tgt = await cdp(br, "Target.createTarget", {"url": "about:blank"})
            target_id = tgt["targetId"]
        page_ws = f"ws://127.0.0.1:{port}/devtools/page/{target_id}"

        async with websockets.connect(page_ws, max_size=None) as ws:
            await cdp(ws, "Page.enable")
            await cdp(ws, "Runtime.enable")
            await cdp(ws, "Emulation.setDeviceMetricsOverride", {
                "width": 1600, "height": 1000, "deviceScaleFactor": 1, "mobile": False,
            })
            print(f"navigating to {url}", flush=True)
            await cdp(ws, "Page.navigate", {"url": url})
            # initial load + WS prime
            await asyncio.sleep(12)

            for shot in SHOTS:
                if shot["hotkey"]:
                    await dispatch_key(ws, shot["hotkey"])
                if shot["scroll"]:
                    await cdp(ws, "Runtime.evaluate", {
                        "expression": (
                            f"(()=>{{const el=document.querySelector('.mode-fade')||"
                            f"document.scrollingElement;el.scrollTop={shot['scroll']};return el.scrollTop}})()"
                        ),
                    })
                await asyncio.sleep(shot["dwell"])
                out = OUT_DIR / f"{shot['name']}.png"
                await screenshot(ws, out)
                size_kb = out.stat().st_size // 1024
                print(f"  saved {out.name} ({size_kb} KB)", flush=True)
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:3000")
    args = ap.parse_args()
    try:
        import websockets  # noqa: F401
    except ImportError:
        print("`pip install websockets` first", file=sys.stderr)
        return 3
    return asyncio.run(drive(args.url))


if __name__ == "__main__":
    raise SystemExit(main())

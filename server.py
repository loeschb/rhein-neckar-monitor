#!/usr/bin/env python3
"""
Schlanker Mini-Proxy & Webserver für den Rhein-Neckar Monitor.
Keine externen Pakete nötig (nur Python Standardbibliothek).
Umgeht Browser-CORS-Sperren (z. B. für NINA/MoWaS & Live-Flugzeuge)
und cacht Antworten kurzzeitig gegen Rate-Limits.
"""

from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import urllib.request
import urllib.error
import json
import os
import time
import threading

PORT = int(os.environ.get("PORT", "8080"))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CACHE = {}
CACHE_LOCK = threading.Lock()

NINA_REGIONS = [
    {"name": "Worms", "ars": "073190000000"},
    {"name": "Mannheim", "ars": "082220000000"},
    {"name": "Karlsruhe", "ars": "082120000000"},
]


def fetch_json(url: str, timeout: int = 8):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "RheinNeckarMonitor/1.0 (https://github.com)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def cached_fetch(key: str, ttl_sec: int, loader):
    now = time.time()
    with CACHE_LOCK:
        entry = CACHE.get(key)
        if entry and (now - entry["ts"]) < ttl_sec:
            return entry["data"], True

    data = loader()
    with CACHE_LOCK:
        CACHE[key] = {"ts": now, "data": data}
    return data, False


def load_nina():
    combined = []
    for region in NINA_REGIONS:
        url = f"https://warnung.bund.de/api31/dashboard/{region['ars']}.json"
        items = fetch_json(url, timeout=7)
        if isinstance(items, list):
            for item in items:
                item["_region"] = region["name"]
                combined.append(item)
    return {"warnings": combined}


def load_flights():
    try:
        data = fetch_json("https://api.adsb.lol/v2/point/49.6328/8.3592/50", timeout=7)
        ac = [a for a in (data.get("ac") or []) if a.get("flight") or a.get("r")]
        return {"source": "adsb.lol", "count": len(ac), "aircraft": ac[:10]}
    except Exception:
        os_data = fetch_json(
            "https://opensky-network.org/api/states/all?lamin=49.0&lomin=7.6&lamax=50.2&lomax=9.1",
            timeout=8,
        )
        states = [s for s in (os_data.get("states") or []) if s and len(s) > 9 and str(s[1] or "").strip()]
        ac = [
            {
                "flight": str(s[1]).strip(),
                "t": s[2] or "",
                "alt_baro": round(s[7] * 3.28084) if s[7] is not None else None,
                "gs": round(s[9] * 1.94384) if s[9] is not None else None,
            }
            for s in states[:10]
        ]
        return {"source": "OpenSky", "count": len(states), "aircraft": ac}


def load_autobahn(road: str):
    allowed = {"A61", "A65", "A6", "A5", "A67", "A650", "A656"}
    clean_road = road.upper() if road.upper() in allowed else "A61"
    warnings = fetch_json(f"https://verkehr.autobahn.de/o/autobahn/{clean_road}/services/warning", timeout=7)
    closures = fetch_json(f"https://verkehr.autobahn.de/o/autobahn/{clean_road}/services/closure", timeout=7)
    return {
        "road": clean_road,
        "warning": warnings.get("warning", []),
        "closure": closures.get("closure", []),
    }


class MonitorHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            return self.send_json({"ok": True, "service": "rhein-neckar-monitor-proxy"})

        if path == "/api/nina":
            try:
                data, from_cache = cached_fetch("nina", 60, load_nina)
                return self.send_json({**data, "cached": from_cache})
            except Exception as exc:
                return self.send_json({"error": str(exc)}, status=502)

        if path == "/api/flights":
            try:
                data, from_cache = cached_fetch("flights", 20, load_flights)
                return self.send_json({**data, "cached": from_cache})
            except Exception as exc:
                return self.send_json({"error": str(exc)}, status=502)

        if path == "/api/autobahn":
            qs = parse_qs(parsed.query)
            road = (qs.get("road") or ["A61"])[0]
            try:
                data, from_cache = cached_fetch(f"ab:{road}", 60, lambda: load_autobahn(road))
                return self.send_json({**data, "cached": from_cache})
            except Exception as exc:
                return self.send_json({"error": str(exc)}, status=502)

        if path == "/":
            self.path = "/index.html"

        return super().do_GET()


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), MonitorHandler)
    print(f"Rhein-Neckar Monitor Mini-Proxy läuft auf http://0.0.0.0:{PORT}")
    server.serve_forever()

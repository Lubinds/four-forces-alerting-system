"""FourForces Watch web app: one page (fourforces/web/) over the same brief() and board() as the CLI.

    uv run fourforces/app.py                      # http://127.0.0.1:8000, Ctrl+C stops it
    uv run fourforces/app.py --port 8001          # another port
    open "http://127.0.0.1:8000/?demo=1"          # the 60-second demo, in one window

Standard library only (no web framework). Progress is streamed with Server-Sent Events:
`step` events while Tavily searches and Claude writes, then one `result` (or `error`) event.
Binds to 127.0.0.1: it is a local demo server, not a public deployment.
"""

from __future__ import annotations

import argparse
import json
import logging
import queue
import sys
import threading
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

if __package__:
    from . import brief as ff, keys
    from .beach_site_feed import BeachSiteFeed
    from .noaa_water_feed import NoaaWaterFeed
    from .tide_gauge_feed import TideGaugeFeed
    from .noaa_prediction_feed import NoaaPredictionFeed
    from .usgs_water_feed import UsgsWaterFeed
    from .firms_feed import FirmsFeed
    from .boil_water_places import add_boil_water_places
    from .counties import COUNTY_BOUNDS, DEFAULT_COUNTY, load_county
    from .fema_zones import firm_panels, flood_zones, map_point, viewport
    from .flood_risk_overview import FloodRiskOverview
    from .flood_warning_feed import FloodWarningFeed
    from .road_closure_feed import RoadClosureFeed
    from .storm_report_feed import StormReportFeed
    from .storm_report_locations import locate_county
else:  # uv run fourforces/app.py
    import brief as ff
    import keys
    from beach_site_feed import BeachSiteFeed
    from noaa_water_feed import NoaaWaterFeed
    from tide_gauge_feed import TideGaugeFeed
    from noaa_prediction_feed import NoaaPredictionFeed
    from usgs_water_feed import UsgsWaterFeed
    from firms_feed import FirmsFeed
    from boil_water_places import add_boil_water_places
    from counties import COUNTY_BOUNDS, DEFAULT_COUNTY, load_county
    from fema_zones import firm_panels, flood_zones, map_point, viewport
    from flood_risk_overview import FloodRiskOverview
    from flood_warning_feed import FloodWarningFeed
    from road_closure_feed import RoadClosureFeed
    from storm_report_feed import StormReportFeed
    from storm_report_locations import locate_county

WEB = Path(__file__).with_name("web")
STATIC = {  # Only these files are served.
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/county-layers.mjs": ("county-layers.mjs", "text/javascript; charset=utf-8"),
    "/water-layer.mjs": ("water-layer.mjs", "text/javascript; charset=utf-8"),
    "/fema-map.mjs": ("fema-map.mjs", "text/javascript; charset=utf-8"),
    "/fema-legend.mjs": ("fema-legend.mjs", "text/javascript; charset=utf-8"),
    "/street-reports.mjs": ("street-reports.mjs", "text/javascript; charset=utf-8"),
    "/beach-sites.mjs": ("beach-sites.mjs", "text/javascript; charset=utf-8"),
    "/noaa-water.mjs": ("noaa-water.mjs", "text/javascript; charset=utf-8"),
    "/firms-fire.mjs": ("firms-fire.mjs", "text/javascript; charset=utf-8"),
    "/usgs-water.mjs": ("usgs-water.mjs", "text/javascript; charset=utf-8"),
    "/boil-water.mjs": ("boil-water.mjs", "text/javascript; charset=utf-8"),
    "/area-readings.mjs": ("area-readings.mjs", "text/javascript; charset=utf-8"),
    "/area-summary.mjs": ("area-summary.mjs", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/vendor/leaflet.js": ("vendor/leaflet/leaflet.js", "text/javascript; charset=utf-8"),
    "/vendor/leaflet.css": ("vendor/leaflet/leaflet.css", "text/css; charset=utf-8"),
}
MAP_TILES = "https://tile.openstreetmap.org"  # Map tiles are images only; all code is served from here.
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    f"connect-src 'self'; img-src 'self' data: {MAP_TILES}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}

CITIES = {county: load_county(county) for county in COUNTY_BOUNDS}
CITY = CITIES[DEFAULT_COUNTY]
CACHE = ff.FileCache()
FLOOD_WARNINGS = FloodWarningFeed(lambda: ff.fetch_county_flood_alerts(CITY))
BROWARD_WARNINGS = FloodWarningFeed(lambda: ff.fetch_county_flood_alerts(CITIES["broward"]))
STORM_REPORTS = StormReportFeed()
ROAD_CLOSURES = RoadClosureFeed()
BEACH_SITES = BeachSiteFeed()  # Florida Healthy Beaches sampling sites, without results.
NOAA_WATER = NoaaWaterFeed()
TIDE_GAUGES = TideGaugeFeed()
NOAA_TIDES = NoaaPredictionFeed()
USGS_WATER = UsgsWaterFeed()
FIRMS = FirmsFeed()
FLOOD_RISK = FloodRiskOverview()  # Default high-risk zones for the county-wide view.


def map_areas(city: dict) -> list[dict]:
    return [{key: item[key] for key in ("id", "name", "lat", "lon")} for item in city["neighborhoods"]]


def config() -> dict:
    """Everything the page needs to build its menus. Key presence only, never key values."""
    return {
        "county": CITY["county"]["name"],
        "areas": map_areas(CITY),
        "counties": {key: {"name": city["county"]["name"], "areas": map_areas(city), "bounds": COUNTY_BOUNDS[key]}
                     for key, city in CITIES.items()},
        "topics": [{"id": t, "labels": ff.TOPIC_LABELS[t], "forces": cfg["forces"]} for t, cfg in CITY["topics"].items()],
        "forces": list(ff.FORCES),
        "symbols": ff.FORCE_SYMBOLS,
        "labels": ff.HTML_LABELS,
        "notice": {lang: ff.TEMPLATES[lang]["label"] for lang in ff.LANGUAGES},
        "keys": keys.status(),
    }


def searched_hosts(city: dict, topic: str, area: str | None, lang: str) -> list[str]:
    """The approved hosts Tavily is restricted to, shown on the page while it searches."""
    scope = ff.resolve_scope(city, topic, area, lang)
    domains = ff.allowed_domains(city, topic, scope)
    hosts = ff.search_hosts(domains["official"] + domains["media"])
    return hosts + (["api.weather.gov"] if city["topics"][topic].get("nws_events") else [])


def county_id(query: dict) -> str:
    county = query.get("county", DEFAULT_COUNTY)
    if county not in CITIES:
        raise ValueError("Unknown county")
    return county


class Handler(BaseHTTPRequestHandler):
    server_version = "FourForcesWatch"

    def log_message(self, fmt, *args):  # Quiet: one line per API call only.
        # Malformed requests are logged before `path` exists (Python answers them with 400 by itself).
        path = getattr(self, "path", "") or ""
        if path.startswith("/api/"):
            sys.stderr.write(f"{self.command} {urlsplit(path).path}\n")

    def send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for name, value in HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlsplit(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
        if url.path in STATIC:
            name, content_type = STATIC[url.path]
            self.send(200, (WEB / name).read_bytes(), content_type)
        elif url.path == "/brief.css":  # The same styles as the static HTML reports.
            self.send(200, ff.HTML_CSS.encode(), "text/css; charset=utf-8")
        elif url.path == "/api/config":
            self.send(200, json.dumps(config(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/flood-warnings":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            warnings = (BROWARD_WARNINGS if county == "broward" else FLOOD_WARNINGS).get()
            status = 503 if warnings["status"] == "unavailable" else 200
            self.send(status, json.dumps(warnings, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/flood-risk-overview":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            overview = FLOOD_RISK.get(county)
            status = 503 if overview["status"] == "unavailable" else 200
            self.send(status, json.dumps(overview, separators=(",", ":")).encode(), "application/json; charset=utf-8")
        elif url.path in ("/api/flood-zones", "/api/flood-panels"):
            self.serve_fema(query, panels=url.path == "/api/flood-panels")
        elif url.path == "/api/storm-reports":
            try:
                county = county_id(query) if "county" in query else None
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            reports = STORM_REPORTS.get()
            if county is not None:
                reports = {**reports, **locate_county(reports["reports"], county), "county": county}
            status = 503 if reports["status"] == "unavailable" else 200
            self.send(status, json.dumps(reports, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/tide-gauges":
            # Every gauge at once: a place near the county line may be closest to the other county's.
            # Its fixed list still answers during an outage, so the page can say "no recent reading".
            self.send(200, json.dumps(TIDE_GAUGES.get()).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/firms":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            self.send(200, json.dumps(FIRMS.get(county)).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/usgs-water":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            self.send(200, json.dumps(USGS_WATER.get(county)).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/noaa-tides":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            self.send(200, json.dumps(NOAA_TIDES.get(county)).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/noaa-water":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            # The verified station directory remains useful even when live data is unavailable.
            self.send(200, json.dumps(NOAA_WATER.get(county)).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/beach-sites":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            sites = BEACH_SITES.get(county)
            status = 503 if sites["status"] == "unavailable" else 200
            self.send(status, json.dumps(sites, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/road-closures":
            try:
                county = county_id(query)
            except ValueError as exc:
                self.send(400, str(exc).encode(), "text/plain; charset=utf-8")
                return
            # Closures are matched against the county's street reports, but a report
            # outage only empties statusByReport: it never changes closure status.
            try:
                feed = STORM_REPORTS.get()
                reports = locate_county(feed["reports"], county)["reports"] if feed["status"] != "unavailable" else []
            except Exception:  # noqa: BLE001  A report failure must not fail the closure answer.
                reports = []
            closures = ROAD_CLOSURES.get(county, reports)
            status = 503 if closures["status"] == "unavailable" else 200
            self.send(status, json.dumps(closures, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        elif url.path == "/api/brief":
            self.stream(lambda emit: self.run_brief(query, emit))
        elif url.path == "/api/board":
            self.stream(lambda emit: self.run_board(query, emit))
        else:
            self.send(404, b"Not found", "text/plain; charset=utf-8")

    def serve_fema(self, query: dict, *, panels: bool) -> None:
        key = "panels" if panels else "features"
        try:
            county = county_id(query)
            location = map_point(query.get("point", "")) if panels else viewport(query.get("bbox", ""))
        except ValueError:
            status, data = 400, {"status": "invalid", key: []}
        else:
            try:
                data = firm_panels(county, location) if panels else flood_zones(county, location)
                status = 200
            except (OSError, HTTPException, ValueError):
                status, data = 503, {"status": "unavailable", key: []}
        self.send(status, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    @staticmethod
    def params(query: dict) -> tuple[str | None, str]:
        return query.get("area") or None, query.get("lang", "en")

    def run_brief(self, query: dict, emit) -> dict:
        topic = query.get("topic", "")
        area, lang = self.params(query)
        city = CITIES[county_id(query)]
        hosts = searched_hosts(city, topic, area, lang)  # Also validates topic, area and language.
        fresh = query.get("fresh") == "1"  # The demo always searches live.
        data = ff.brief(
            topic, area, lang, city=city, cache=None if fresh else CACHE,
            with_claude=bool(keys.anthropic()),
            on_step=lambda name: emit("step", {"step": name, "hosts": hosts if name == "search" else []}),
        )
        parts = [p for p in ff.brief_parts(data) if 'class="label"' not in p]  # The page header shows it once.
        return {"data": add_boil_water_places(data, city), "html": "\n".join(parts)}

    def run_board(self, query: dict, emit) -> dict:
        area, lang = self.params(query)
        city = CITIES[county_id(query)]
        force = query.get("force")
        if not force:
            raise ValueError("Choose an element for the board.")
        if force not in ff.FORCES:
            raise ValueError(f"Unknown element '{force}'.")
        # Restrict the search itself, including secondary elements, without mutating CITY.
        topics = {t: cfg for t, cfg in city["topics"].items() if force in cfg["forces"]}
        selected_topic = query.get("topic")
        if selected_topic:
            if selected_topic not in topics:
                raise ValueError("Topic does not belong to the selected element.")
            topics = {selected_topic: topics[selected_topic]}
        total = len(topics)
        done = []

        def finished(topic: str, data: dict) -> None:
            done.append(topic)
            emit("topic", {"topic": topic, "state": data["search_state"], "done": len(done), "total": total})

        b = ff.board(
            area, lang, city={**city, "topics": topics}, cache=CACHE, on_topic=finished,
            with_claude=bool(keys.anthropic()),
        )
        parts = [p for p in ff.board_parts(b, selected_force=force) if 'class="label"' not in p]
        return {"data": add_boil_water_places(b, city), "html": "\n".join(parts)}

    def stream(self, work) -> None:
        """Run `work(emit)` in a thread and forward its events to the browser as they happen."""
        events: queue.Queue = queue.Queue()

        def emit(kind: str, payload) -> None:
            events.put((kind, payload))

        def run() -> None:
            try:
                if not keys.tavily():
                    raise RuntimeError("Missing TAVILY_API_KEY in .env.")
                emit("result", work(emit))
            except ValueError as exc:  # Unknown topic, area or language.
                emit("error", {"message": str(exc)})
            except Exception as exc:
                emit("error", {"message": ff.explain(exc) or str(exc) or type(exc).__name__})
            events.put(None)

        threading.Thread(target=run, daemon=True).start()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        for name, value in HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        try:
            while (item := events.get()) is not None:
                kind, payload = item
                self.wfile.write(f"event: {kind}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode())
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass  # The page was closed or reloaded; the work finishes in the background (and fills the cache).


def main() -> None:
    keys.load()
    logging.getLogger("anthropic.lib.credentials._auth").setLevel(logging.ERROR)
    parser = argparse.ArgumentParser(description="FourForces Watch web app (local).")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if not keys.tavily():
        print("Set TAVILY_API_KEY in .env to enable live searches.", file=sys.stderr)
    elif not keys.anthropic():
        print("Tavily search enabled. Results will show sources without Claude summaries.", file=sys.stderr)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    FLOOD_RISK.warm()  # Builds the flood-risk overview in the background when it is missing or a week old.
    print(f"FourForces Watch: http://127.0.0.1:{args.port}   (demo: http://127.0.0.1:{args.port}/?demo=1)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()

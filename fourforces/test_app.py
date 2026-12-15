"""Offline tests for the web app (fourforces/app.py): static files, config, and the event streams."""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

import pytest

import app
import brief as ff


def get(url: str) -> tuple[int, dict, str]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, dict(r.headers), r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode()


def events(body: str) -> list[tuple[str, dict]]:
    out = []
    for block in body.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        out.append((lines["event"], json.loads(lines["data"])))
    return out


def test_only_whitelisted_files_are_served_with_security_headers(server):
    status, headers, body = get(server + "/")
    assert status == 200 and "FourForces Watch" in body
    assert "script-src 'self'" in headers["Content-Security-Policy"] and headers["X-Content-Type-Options"] == "nosniff"
    for path in ("/app.py", "/../.env", "/.env", "/web/app.js", "/brief.py"):
        assert get(server + path)[0] == 404


def test_config_reports_key_presence_never_key_values(server):
    status, _, body = get(server + "/api/config")
    data = json.loads(body)
    assert status == 200 and data["keys"] == {"tavily": True, "anthropic": True}
    assert "secret-value" not in body
    assert {a["id"] for a in data["areas"]} >= {"doral", "hialeah"} and len(data["topics"]) == len(ff.TOPIC_LABELS)
    assert set(data["counties"]) == {"miami-dade", "broward"}


def test_broward_county_brief_and_invalid_area_scope(server, web_clients):
    response = events(get(server + "/api/brief?county=broward&topic=storms&lang=en")[2])
    assert response[-1][0] == "result" and response[-1][1]["data"]["scope"] == "Broward County"
    assert "Broward County" in web_clients[0].calls[0]["query"]
    response = events(get(server + "/api/brief?county=broward&area=doral&topic=storms")[2])
    assert response[0][0] == "error" and "Unknown area" in response[0][1]["message"]
    assert len(web_clients[0].calls) == 1
    assert get(server + "/api/flood-warnings?county=unknown")[0] == 400


@pytest.mark.parametrize("county", ["unknown", ""])
def test_a13_invalid_api_county_prevents_provider_calls(server, county, web_clients, no_live_nws):
    for endpoint in ("brief", "board"):
        response = events(get(f"{server}/api/{endpoint}?county={county}&topic=storms")[2])
        assert response == [("error", {"message": "Unknown county"})]
    assert get(f"{server}/api/flood-warnings?county={county}")[0] == 400
    assert all(not client.calls for client in web_clients) and not no_live_nws


@pytest.mark.parametrize(("failed", "working"), [("miami-dade", "broward"), ("broward", "miami-dade")])
def test_a13_warning_provider_failure_stays_in_county(server, failed, working, monkeypatch, web_clients):
    def unavailable():
        raise TimeoutError("NWS unavailable")

    feed = "FLOOD_WARNINGS" if failed == "miami-dade" else "BROWARD_WARNINGS"
    monkeypatch.setattr(app, feed, app.FloodWarningFeed(unavailable))
    assert get(f"{server}/api/flood-warnings?county={failed}")[0] == 503
    status, _, body = get(f"{server}/api/flood-warnings?county={working}")
    assert status == 200 and json.loads(body)["status"] == "ok"
    assert all(not client.calls for client in web_clients)


def test_broward_configuration_has_31_unique_municipalities(server):
    config = json.loads(get(server + "/api/config")[2])
    points = config["counties"]["broward"]["areas"]
    assert len(points) == len({p["id"] for p in points}) == len({(p["lat"], p["lon"]) for p in points}) == 31
    assert {p["id"] for p in points} >= {"fort_lauderdale", "lazy_lake", "hallandale_beach", "west_park"}
    assert all(25.95 < p["lat"] < 26.36 and -80.88 < p["lon"] < -80.05 for p in points)
    assert len(config["counties"]["miami-dade"]["areas"]) == 35


def test_broward_marker_scopes_search_and_nws_to_selected_municipality(server, web_clients, no_live_nws):
    result = events(get(server + "/api/brief?county=broward&area=fort_lauderdale&topic=storms&lang=en")[2])
    assert result[-1][0] == "result" and result[-1][1]["data"]["scope"] == "Fort Lauderdale"
    assert "Fort Lauderdale Broward County" in web_clients[0].calls[0]["query"]
    assert no_live_nws == [("fort_lauderdale", "Broward County")]
    wrong_county = events(get(server + "/api/brief?county=miami-dade&area=fort_lauderdale&topic=storms")[2])
    assert wrong_county[0][0] == "error" and "Unknown area" in wrong_county[0][1]["message"]
    assert len(web_clients[0].calls) == 1


def test_fema_endpoint_statuses(server, monkeypatch):
    bbox = "bbox=-80.4,25.8,-80.1,26.01"
    assert get(server + "/api/flood-zones?bbox=nan,25,-80,26")[0] == 400
    assert get(server + "/api/flood-zones?county=unknown&" + bbox)[0] == 400

    def empty(county, bounds):
        assert county == "broward"
        assert bounds == (-80.4, 25.8, -80.1, 26.01)
        return {"status": "empty", "features": []}

    monkeypatch.setattr(app, "flood_zones", empty)
    status, _, body = get(server + "/api/flood-zones?county=broward&" + bbox)
    assert status == 200 and json.loads(body)["status"] == "empty"

    def down(county, bounds):
        raise TimeoutError

    monkeypatch.setattr(app, "flood_zones", down)
    status, _, body = get(server + "/api/flood-zones?" + bbox)
    assert status == 503 and json.loads(body)["status"] == "unavailable"


def test_fema_panel_endpoint_validates_point_and_reports_outages(server, monkeypatch):
    assert get(server + "/api/flood-panels?point=nan,26")[0] == 400
    assert get(server + "/api/flood-panels?point=-80.15,26.1&county=unknown")[0] == 400

    def lookup(county, point):
        assert county == "broward" and point == (-80.15, 26.1)
        return {"status": "ok", "panels": [{"id": "12011C0557J", "effectiveDate": "2024-07-31"}]}

    monkeypatch.setattr(app, "firm_panels", lookup)
    url = server + "/api/flood-panels?point=-80.15,26.1&county=broward"
    status, _, body = get(url)
    assert status == 200 and json.loads(body)["panels"][0]["effectiveDate"] == "2024-07-31"

    def down(county, point):
        raise TimeoutError()

    monkeypatch.setattr(app, "firm_panels", down)
    status, _, body = get(url)
    assert status == 503 and json.loads(body) == {"status": "unavailable", "panels": []}


def test_flood_warnings_endpoint_is_keyless_and_distinguishes_empty_from_failure(server, monkeypatch, web_clients):
    monkeypatch.delenv("TAVILY_API_KEY")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    status, headers, body = get(server + "/api/flood-warnings")
    data = json.loads(body)
    assert status == 200 and data["status"] == "ok" and data["notices"] == []
    assert all(not layer["features"] for layer in data["layers"].values())
    assert headers["Cache-Control"] == "no-store"

    def down():
        raise TimeoutError("test failure")

    monkeypatch.setattr(app, "FLOOD_WARNINGS", app.FloodWarningFeed(down))
    status, _, body = get(server + "/api/flood-warnings")
    assert status == 503 and json.loads(body) == {"status": "unavailable", "layers": {}, "notices": []}
    assert all(not client.calls for client in web_clients)


def test_storm_reports_endpoint_is_keyless_and_distinguishes_empty_from_outage(server, monkeypatch, web_clients):
    monkeypatch.delenv("TAVILY_API_KEY")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(lambda: {"reports": [], "rejectedCount": 0}))
    status, headers, body = get(server + "/api/storm-reports")
    data = json.loads(body)
    assert status == 200 and data["status"] == "ok" and data["reports"] == []
    assert data["office"] == "MFL" and data["retrievedAt"] and headers["Cache-Control"] == "no-store"

    def down():
        raise TimeoutError("test failure")

    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(down))
    status, _, body = get(server + "/api/storm-reports")
    data = json.loads(body)
    assert status == 503 and data["status"] == "unavailable" and data["retrievedAt"] is None
    assert all(not client.calls for client in web_clients)


def test_brief_stream_shows_steps_then_escaped_result(server):
    _, headers, body = get(server + "/api/brief?topic=storms&area=doral&lang=es&fresh=1")
    stream = events(body)
    kinds = [k for k, _ in stream]

    assert headers["Content-Type"].startswith("text/event-stream")
    assert kinds == ["step", "step", "result"]
    assert stream[0][1]["step"] == "search" and "miamidade.gov" in stream[0][1]["hosts"]
    assert stream[1][1] == {"step": "synthesis", "hosts": []}
    result = stream[2][1]
    assert result["data"]["search_state"] == "matched" and 'class="finding"' in result["html"]
    assert 'class="label"' not in result["html"]  # Shown once, in the page header.
    assert "<script" not in result["html"]


def test_bad_requests_and_missing_keys_become_error_events(server, monkeypatch):
    kind, payload = events(get(server + "/api/brief?topic=nope&area=doral&lang=es")[2])[0]
    assert kind == "error" and "Unknown topic" in payload["message"]

    kind, payload = events(get(server + "/api/brief?topic=storms&area=atlantis&lang=es")[2])[0]
    assert kind == "error" and "Unknown area" in payload["message"]

    monkeypatch.delenv("TAVILY_API_KEY")
    kind, payload = events(get(server + "/api/brief?topic=storms&area=doral&lang=es")[2])[0]
    assert kind == "error" and "TAVILY_API_KEY" in payload["message"]


def test_board_stream_reports_each_topic(server):
    stream = events(get(server + "/api/board?area=doral&lang=en")[2])
    topics = [p for k, p in stream if k == "topic"]

    assert len(topics) == len(ff.TOPIC_LABELS) and topics[-1]["done"] == topics[-1]["total"]
    assert stream[-1][0] == "result" and 'class="grid"' in stream[-1][1]["html"]


@pytest.mark.parametrize(("force", "topics"), [
    ("air", {"storms", "smoke"}),
    ("water", {"storms", "coastal_flooding", "boil_water", "beach_water_quality", "rip_currents"}),
    ("fire", {"heat", "wildfire", "smoke"}),
    ("land", {"power_outages", "road_closures"}),
])
def test_element_limits_board_searches_progress_and_cards(server, force, topics):
    stream = events(get(f"{server}/api/board?area=doral&lang=es&force={force}")[2])
    progress = [p for kind, p in stream if kind == "topic"]
    assert len(progress) == len(topics) and {p["topic"] for p in progress} == topics
    assert all(p["total"] == len(topics) for p in progress)
    kind, result = stream[-1]
    assert kind == "result" and set(result["data"]["briefs"]) == topics
    html = result["html"]
    assert html.count('class="force"') == 1 and f'data-force="{force}"' in html
    assert ff.HTML_LABELS["es"][force] + "</h2>" in html
    assert html.count('class="topic"') == len(topics)
    for topic in topics:
        assert html.count(f'href="#{topic}"') == 1 and f'id="{topic}"' in html
    assert len(app.config()["topics"]) == len(ff.TOPIC_LABELS)


def test_unknown_element_never_starts_a_search(server):
    stream = events(get(server + "/api/board?force=ice")[2])
    assert len(stream) == 1 and stream[0][0] == "error"
    assert "Unknown element" in stream[0][1]["message"]


def test_tavily_only_serves_sources_for_briefs_and_boards(server, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert json.loads(get(server + "/api/config")[2])["keys"] == {"tavily": True, "anthropic": False}
    stream = events(get(server + "/api/brief?area=doral&topic=storms")[2])
    assert [kind for kind, _ in stream] == ["step", "result"]
    assert stream[0][1]["step"] == "search"
    result = stream[-1][1]
    assert result["data"]["generated_by"] == "template" and not result["data"]["findings"]
    assert "Sources found" in result["html"] and 'class="source"' in result["html"]
    kind, board = events(get(server + "/api/board?area=doral&force=air&lang=es")[2])[-1]
    assert kind == "result" and "Fuentes encontradas" in board["html"]
    assert all(d["generated_by"] == "template" for d in board["data"]["briefs"].values())
    assert "empty-topics" not in board["html"]


def test_malformed_requests_get_400_and_the_server_keeps_working(server):
    host, port = server.removeprefix("http://").split(":")
    for garbage in (b"\x16\x03\x01\x02\x00\x01\x00\x01\xfc\x03\x03\r\n\r\n", b"GET / HTTP/9.9.9\r\n\r\n"):
        with socket.create_connection((host, int(port)), timeout=5) as s:
            s.sendall(garbage)
            reply = s.recv(200)
        # A 400 (with or without a status line: Python 3.11 answers bad versions HTTP/0.9-style), or a closed socket.
        assert b"400" in reply or reply == b""
    assert get(server + "/")[0] == 200


LEAFLET_SRI = {  # Official integrity hashes for Leaflet 1.9.4 (leafletjs.com/download.html).
    "leaflet.js": "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=",
    "leaflet.css": "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=",
}


def test_vendored_leaflet_matches_the_official_hashes():
    import base64
    import hashlib

    for name, sri in LEAFLET_SRI.items():
        data = (app.WEB / "vendor" / "leaflet" / name).read_bytes()
        assert "sha256-" + base64.b64encode(hashlib.sha256(data).digest()).decode() == sri, name


def test_map_files_are_served_and_csp_allows_only_osm_tile_images(server):
    for path in ("/vendor/leaflet.js", "/vendor/leaflet.css"):
        assert get(server + path)[0] == 200
    status, headers, _ = get(server + "/water-layer.mjs")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    assert get(server + "/fakes/water_layers.json")[0] == 404
    assert get(server + "/vendor/leaflet/LICENSE")[0] == 404  # Only the two whitelisted files.
    csp = get(server + "/")[1]["Content-Security-Policy"]
    assert "img-src 'self' data: https://tile.openstreetmap.org;" in csp
    assert "script-src 'self';" in csp and "openstreetmap" not in csp.split("img-src")[0]


def test_config_gives_every_area_coordinates_for_the_map(server):
    areas = json.loads(get(server + "/api/config")[2])["areas"]
    assert len(areas) == len(ff.load_city()["neighborhoods"])
    assert all(25.1 < a["lat"] < 26.0 and -80.9 < a["lon"] < -80.1 for a in areas)

"""Offline tests for the web app (fourforces/app.py): static files, config, and the event streams."""

from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import app
from test_brief import CASES, FakeClaude, FakeTavily, claude_output, ff, tavily_results


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test-secret-value")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-secret-value")
    case = CASES["A1_storm_geography"]
    real_brief = ff.brief

    def fake_brief(*args, **kwargs):  # Same code path, mocked providers.
        kwargs.setdefault("tavily_client", FakeTavily(tavily_results(case)))
        kwargs.setdefault("claude_client", FakeClaude(claude_output(case)))
        return real_brief(*args, **kwargs)

    monkeypatch.setattr(app.ff, "brief", fake_brief)
    monkeypatch.setattr(app, "CACHE", None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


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
    assert get(server + "/vendor/leaflet/LICENSE")[0] == 404  # Only the two whitelisted files.
    csp = get(server + "/")[1]["Content-Security-Policy"]
    assert "img-src 'self' data: https://tile.openstreetmap.org;" in csp
    assert "script-src 'self';" in csp and "openstreetmap" not in csp.split("img-src")[0]


def test_config_gives_every_area_coordinates_for_the_map(server):
    areas = json.loads(get(server + "/api/config")[2])["areas"]
    assert len(areas) == len(ff.load_city()["neighborhoods"])
    assert all(25.1 < a["lat"] < 26.0 and -80.9 < a["lon"] < -80.1 for a in areas)

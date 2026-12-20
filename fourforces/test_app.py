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


def test_flood_risk_overview_endpoint(server, monkeypatch, no_live_fema_overview):
    assert get(server + "/api/flood-risk-overview")[0] == 200  # The default county, as on the other routes.
    assert get(server + "/api/flood-risk-overview?county=unknown")[0] == 400
    status, headers, body = get(server + "/api/flood-risk-overview?county=broward")
    data = json.loads(body)
    assert status == 200 and headers["Content-Type"].startswith("application/json")
    assert data["status"] == "ok" and {f["properties"]["zone"] for f in data["features"]} == {"A", "V"}
    assert all(set(f["properties"]) == {"zone"} for f in data["features"])  # Nothing clickable or detailed.
    down = app.FloodRiskOverview(lambda *args: (_ for _ in ()).throw(OSError()), path=None, background=False)
    monkeypatch.setattr(app, "FLOOD_RISK", down)
    status, _, body = get(server + "/api/flood-risk-overview?county=miami-dade")
    assert status == 503 and json.loads(body) == {"status": "unavailable", "features": []}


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


STORM_ROWS = [
    # Miami-Dade: one pin, one text-only. Broward: one pin. Plus a point on the
    # county line, a missing point and an out-of-county report.
    {"sourceId": 1, "event": "Flash Flood", "observedAt": "2024-06-11T18:53:00+00:00", "location": "Miami",
     "remarks": "Ponding at the intersection of SW 1st Ave and SW 10th St.",
     "geometry": {"type": "Point", "coordinates": [-80.20, 25.76]}},
    {"sourceId": 2, "event": "Flash Flood", "observedAt": "2024-06-12T18:45:00+00:00", "location": "North Miami",
     "remarks": "Water on flooded roadways up to the bottom of cars.",
     "geometry": {"type": "Point", "coordinates": [-80.13, 25.89]}},
    {"sourceId": 3, "event": "Flash Flood", "observedAt": "2024-06-11T19:30:00+00:00", "location": "Hallandale",
     "remarks": "Blocked roads (NE 8th Ave and East Hallandale Beach Blvd).",
     "geometry": {"type": "Point", "coordinates": [-80.14, 25.99]}},
    {"sourceId": 4, "event": "Flood", "observedAt": "2024-06-12T20:00:00+00:00", "location": "County line",
     "remarks": "Standing water on the roads.", "geometry": {"type": "Point", "coordinates": [-80.30, 25.96]}},
    {"sourceId": 5, "event": "Flood", "observedAt": "2024-06-12T20:05:00+00:00", "location": "Weston",
     "remarks": "Flooding reported.", "geometry": None},
    {"sourceId": 6, "event": "Flood", "observedAt": "2024-06-11T21:12:00+00:00", "location": "Everglades City",
     "remarks": "Street flooding.", "geometry": {"type": "Point", "coordinates": [-81.39, 25.86]}},
]


@pytest.fixture
def storm_census(monkeypatch):
    from shapely.geometry import LineString, box, mapping
    from shapely.ops import unary_union

    import storm_report_locations as locations

    dade = unary_union([box(-80.9, 25.1, -80.0, 25.957), box(-80.2, 25.957, -80.0, 25.974)])
    lines = {"SW 1st Ave": [(-80.1955, 25.75), (-80.1955, 25.77)], "SW 10th St": [(-80.21, 25.7644), (-80.19, 25.7644)],
             "NE 8th Ave": [(-80.1403, 25.97), (-80.1403, 26.0)],
             "E Hallandale Beach Blvd": [(-80.16, 25.9858), (-80.12, 25.9858)]}
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    rows = [{**row, "observedAt": (now - timedelta(minutes=10 * (index + 1))).isoformat()}
            for index, row in enumerate(STORM_ROWS)]
    state = {"counties": True, "roads": True, "road_calls": 0, "rows": rows}

    def counties(bucket):
        if not state["counties"]:
            raise TimeoutError("Census county outage")
        return {"12086": dade, "12011": box(-80.9, 25.957, -80.0, 26.35).difference(dade)}

    def roads(lon, lat, bucket):
        state["road_calls"] += 1
        if not state["roads"]:
            raise TimeoutError("Census road outage")
        return [{"properties": {"NAME": name}, "geometry": mapping(LineString(points))} for name, points in lines.items()]

    monkeypatch.setattr(locations, "_counties", counties)
    monkeypatch.setattr(locations, "_roads", roads)
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(lambda: {"reports": rows, "rejectedCount": 0}))
    return state


def storm_view(server, county=None):
    status, _, body = get(server + "/api/storm-reports" + (f"?county={county}" if county else ""))
    data = json.loads(body)
    statuses = county and {key: {r["sourceIds"][0]: r["locationStatus"] for r in data[key]} for key in ("reports", "unassigned")}
    return status, data, statuses


def test_storm_reports_by_county_separate_located_text_and_unassigned_records(server, storm_census):
    _, office, _ = storm_view(server)
    assert office["reports"] == storm_census["rows"] and "unassigned" not in office and "locationStatus" not in office

    status, dade, statuses = storm_view(server, "miami-dade")
    assert status == 200 and dade["county"] == "miami-dade" and dade["locationStatus"] == "ok"
    assert statuses == {"reports": {1: "located", 2: "text"}, "unassigned": {4: "uncertain", 5: "missing"}}
    status, broward, statuses = storm_view(server, "broward")
    assert broward["locationStatus"] == "ok"
    assert statuses == {"reports": {3: "located"}, "unassigned": {4: "uncertain", 5: "missing"}}
    for data in (dade, broward):
        assert data["status"] == "ok" and data["office"] == "MFL" and data["retrievedAt"] == office["retrievedAt"]
        for record in data["reports"] + data["unassigned"]:
            assert record["sourceIds"] == [record["sourceId"]] and record["remarks"]
            assert (record["mappedPoint"] is not None) == (record["locationStatus"] == "located")


def test_storm_reports_by_county_survive_census_county_and_road_outages(server, storm_census):
    storm_census["counties"] = False
    status, data, statuses = storm_view(server, "broward")
    assert status == 200 and data["status"] == "ok" and data["locationStatus"] == "unavailable"
    assert data["reports"] == [] and statuses["unassigned"] == {n: "unavailable" for n in range(1, 7)}
    assert all(r["mappedPoint"] is None and r["sourceIds"] == [r["sourceId"]] for r in data["unassigned"])

    storm_census.update(counties=True, roads=False, road_calls=0)
    status, data, statuses = storm_view(server, "miami-dade")
    assert status == 200 and data["locationStatus"] == "partial" and storm_census["road_calls"] == 1
    assert statuses == {"reports": {1: "unavailable", 2: "text"}, "unassigned": {4: "uncertain", 5: "missing"}}

    storm_census["roads"] = True
    _, data, statuses = storm_view(server, "miami-dade")
    assert data["locationStatus"] == "ok" and statuses["reports"] == {1: "located", 2: "text"}


def test_storm_reports_by_county_keep_the_feed_outage_status(server, storm_census, monkeypatch):
    def down():
        raise TimeoutError("NWS outage")

    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(down))
    status, data, _ = storm_view(server, "broward")
    assert status == 503 and data["status"] == "unavailable"
    assert data["reports"] == [] and data["unassigned"] == [] and data["locationStatus"] == "ok"
    status, _, body = get(server + "/api/storm-reports?county=collier")
    assert status == 400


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


def test_board_requires_an_element(server, web_clients):
    stream = events(get(server + "/api/board?area=doral&lang=en")[2])
    assert len(stream) == 1 and stream[0][0] == "error"
    assert "Choose an element" in stream[0][1]["message"]
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize(("force", "topics"), [
    ("air", {"storms", "smoke"}),
    ("water", {"coastal_flooding", "rain_flooding", "boil_water", "beach_water_quality", "rip_currents"}),
    ("fire", {"heat", "wildfire"}),
    ("land", {"power_outages", "road_closures", "street_flooding"}),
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


def test_board_can_limit_a_force_to_one_topic(server):
    stream = events(get(server + "/api/board?area=doral&force=air&topic=smoke&lang=en")[2])
    assert stream[-1][0] == "result"
    assert set(stream[-1][1]["data"]["briefs"]) == {"smoke"}
    invalid = events(get(server + "/api/board?force=air&topic=wildfire")[2])
    assert invalid[0][0] == "error"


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


@pytest.fixture
def storm_archive(monkeypatch):
    from datetime import datetime, timezone

    import storm_report_locations as locations
    from fakes import storm_archive

    now = datetime.now(timezone.utc)
    monkeypatch.setattr(locations, "_counties", storm_archive.census_counties)
    monkeypatch.setattr(locations, "_roads", storm_archive.census_roads)
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(lambda: storm_archive.archive_snapshot(now)))
    return now


def test_offline_archive_feed_covers_every_record_kind_in_both_counties(server, storm_archive):
    _, office, _ = storm_view(server)
    assert len(office["reports"]) == 27 and office["status"] == "ok"

    _, dade, statuses = storm_view(server, "miami-dade")
    _, broward, broward_statuses = storm_view(server, "broward")
    for data in (dade, broward):
        assert data["locationStatus"] == "ok" and data["agedCount"] > 0
        assert all(r["expiresAt"] > data["checkedAt"] for r in data["reports"] + data["unassigned"])
        assert statuses["unassigned"] == broward_statuses["unassigned"] == {
            "synthetic-county-line": "uncertain", "synthetic-no-point": "missing"}
    assert set(statuses["reports"].values()) == {"located", "text"}
    assert statuses["reports"]["synthetic-current-pin"] == "located"
    assert set(broward_statuses["reports"].values()) == {"located", "text"}
    merged = [r for r in broward["reports"] if len(r["sourceIds"]) > 1]
    assert len(merged) == 1 and merged[0]["alternateRemarks"]  # The I-95 report and its correction.
    # June 11 reports have aged out: four in Miami-Dade, including the archive's two pins, and
    # the Hallandale pair, counted once as one merged record.
    assert dade["agedCount"] == 4 and broward["agedCount"] == 1


def test_beach_sites_answer_per_county_and_reject_unknown_counties(server):
    for county, name in (("miami-dade", "HAULOVER BEACH SOUTH"), ("broward", "BAHIA MAR")):
        status, _, body = get(server + f"/api/beach-sites?county={county}")
        data = json.loads(body)
        assert status == 200 and data["status"] == "ok" and data["county"] == county
        assert [site["name"] for site in data["sites"]] == [name]
    assert get(server + "/api/beach-sites?county=collier")[0] == 400


def test_beach_sites_answer_503_when_the_layer_never_loaded(server, monkeypatch):
    monkeypatch.setattr(app, "BEACH_SITES", app.BeachSiteFeed(lambda: (_ for _ in ()).throw(TimeoutError())))
    status, _, body = get(server + "/api/beach-sites?county=broward")
    assert status == 503 and json.loads(body)["sites"] == []


def closures_view(server, county):
    status, _, body = get(server + f"/api/road-closures?county={county}")
    return status, json.loads(body) if status != 400 else body


def test_road_closures_default_to_official_links_only(server, storm_archive):
    for county, local in (("miami-dade", "https://www.miamidade.gov/"), ("broward", "https://www.broward.org/Closures")):
        status, data = closures_view(server, county)
        assert status == 200 and data["status"] == "links-only" and data["county"] == county
        assert data["closures"] == [] and data["statusByReport"] == {} and data["retrievedAt"] is None
        assert [link["url"] for link in data["links"]][0] == "https://www.fl511.com/"
        assert data["links"][1]["url"].startswith(local)
    assert closures_view(server, "collier")[0] == 400


def test_road_closures_match_reports_and_fail_apart_from_them(server, storm_archive, monkeypatch):
    from datetime import timedelta

    from fakes.closure_notices import closure_notices

    clock = {"now": storm_archive, "fail": False}

    def fetch():
        if clock["fail"]:
            raise TimeoutError("closure source down")
        return closure_notices(storm_archive)

    monkeypatch.setattr(app, "ROAD_CLOSURES", app.RoadClosureFeed(fetch, clock=lambda: clock["now"]))
    status, dade = closures_view(server, "miami-dade")
    assert status == 200 and dade["status"] == "ok" and len(dade["closures"]) == 6
    assert {n["county"] for n in dade["closures"]} == {"miami-dade"}
    assert dade["statusByReport"]["synthetic-current-pin"]["status"] == "closed"
    _, broward = closures_view(server, "broward")
    [(key, value)] = broward["statusByReport"].items()
    assert key.endswith("LSRMFL#8") and value["status"] == "closed"

    # A closure-source outage: last good notices for 30 minutes marked stale, then unavailable.
    # The street report layer is unchanged throughout.
    before = storm_view(server, "broward")[1]["reports"]
    clock.update(fail=True, now=storm_archive + timedelta(minutes=6))
    status, stale = closures_view(server, "broward")
    assert status == 200 and stale["status"] == "stale" and stale["statusByReport"]
    clock["now"] = storm_archive + timedelta(minutes=31)
    status, down = closures_view(server, "broward")
    assert status == 503 and down["status"] == "unavailable" and down["statusByReport"] == {}
    assert down["links"] and down["closures"] == []
    assert storm_view(server, "broward")[1]["reports"] == before

    # A street report outage leaves closure status intact, with no per-report matches.
    clock.update(fail=False, now=storm_archive + timedelta(minutes=33))  # Past the 1-minute retry wait.
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(lambda: (_ for _ in ()).throw(TimeoutError())))
    status, alone = closures_view(server, "broward")
    assert status == 200 and alone["status"] == "ok" and alone["statusByReport"] == {} and len(alone["closures"]) == 6

"""Offline county feed checks with compact, synthetic NWS GeoJSON."""

import io
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

import brief
from flood_alerts import flood_snapshot, select_flood_alerts, warning_geometry
from flood_warning_feed import FloodWarningFeed

CITY = brief.load_city()
NOW = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)
REAL_COUNTY_FETCH = brief.fetch_county_nws_features


def feature(number=1, **properties):
    identifier = f"urn:oid:test.{number}"
    url = f"https://api.weather.gov/alerts/{identifier}"
    return {
        "type": "Feature",
        "id": url,
        "geometry": None,
        "properties": {
            "@id": url, "id": identifier, "status": "Actual", "messageType": "Alert",
            "event": "Flood Warning", "areaDesc": "Coastal Miami-Dade County",
            "sent": (NOW - timedelta(minutes=10)).isoformat(),
            "expires": (NOW + timedelta(hours=1)).isoformat(),
            **properties,
        },
    }


def serve(monkeypatch, payload):
    queries = []

    def open_feed(request, timeout):
        assert request.get_header("Accept") == "application/geo+json"
        assert timeout == brief.NWS_TIMEOUT_S
        queries.append(parse_qs(urlsplit(request.full_url).query))
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(brief.urllib.request, "urlopen", open_feed)
    monkeypatch.setattr(brief, "fetch_county_nws_features", REAL_COUNTY_FETCH)
    return queries


def test_county_keeps_full_features_and_briefs_keep_point_and_limit(monkeypatch, real_fetch_nws):
    features = [feature(i) for i in range(8)]
    features[0]["geometry"] = {
        "type": "Polygon", "coordinates": [[[-80.4, 25.7], [-80.2, 25.7], [-80.3, 25.8], [-80.4, 25.7]]],
    }
    queries = serve(monkeypatch, {"type": "FeatureCollection", "features": features})
    assert brief.fetch_county_nws_features(CITY["county"]) == features
    props = real_fetch_nws({"lat": 25.8195, "lon": -80.3553}, CITY["county"]["name"])
    assert queries == [{"area": ["FL"]}, {"point": ["25.8195,-80.3553"]}]
    assert props == [item["properties"] for item in features]
    sources = brief.nws_sources(CITY, "rain_flooding", props, now=NOW, first_id=1)
    assert len(sources) == 5


def test_county_matches_official_codes_and_keeps_regional_scope(monkeypatch):
    keep = [
        feature(1, areaDesc="Regional zone", geocode={"SAME": ["012011", "012086"]}),
        feature(2, areaDesc="Metro", geocode={"UGC": ["FLC086"]}),
        feature(3, areaDesc="Broward County; Inland Miami-Dade County"),
        feature(4, areaDesc="Metropolitan Miami Dade"),
        feature(5, areaDesc="Coastal zone", geocode={"UGC": ["FLZ173"]}),
    ]
    others = [
        feature(6, areaDesc="Broward County"),
        feature(7, areaDesc="Miami-Dade County", geocode={"SAME": ["012011"]}),
        feature(8, areaDesc="Miami-Dadeland"),
    ]
    serve(monkeypatch, {"features": keep + others})
    assert brief.fetch_county_nws_features(CITY["county"]) == keep


@pytest.mark.parametrize(("county", "county_code", "coastal_zone", "other_code"), [
    ("miami-dade", "012086", "FLZ173", "012011"),
    ("broward", "012011", "FLZ172", "012086"),
])
def test_a13_county_briefs_and_warning_feed_keep_shared_notice_scope(
        county, county_code, coastal_zone, other_code, monkeypatch, real_fetch_nws):
    regional = feature(1, areaDesc="Coastal Broward County; Coastal Miami-Dade County",
                       geocode={"SAME": ["012086", "012011"]})
    local_zone = feature(2, areaDesc="Coastal zone", geocode={"UGC": [coastal_zone]})
    local = feature(3, areaDesc="Local warning area", geocode={"SAME": [county_code]})
    remote = feature(4, areaDesc="Neighboring warning area", geocode={"SAME": [other_code]})
    serve(monkeypatch, {"features": [regional, local_zone, local, remote]})
    city = brief.load_county(county)
    scope = brief.resolve_scope(city, "rain_flooding", None, "en")
    raw = real_fetch_nws(scope, city["county"]["name"])
    assert raw == [item["properties"] for item in (regional, local_zone, local)]
    sources = brief.nws_sources(city, "rain_flooding", raw, now=NOW, first_id=1)
    snapshot = brief.fetch_county_flood_alerts(city, now=NOW)
    assert [source.scope for source in sources] == [notice["area"] for notice in snapshot["notices"]]
    assert sources[0].scope == regional["properties"]["areaDesc"]
    assert sources[0].url == snapshot["notices"][0]["url"] == regional["id"]


@pytest.mark.parametrize("bad", [None, {}, {"features": None}, {"features": [None]}, {"features": [{}]}])
def test_malformed_feed_is_not_an_empty_success(monkeypatch, bad):
    serve(monkeypatch, bad)
    with pytest.raises(ValueError, match="NWS"):
        brief.fetch_county_nws_features(CITY["county"])


def test_empty_county_feed(monkeypatch):
    serve(monkeypatch, {"type": "FeatureCollection", "features": []})
    assert brief.fetch_county_nws_features(CITY["county"]) == []


def test_only_configured_flood_events_are_selected_without_a_cap():
    flood = ["Flood Advisory", "Flood Statement", "Flood Watch", "Flood Warning", "Flash Flood Watch",
             "Flash Flood Statement", "Flash Flood Warning"]
    coastal = ["Coastal Flood Statement", "Coastal Flood Advisory", "Coastal Flood Watch", "Coastal Flood Warning",
               "Storm Surge Watch", "Storm Surge Warning"]
    regional = "Broward County; Inland Miami-Dade County"
    features = [feature(i, event=event, areaDesc=regional) for i, event in enumerate(flood + coastal)]
    unrelated = ["Special Weather Statement", "Dense Fog Advisory", "Small Craft Advisory"]  # No map layer.
    features += [feature(i + 20, event=event) for i, event in enumerate(unrelated)]
    records = select_flood_alerts(features + [features[8]], CITY["topics"], now=NOW)
    assert [r["properties"]["event"] for r in records] == flood + coastal
    assert [r["properties"]["layer"] for r in records] == ["flood"] * len(flood) + ["coastal"] * len(coastal)
    assert {r["properties"]["area"] for r in records} == {regional}
    assert records[8]["id"] == "urn:oid:test.8"
    assert records[8]["properties"]["url"] == features[8]["properties"]["@id"]


def test_air_and_fire_notices_get_their_own_layers():
    events = {"Tornado Warning": "storms", "Tropical Storm Warning": "storms", "Air Quality Alert": "smoke",
              "Dense Smoke Advisory": "smoke", "Heat Advisory": "heat", "Extreme Heat Warning": "heat",
              "Red Flag Warning": "wildfire", "Fire Weather Watch": "wildfire", "Flood Warning": "flood",
              "Rip Current Statement": "rip", "High Surf Advisory": "rip", "Beach Hazards Statement": "rip"}
    features = [feature(i, event=event) for i, event in enumerate(events)]
    records = select_flood_alerts(features, CITY["topics"], now=NOW)
    assert {r["properties"]["event"]: r["properties"]["layer"] for r in records} == events
    layers = {"storms", "smoke", "flood", "coastal", "rip", "heat", "wildfire"}
    assert set(flood_snapshot(features, CITY["topics"], now=NOW)["layers"]) == layers


def test_cancelled_and_superseded_notices_disappear_regardless_of_order():
    cancelled, superseded, test_ref = feature(1), feature(2), feature(3)
    update = feature(4, messageType="Update", references=[{"@id": superseded["id"]}])
    cancel = feature(5, event="Flood Statement", messageType="Cancel",
                     references=[{"identifier": cancelled["properties"]["id"]}, "ignored"])
    exercise = feature(6, messageType="Cancel", status="Exercise", references=[{"@id": test_ref["id"]}])
    features = [cancelled, update, exercise, cancel, superseded, test_ref]
    for ordered in (features, features[::-1]):
        records = select_flood_alerts(ordered, CITY["topics"], now=NOW)
        assert {r["id"] for r in records} == {"urn:oid:test.3", "urn:oid:test.4"}


def test_expiry_honors_both_nws_times_and_keeps_the_event_end():
    later = (NOW + timedelta(hours=2)).isoformat()
    soon = (NOW + timedelta(minutes=30)).isoformat()
    records = select_flood_alerts([
        feature(1, ends=NOW.isoformat()),
        feature(2, expires=NOW.isoformat(), ends=later),
        feature(3, expires=soon, ends=later),
        feature(4, expires=None, ends=None),
        feature(5, expires="2026-12-15", ends=None),
        feature(6, expires=soon, ends="bad date"),
    ], CITY["topics"], now=NOW)
    assert [r["id"] for r in records] == ["urn:oid:test.3", "urn:oid:test.6"]
    assert records[0]["properties"]["endsAt"] == later
    assert records[0]["properties"]["expiresAt"] == soon
    assert records[1]["properties"]["endsAt"] == soon


def test_latest_duplicate_wins_and_nonofficial_links_are_rejected():
    old = feature(1, headline="Old")
    newest = feature(1, headline="New", sent=NOW.isoformat())
    invalid = [
        feature(2, status="Test"),
        feature(3, **{"@id": "https://api.weather.gov.evil.test/alerts/urn:oid:test.3"}),
        feature(4, **{"@id": "javascript:alert(1)"}),
        feature(5, **{"@id": "https://api.weather.gov/alerts/urn:oid:test.5?key=test"}),
        feature(6, event=[]),
    ]
    records = select_flood_alerts([newest, *invalid, old], CITY["topics"], now=NOW)
    assert [r["properties"]["headline"] for r in records] == ["New"]


def test_county_flood_entry_point_selects_only_eligible_local_notices(monkeypatch):
    serve(monkeypatch, {"features": [
        feature(1, areaDesc="Broward County"),
        feature(2, event="Small Craft Advisory"),  # No map layer.
        feature(3, event="Flash Flood Warning", geocode={"SAME": ["012086"]}),
        feature(4, event="Storm Surge Watch", geocode={"SAME": ["012086"]}),
        feature(5, ends=NOW.isoformat()),
    ]})
    result = brief.fetch_county_flood_alerts(CITY, now=NOW)
    assert [n["id"] for n in result["notices"]] == ["urn:oid:test.3", "urn:oid:test.4"]
    assert not any(n["hasGeometry"] for n in result["notices"])
    assert all(layer["features"] == [] for layer in result["layers"].values())


SHELL = [[-80.5, 25.6], [-80.3, 25.6], [-80.3, 25.8], [-80.5, 25.8], [-80.5, 25.6]]
HOLE = [[-80.45, 25.65], [-80.45, 25.75], [-80.35, 25.75], [-80.35, 25.65], [-80.45, 25.65]]
SECOND = [[-80.2, 25.6], [-80.1, 25.6], [-80.1, 25.8], [-80.2, 25.8], [-80.2, 25.6]]


def test_snapshot_keeps_polygon_holes_multipart_and_text_fallback(monkeypatch):
    flood = {"type": "Polygon", "coordinates": [SHELL, HOLE]}
    coastal = {"type": "MultiPolygon", "coordinates": [[SHELL, HOLE], [SECOND]]}
    outside_hole = {"type": "Polygon", "coordinates": [SHELL, SECOND]}
    serve(monkeypatch, {"features": [
        {**feature(1), "geometry": flood},
        {**feature(2, event="Storm Surge Warning"), "geometry": coastal},
        {**feature(3, headline="Text remains readable"), "geometry": outside_hole},
        feature(4, event="Coastal Flood Advisory", areaDesc="Coastal Miami-Dade; Coastal Broward"),
    ]})
    snapshot = brief.fetch_county_flood_alerts(CITY, now=NOW)
    flood_layer, coastal_layer = (snapshot["layers"][name] for name in ("flood", "coastal"))
    assert [f["geometry"] for f in flood_layer["features"]] == [flood]
    assert [f["geometry"] for f in coastal_layer["features"]] == [coastal]
    assert flood_layer["updatedAt"] == coastal_layer["updatedAt"] == NOW.isoformat()
    assert [row["hasGeometry"] for row in snapshot["notices"]] == [True, True, False, False]
    assert snapshot["notices"][2]["headline"] == "Text remains readable"
    assert snapshot["notices"][3]["area"] == "Coastal Miami-Dade; Coastal Broward"
    assert snapshot["notices"][3]["url"].endswith("urn:oid:test.4")


@pytest.mark.parametrize("geometry", [
    None,
    {"type": "Point", "coordinates": [-80.4, 25.7]},
    {"type": "Polygon", "coordinates": []},
    {"type": "Polygon", "coordinates": [SHELL[:-1]]},
    {"type": "Polygon", "coordinates": [SHELL[:2] + [SHELL[0]]]},
    {"type": "Polygon", "coordinates": [[[-80.4, 91], *SHELL[1:-1], [-80.4, 91]]]},
    {"type": "Polygon", "coordinates": [[[181, 25.7], *SHELL[1:-1], [181, 25.7]]]},
    {"type": "Polygon", "coordinates": [[[False, 25.7], *SHELL[1:-1], [False, 25.7]]]},
    {"type": "Polygon", "coordinates": [[[float("nan"), 25.7], *SHELL[1:-1], SHELL[0]]]},
    {"type": "Polygon", "coordinates": [[[-80.4, 25.7, float("inf")], *SHELL[1:-1], [-80.4, 25.7, float("inf")]]]},
    {"type": "Polygon", "coordinates": [[SHELL[0], SHELL[2], SHELL[1], SHELL[3], SHELL[0]]]},
    {"type": "Polygon", "coordinates": [SHELL, SECOND]},
    {"type": "MultiPolygon", "coordinates": [[SHELL], [SHELL]]},
])
def test_invalid_boundaries_are_omitted(geometry):
    assert warning_geometry(geometry) is None


def test_warning_cache_rechecks_expiry_and_recovers_after_a_failed_refresh():
    now = NOW
    calls = []
    results = iter([
        flood_snapshot([
            {**feature(1, expires=(NOW + timedelta(seconds=20)).isoformat()),
             "geometry": {"type": "Polygon", "coordinates": [SHELL]}},
            feature(2),
        ], CITY["topics"], now=NOW),
        TimeoutError(),
        flood_snapshot([], CITY["topics"], now=NOW + timedelta(seconds=90)),
    ])

    def fetch():
        calls.append(now)
        result = next(results)
        if isinstance(result, Exception):
            raise result
        return result

    feed = FloodWarningFeed(fetch, clock=lambda: now)
    assert len(feed.get()["layers"]["flood"]["features"]) == 1
    now += timedelta(seconds=20)
    cached = feed.get()
    assert [notice["id"] for notice in cached["notices"]] == ["urn:oid:test.2"]
    assert cached["layers"]["flood"]["features"] == [] and len(calls) == 1
    now += timedelta(seconds=40)
    stale = feed.get()
    assert stale["status"] == "stale" and len(stale["notices"]) == 1
    assert stale["layers"]["flood"]["updatedAt"] == NOW.isoformat()
    assert feed.get() == stale and len(calls) == 2
    now += timedelta(seconds=30)
    assert feed.get()["status"] == "ok"
    assert feed.get()["notices"] == [] and len(calls) == 3


def test_warning_cache_drops_stale_geometry_and_eventually_drops_the_snapshot():
    now = NOW
    snapshot = flood_snapshot([
        {**feature(1), "geometry": {"type": "Polygon", "coordinates": [SHELL]}},
    ], CITY["topics"], now=now)

    def fetch():
        if now == NOW:
            return snapshot
        raise TimeoutError()

    feed = FloodWarningFeed(fetch, clock=lambda: now)
    assert len(feed.get()["layers"]["flood"]["features"]) == 1
    now += timedelta(minutes=1)
    stale = feed.get()
    assert stale["status"] == "stale" and len(stale["notices"]) == 1
    assert stale["layers"]["flood"]["features"] == []
    now += timedelta(minutes=9)
    assert feed.get() == {"status": "unavailable", "layers": {}, "notices": []}

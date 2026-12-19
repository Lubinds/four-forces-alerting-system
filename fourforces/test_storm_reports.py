"""Offline checks for NWS report ingestion and refresh behavior."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest

import storm_reports
from storm_report_feed import StormReportFeed

OBSERVED = datetime(2024, 6, 11, 19, 26, tzinfo=timezone.utc)
ROW = {
    "attributes": {
        "objectid": 21, "wfo_id": "MFL", "state": "FL", "descript": "Flash Flood",
        "loc_desc": "Miami", "remarks": "Flooding reported near Biscayne Blvd and NE 14th St.",
        "lsr_validtime": int(OBSERVED.timestamp() * 1000), "idp_filedate": 1718134080000,
        "idp_ingestdate": 1718134200000,
    },
    "geometry": {"x": -80.19, "y": 25.79},
}


def source_response(monkeypatch, payload):
    def read(request, timeout):
        assert timeout == 12
        parts = urlsplit(request.full_url)
        assert parts.hostname == "mapservices.weather.noaa.gov" and parts.path.endswith("/2/query")
        query = parse_qs(parts.query)
        assert "wfo_id = 'MFL'" in query["where"][0] and "state = 'FL'" in query["where"][0]
        assert query["f"] == ["json"] and query["outSR"] == ["4326"]
        return BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(storm_reports, "urlopen", read)


def test_storm_report_ingestion_preserves_distinct_source_fields_and_text_only_rows(monkeypatch):
    weston = {
        "attributes": {**ROW["attributes"], "objectid": 22, "loc_desc": "Weston", "descript": "Flood"},
        "geometry": {"x": float("nan"), "y": 26.11},
    }
    undated = {**ROW, "attributes": {**ROW["attributes"], "lsr_validtime": None}}
    source_response(monkeypatch, {"features": [ROW, weston, undated]})
    data = storm_reports.fetch_storm_reports()
    miami, broward = data["reports"]
    assert data["rejectedCount"] == 1
    assert miami["sourceId"] == 21 and miami["publisher"] == storm_reports.PUBLISHER
    assert miami["sourceUrl"] == storm_reports.SOURCE
    assert miami["observedAt"] == OBSERVED.isoformat()
    assert miami["gisIngestedAt"] > miami["gisFileAt"] > miami["observedAt"]
    assert miami["geometry"] == {"type": "Point", "coordinates": [-80.19, 25.79]}
    assert miami["remarks"] == ROW["attributes"]["remarks"]
    assert broward["location"] == "Weston" and broward["geometry"] is None


@pytest.mark.parametrize("payload", [
    {"error": {"code": 400}}, {"features": None}, {"features": [{}]},
    {"features": [ROW], "exceededTransferLimit": True},
])
def test_storm_report_ingestion_surfaces_incomplete_or_unusable_responses(monkeypatch, payload):
    source_response(monkeypatch, payload)
    with pytest.raises(ValueError):
        storm_reports.fetch_storm_reports()


def test_storm_report_refresh_keeps_retrieval_time_through_outage_and_recovers():
    record = {"reports": [{"observedAt": OBSERVED.isoformat()}], "rejectedCount": 0}
    empty = {"reports": [], "rejectedCount": 0}
    fetch = Mock(side_effect=[record, TimeoutError, TimeoutError, empty])
    start = OBSERVED + timedelta(minutes=2)
    clock = Mock(return_value=start)
    feed = StormReportFeed(fetch, clock=clock)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: feed.get(), range(4)))
    assert fetch.call_count == 1 and results[0] == results[1] == results[2] == results[3]
    assert results[0]["status"] == "ok" and results[0]["retrievedAt"] == start.isoformat()

    clock.return_value = start + timedelta(minutes=5)
    stale = feed.get()
    assert stale["status"] == "stale" and stale["reports"] == record["reports"]
    assert stale["retrievedAt"] == start.isoformat() and stale["refreshAfterMs"] == 60_000
    assert feed.get() == stale and fetch.call_count == 2
    clock.return_value = start + timedelta(minutes=30)
    expired = feed.get()
    assert expired["status"] == "unavailable" and expired["reports"] == []
    assert expired["retrievedAt"] == start.isoformat()
    clock.return_value += timedelta(minutes=1)
    recovered = feed.get()
    assert recovered["status"] == "ok" and recovered["reports"] == []
    assert recovered["retrievedAt"] == clock.return_value.isoformat()


def test_archived_reports_keep_both_counties_and_repeat_products():
    from collections import Counter
    from storm_report_replay import archived_reports

    reports = archived_reports()
    assert Counter(r["archiveCounty"] for r in reports) == {"Broward": 11, "Miami-Dade": 10, "Collier": 3}
    assert len({r["sourceId"] for r in reports}) == len(reports)
    hallandale = [r for r in reports if "NE 8th Ave and East Hallandale Beach Blvd" in r["remarks"]]
    assert len(hallandale) == 2 and hallandale[0]["productId"] != hallandale[1]["productId"]
    assert hallandale[0]["observedAt"] == hallandale[1]["observedAt"] == "2024-06-11T19:30:00+00:00"
    assert hallandale[0]["geometry"] == hallandale[1]["geometry"]

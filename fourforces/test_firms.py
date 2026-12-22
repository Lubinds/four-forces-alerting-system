"""Offline NASA CSV, cache, geography, states and credential containment."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from io import BytesIO
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

import firms_detections as source
from firms_feed import FirmsFeed
from fakes.firms import boundaries, csv_text, response, rows

NOW = datetime(2026, 12, 20, 0, 10, tzinfo=timezone.utc)
PRODUCT = "VIIRS_NOAA20_NRT"


def test_csv_identity_utc_midnight_quality_units_and_duplicates():
    records = rows(PRODUCT, NOW)
    result = source.parse_csv(csv_text(records + [records[0]]), PRODUCT, NOW)
    assert len(result["detections"]) == 2 and result["duplicateCount"] == 1
    first = result["detections"][0]
    assert first["observedAt"] == "2026-12-19T23:50:00+00:00"
    assert first["confidence"] == "nominal" and first["frpMw"] == 3.7
    assert first["scanKm"] == .42 and first["instrument"] == "VIIRS"
    assert first["expiresAt"] == "2026-12-20T23:50:00+00:00"
    other = source.parse_csv(response("VIIRS_NOAA21_NRT", NOW), "VIIRS_NOAA21_NRT", NOW)
    assert other["detections"][0]["id"] != first["id"]


@pytest.mark.parametrize("change", [{"latitude": "nan"}, {"longitude": "inf"}, {"latitude": "27"}, {"longitude": "-81"},
    {"frp": "-1"}, {"frp": "nan"}, {"scan": "0"}, {"track": "-1"}, {"confidence": "80"}, {"satellite": "N21"},
    {"instrument": "MODIS"}, {"daynight": "Z"}, {"version": "<script>"}, {"acq_time": "2400"}, {"acq_time": "01:00"},
    {"acq_date": "2026-02-30"}, {"acq_date": "2026-12-21"}, {"acq_time": "-1"}])
def test_invalid_rows_are_counted_and_not_mapped(change):
    records = rows(PRODUCT, NOW)
    records[0].update(change)
    result = source.parse_csv(csv_text(records), PRODUCT, NOW)
    assert result["rejectedCount"] == 1 and len(result["detections"]) == 1


@pytest.mark.parametrize("text", ["", "Invalid MAP_KEY", "<html>error</html>", "latitude,longitude\n25,-80", "latitude,latitude\n1,2"])
def test_provider_errors_are_not_valid_empty_csv(text):
    with pytest.raises(ValueError):
        source.parse_csv(text, PRODUCT, NOW)


def test_old_rows_expire_and_valid_header_only_is_empty():
    records = rows(PRODUCT, NOW - timedelta(days=1))
    assert source.parse_csv(csv_text(records), PRODUCT, NOW)["agedCount"] == 2
    assert source.parse_csv(csv_text([]), PRODUCT, NOW)["detections"] == []
    records[0]["frp"] = "bad"
    with pytest.raises(ValueError):
        source.parse_csv(csv_text([records[0]]), PRODUCT, NOW)


def test_csv_limits(monkeypatch):
    monkeypatch.setattr(source, "MAX_ROWS", 1)
    with pytest.raises(ValueError):
        source.parse_csv(response(PRODUCT, NOW), PRODUCT, NOW)


def test_centroid_assignment_uses_polygons_not_overlapping_query_boxes():
    data = source.parse_csv(response(PRODUCT, NOW), PRODUCT, NOW)["detections"]
    data += [{**data[0], "id": "border", "lat": 25.96}, {**data[0], "id": "outside", "lat": 25.3, "lon": -80.06}]
    assigned, ambiguous = source.assign_counties(data, boundaries())
    assert [d["county"] for d in assigned] == ["miami-dade", "broward"]
    assert [d["id"] for d in ambiguous] == ["border"]


def test_shared_feed_serializes_county_calls_and_does_not_merge_satellites():
    calls = []
    def fetch(product, key):
        calls.append(product)
        return response(product, NOW)
    feed = FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "secret", clock=lambda: NOW)
    with ThreadPoolExecutor(2) as executor:
        results = list(executor.map(feed.get, ["miami-dade", "broward"]))
    assert len(calls) == 2 and all(len(r["detections"]) == 2 for r in results)
    assert all(r["status"] == "ok" for r in results)
    results[0]["detections"].clear()
    assert len(feed.get("miami-dade")["detections"]) == 2
    with pytest.raises(ValueError):
        feed.get("palm-beach")


def test_missing_key_then_configuration_change_never_requests_without_key():
    calls, key = [], [None]
    feed = FirmsFeed(lambda p, k: calls.append(k) or response(p, NOW), boundaries=boundaries, credential=lambda: key[0], clock=lambda: NOW)
    assert feed.get("broward")["status"] == "not_configured" and not calls
    key[0] = "secret"
    assert feed.get("broward")["status"] == "ok" and len(calls) == 2
    key[0] = None
    assert feed.get("broward")["detections"] == []


@pytest.mark.parametrize("code,retry", [(429, 60), (401, 60), (403, 60), (503, 5)])
def test_outages_do_not_expose_key_and_have_bounded_retry(code, retry):
    def fail(product, key):
        raise HTTPError("https://example.test/SECRET", code, "SECRET", None, None)
    feed = FirmsFeed(fail, boundaries=boundaries, credential=lambda: "SECRET", clock=lambda: NOW)
    data = feed.get("broward")
    assert data["status"] == "unavailable" and "SECRET" not in json.dumps(data)
    assert datetime.fromisoformat(data["nextCheckAt"]) == NOW + timedelta(minutes=retry)


def test_partial_satellite_failure_keeps_other_product_and_explicit_status():
    def fetch(product, key):
        if product != PRODUCT:
            raise OSError("private provider failure")
        return response(product, NOW)
    data = FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "key", clock=lambda: NOW).get("broward")
    assert data["status"] == "partial" and len(data["detections"]) == 1
    assert data["products"]["VIIRS_NOAA21_NRT"]["status"] == "unavailable"


def test_stale_retention_expiration_and_recovery_are_acquisition_based():
    clock, failed = [NOW], [False]
    def fetch(product, key):
        if failed[0]:
            raise OSError("failed")
        return response(product, clock[0])
    feed = FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "key", clock=lambda: clock[0])
    first = feed.get("miami-dade")
    clock[0] += timedelta(minutes=16)
    failed[0] = True
    stale = feed.get("miami-dade")
    assert stale["status"] == "stale" and all(d["stale"] for d in stale["detections"])
    assert stale["detections"][0]["observedAt"] == first["detections"][0]["observedAt"]
    clock[0] += timedelta(days=1)
    assert feed.get("miami-dade")["status"] == "unavailable"
    assert feed.get("miami-dade")["detections"] == []
    failed[0] = False
    clock[0] += timedelta(minutes=6)
    assert feed.get("miami-dade")["status"] == "ok"


def test_failed_county_boundary_lookup_does_not_guess_county():
    def fail(now):
        raise OSError("Census unavailable")
    feed = FirmsFeed(lambda p, k: response(p, NOW), boundaries=fail, credential=lambda: "key", clock=lambda: NOW)
    data = feed.get("broward")
    assert data["status"] == "partial" and data["locationStatus"] == "unavailable"
    assert data["detections"] == [] and len(data["unassigned"]) == 4


def test_valid_empty_distinct_from_error():
    feed = FirmsFeed(lambda p, k: csv_text([]), credential=lambda: "key", clock=lambda: NOW)
    assert feed.get("broward")["status"] == "empty"


def test_fetch_is_bounded_and_key_stays_in_server_request(monkeypatch):
    seen = []
    def fake(request, timeout):
        seen.append((request, timeout))
        return BytesIO(response(PRODUCT, NOW).encode())
    monkeypatch.setattr(source, "urlopen", fake)
    assert source.fetch_csv(PRODUCT, "private-key").startswith("acq_date")
    request, timeout = seen[0]
    assert request.full_url.endswith(f"/private-key/{PRODUCT}/{source.AREA}/2") and timeout == 12
    monkeypatch.setattr(source, "MAX_BYTES", 5)
    with pytest.raises(ValueError):
        source.fetch_csv(PRODUCT, "private-key")


def test_api_both_counties_validation_and_source_module(server, no_live_firms):
    for county in ("miami-dade", "broward"):
        with urlopen(f"{server}/api/firms?county={county}") as result:
            data = json.load(result)
        assert data["county"] == county and len(data["detections"]) == 2
    assert len(no_live_firms) == 2
    with pytest.raises(HTTPError) as exc:
        urlopen(f"{server}/api/firms?county=palm-beach")
    assert exc.value.code == 400
    with urlopen(f"{server}/firms-fire.mjs") as result:
        assert result.status == 200

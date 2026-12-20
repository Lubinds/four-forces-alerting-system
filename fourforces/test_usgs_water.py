"""Offline USGS source identity, units, time, quality and bounded query checks."""

import copy
import json
from datetime import datetime, timedelta, timezone
from io import BytesIO
from urllib.parse import parse_qs, urlsplit

import pytest

import keys
import usgs_water as water
from fakes.usgs_water import feature_collection, source_rows
from fakes.usgs_water import snapshot
from usgs_water_feed import UsgsWaterFeed

NOW = datetime(2026, 12, 20, 17, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("county", ["miami-dade", "broward"])
def test_usgs_keeps_station_reference_signed_flow_and_distinct_series(county):
    raw, locations, series = source_rows(county, NOW)
    data = water.normalize_snapshot(county, raw, locations, series, NOW)
    assert data["status"] == "ok" and len(data["stations"]) == 1
    readings = data["stations"][0]["readings"]
    assert len(readings) == 2
    level, flow = readings
    assert level["units"] == "ft" and level["reference"] == "local_gage_zero"
    assert level["sublocation"] == "UPSTREAM" and level["quality"] == "provisional"
    assert flow["value"] < 0 and flow["units"] == "ft^3/s"
    # Station altitude metadata is not the datum of a gage-height measurement.
    assert "NAVD88" not in json.dumps(level)


@pytest.mark.parametrize("change", [{"value": "nan"}, {"value": None}, {"value": True}, {"value": "inf"},
    {"unit_of_measure": "m"}, {"time": "2026-12-20T17:06:00+00:00"}, {"time": "2026-12-20T17:00:00"},
    {"time": "2026-12-18T17:00:00+00:00"}, {"parameter_code": "99999"}])
def test_usgs_invalid_values_or_references_are_rejected_without_losing_other_series(change):
    raw, locations, series = source_rows("miami-dade", NOW)
    raw[0]["properties"].update(change)
    data = water.normalize_snapshot("miami-dade", raw, locations, series, NOW)
    assert data["status"] == "partial" and data["rejectedCount"] == 1
    assert [r["parameterCode"] for r in data["stations"][0]["readings"]] == ["00060"]


@pytest.mark.parametrize("change", [{"county_code": "011"}, {"state_code": "13"}, {"monitoring_location_name": ""}])
def test_usgs_wrong_county_or_unnamed_station_is_not_mapped(change):
    raw, locations, series = source_rows("miami-dade", NOW)
    next(iter(locations.values()))["properties"].update(change)
    data = water.normalize_snapshot("miami-dade", raw, locations, series, NOW)
    assert data["status"] == "partial" and data["stations"] == []


def test_usgs_series_identity_and_computation_are_validated():
    raw, locations, series = source_rows("miami-dade", NOW)
    series[raw[0]["properties"]["time_series_id"]]["properties"]["computation_identifier"] = "Daily Mean"
    data = water.normalize_snapshot("miami-dade", raw, locations, series, NOW)
    assert data["rejectedCount"] == 1 and len(data["stations"][0]["readings"]) == 1


def test_usgs_keeps_two_gage_series_at_one_station_distinct():
    raw, locations, series = source_rows("broward", NOW)
    downstream = copy.deepcopy(raw[0])
    downstream["properties"].update(time_series_id="downstream-series", value="1.20")
    definition = copy.deepcopy(series[raw[0]["properties"]["time_series_id"]])
    definition["id"] = "downstream-series"
    definition["properties"].update(id="downstream-series", sublocation_identifier="DOWNSTREAM")
    series["downstream-series"] = definition
    data = water.normalize_snapshot("broward", raw + [downstream], locations, series, NOW)
    levels = [reading for reading in data["stations"][0]["readings"] if reading["parameterCode"] == "00065"]
    assert len(levels) == 2 and {reading["sublocation"] for reading in levels} == {"UPSTREAM", "DOWNSTREAM"}


def test_usgs_provider_row_ids_do_not_duplicate_observations_and_conflicts_are_not_chosen():
    raw, locations, series = source_rows("miami-dade", NOW)
    duplicate = copy.deepcopy(raw[0])
    duplicate["id"] = "changed-provider-id"
    data = water.normalize_snapshot("miami-dade", raw + [duplicate], locations, series, NOW)
    assert data["duplicateCount"] == 1 and len(data["stations"][0]["readings"]) == 2
    duplicate["properties"]["value"] = "999"
    data = water.normalize_snapshot("miami-dade", raw + [duplicate], locations, series, NOW)
    assert data["status"] == "partial" and len(data["stations"][0]["readings"]) == 1


def test_usgs_preserves_qualifiers_and_unknown_approval_without_calling_it_approved():
    raw, locations, series = source_rows("miami-dade", NOW)
    raw[0]["properties"].update(approval_status="Working", qualifier=["ESTIMATED"])
    reading = water.normalize_snapshot("miami-dade", raw, locations, series, NOW)["stations"][0]["readings"][0]
    assert reading["quality"] == "unknown" and reading["approvalStatus"] == "Working"
    assert reading["qualifiers"] == ["ESTIMATED"]


def test_usgs_metadata_is_reused_and_county_queries_are_bounded():
    raw, locations, series = source_rows("miami-dade", NOW)
    calls = []

    def request(collection, query):
        calls.append((collection, query))
        return feature_collection(raw if collection == "latest-continuous" else list(locations.values()) if collection == "monitoring-locations" else list(series.values()))

    cache = {}
    data = water.fetch_usgs_water("miami-dade", NOW, cache, request)
    assert data["status"] == "ok" and len(calls) == 3
    water.fetch_usgs_water("miami-dade", NOW + timedelta(minutes=30), cache, request)
    assert len(calls) == 4  # Only the latest measurements are fetched again.
    assert calls[0][1]["county_code"] == "086" and calls[0][1]["state_code"] == "12"
    assert "datetime" in calls[0][1]


def test_usgs_metadata_expires_even_when_cached_items_are_read_frequently():
    _, locations, _ = source_rows("miami-dade", NOW)
    sid = next(iter(locations))
    other = "USGS-02286352"
    cache, calls = {}, []

    def request(collection, query):
        calls.append(query["filter"])
        ids = [item for item in (sid, other) if f"'{item}'" in query["filter"]]
        return feature_collection([{**locations[sid], "id": item} for item in ids])

    water.metadata_records("monitoring-locations", [sid], cache, NOW, request)
    water.metadata_records("monitoring-locations", [sid], cache, NOW + timedelta(hours=23), request)
    assert len(calls) == 1
    water.metadata_records("monitoring-locations", [sid, other], cache, NOW + timedelta(hours=23), request)
    assert len(calls) == 2
    water.metadata_records("monitoring-locations", [sid, other], cache, NOW + timedelta(hours=24, minutes=1), request)
    assert len(calls) == 3 and f"'{sid}'" in calls[-1] and f"'{other}'" not in calls[-1]


def test_usgs_pagination_stops_at_cap_and_never_follows_provider_links():
    calls = []

    def request(collection, query):
        calls.append(query)
        return feature_collection([{"id": "row"}], more=True)

    rows, partial = water.pages("latest-continuous", {}, request)
    assert partial and len(rows) == 3 and [query["offset"] for query in calls] == [0, 1, 2]


def test_usgs_missing_metadata_quota_is_partial_not_empty_success():
    from urllib.error import HTTPError
    raw, _, _ = source_rows("miami-dade", NOW)

    def request(collection, query):
        if collection == "latest-continuous":
            return feature_collection(raw)
        raise HTTPError("https://api.waterdata.usgs.gov/", 429, "quota", {}, None)

    data = water.fetch_usgs_water("miami-dade", NOW, {}, request)
    assert data["status"] == "partial" and data["rateLimited"] and data["stations"] == []


def test_usgs_malformed_rows_do_not_create_stations_or_crash():
    def request(collection, query):
        return feature_collection([None, {"properties": []}, {"properties": {"monitoring_location_id": ["invalid"]}}])

    data = water.fetch_usgs_water("broward", NOW, {}, request)
    assert data["status"] == "partial" and data["stations"] == []


def test_usgs_key_is_only_in_server_header(monkeypatch):
    monkeypatch.setenv("USGS_API_KEY", "test-usgs-secret")
    calls = []

    def fake(request, timeout):
        calls.append((request, timeout))
        return BytesIO(json.dumps(feature_collection([])).encode())

    monkeypatch.setattr(water, "urlopen", fake)
    water.request_collection("latest-continuous", {"county_code": "011"})
    request, timeout = calls[0]
    assert keys.usgs() == "test-usgs-secret" and request.get_header("X-api-key") == "test-usgs-secret"
    assert "test-usgs-secret" not in request.full_url and timeout == 12
    assert parse_qs(urlsplit(request.full_url).query)["limit"] == ["500"]


def test_usgs_county_outage_retains_bounded_stale_values_without_extending_time():
    now, fail = [NOW], [False]

    def fetch(county, time, metadata):
        if fail[0] and county == "miami-dade":
            raise OSError("source outage")
        return snapshot(county, time, metadata)

    feed = UsgsWaterFeed(fetch, clock=lambda: now[0], authenticated=lambda: False)
    original = feed.get("miami-dade")
    fail[0] = True
    now[0] += timedelta(hours=1)
    stale = feed.get("miami-dade")
    assert stale["status"] == "stale" and stale["refreshFailed"]
    assert stale["retrievedAt"] == original["retrievedAt"]
    assert feed.get("broward")["status"] == "ok"
    now[0] += timedelta(hours=24)
    old = feed.get("miami-dade")
    assert old["status"] == "unavailable"
    assert all(reading["value"] is None for reading in old["stations"][0]["readings"])


def test_usgs_freshness_depends_on_observation_time_and_caches_match_key_presence():
    for authenticated, minutes in [(False, 60), (True, 15)]:
        feed = UsgsWaterFeed(lambda county, now, meta: snapshot(county, NOW - timedelta(hours=3), meta),
                             clock=lambda: NOW, authenticated=lambda: authenticated)
        data = feed.get("broward")
        assert data["status"] == "stale"
        assert datetime.fromisoformat(data["nextCheckAt"]) == NOW + timedelta(minutes=minutes)


def test_usgs_rate_limit_has_a_one_hour_backoff_and_is_not_empty_success():
    from urllib.error import HTTPError

    calls = []

    def limited(*args):
        calls.append(True)
        raise HTTPError("https://api.waterdata.usgs.gov/", 429, "quota", {}, None)

    feed = UsgsWaterFeed(limited, clock=lambda: NOW, authenticated=lambda: True)
    data = feed.get("miami-dade")
    assert data["status"] == "unavailable" and data["rateLimited"]
    assert datetime.fromisoformat(data["nextCheckAt"]) == NOW + timedelta(hours=1)
    feed.get("miami-dade")
    assert len(calls) == 1


def test_usgs_empty_and_partial_results_remain_distinct():
    empty = UsgsWaterFeed(lambda *args: {"status": "empty", "stations": []}, clock=lambda: NOW)
    partial = UsgsWaterFeed(lambda *args: {"status": "partial", "stations": []}, clock=lambda: NOW)
    assert empty.get("broward")["status"] == "empty"
    assert partial.get("broward")["status"] == "partial"


def test_usgs_api_has_both_counties_and_never_exposes_optional_key(server, monkeypatch):
    from urllib.request import urlopen
    from urllib.error import HTTPError

    monkeypatch.setenv("USGS_API_KEY", "usgs-test-secret")
    for county in ("miami-dade", "broward"):
        with urlopen(f"{server}/api/usgs-water?county={county}") as response:
            raw = response.read().decode()
        data = json.loads(raw)
        assert data["county"] == county and data["status"] == "ok"
        assert "usgs-test-secret" not in raw
    with pytest.raises(HTTPError) as error:
        urlopen(f"{server}/api/usgs-water?county=unknown")
    assert error.value.code == 400

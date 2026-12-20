"""Offline NOAA identity, quality, freshness, cache and county-isolation checks."""

import copy
import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

import app
import noaa_water
from fakes.noaa_water import observation_response
from noaa_water_feed import NoaaWaterFeed

NOW = datetime(2026, 12, 20, 15, 36, tzinfo=timezone.utc)


@pytest.mark.parametrize("county,station", [("miami-dade", "8723214"), ("broward", "8722956")])
def test_noaa_readings_use_verified_stations_and_explicit_reference(county, station):
    calls = []

    def fetch(sid):
        calls.append(sid)
        return observation_response(sid, NOW)

    feed = NoaaWaterFeed(fetch, clock=lambda: NOW)
    data = feed.get(county)
    assert data["status"] == "ok"
    row = data["stations"][0]
    assert row["id"] == station and row["county"] == county
    assert row["observation"]["units"] == "m" and row["observation"]["datum"] == "MLLW"
    assert row["observation"]["observedAt"] == NOW.isoformat()
    assert row["observation"]["quality"] == "preliminary"
    assert feed.get(county) == data and calls == [station]


@pytest.mark.parametrize("mutation", [
    {"v": "nan"}, {"v": "inf"}, {"v": True}, {"v": ""}, {"q": "unknown"}, {"f": "0,0"},
    {"t": "2026-12-20 15:42"}, {"t": "invalid"},
])
def test_noaa_invalid_observations_never_become_readings(mutation):
    body = observation_response("8723214", NOW)
    body["data"][0].update(mutation)
    feed = NoaaWaterFeed(lambda sid: body, clock=lambda: NOW)
    row = feed.get("miami-dade")["stations"][0]
    assert row["observation"] is None and row["status"] == "unavailable"


@pytest.mark.parametrize("body", [{"error": {"message": "outage"}}, {"metadata": []},
    {"metadata": {"id": "8722956"}, "data": []}])
def test_noaa_errors_and_mismatched_stations_do_not_become_empty_success(body):
    with pytest.raises(ValueError):
        noaa_water.normalize_observation(body, "8723214", NOW)


def test_noaa_empty_data_is_distinct_from_an_outage():
    body = observation_response("8723214", NOW)
    body["data"] = []
    feed = NoaaWaterFeed(lambda sid: body, clock=lambda: NOW)
    assert feed.get("miami-dade")["status"] == "empty"


def test_noaa_flags_and_verified_quality_are_preserved_with_negative_heights():
    body = observation_response("8723214", NOW)
    body["data"][0].update(v="-0.200", q="v", f="1,0,0,0")
    observation = noaa_water.normalize_observation(body, "8723214", NOW)
    assert observation["value"] == -0.2 and observation["quality"] == "verified"
    assert observation["qualityFlagged"] and observation["flags"] == [1, 0, 0, 0]


def test_noaa_outage_keeps_bounded_stale_reading_and_other_county_works():
    now = [NOW]
    failed = [False]

    def fetch(station):
        if station == "8723214" and failed[0]:
            raise OSError("outage")
        return observation_response(station, now[0])

    feed = NoaaWaterFeed(fetch, clock=lambda: now[0])
    original = copy.deepcopy(feed.get("miami-dade"))
    failed[0] = True
    now[0] += timedelta(minutes=7)
    stale = feed.get("miami-dade")
    assert stale["status"] == "stale" and stale["retrievedAt"] == original["retrievedAt"]
    assert stale["stations"][0]["refreshFailed"]
    assert feed.get("broward")["status"] == "ok"
    now[0] += timedelta(hours=2)
    gone = feed.get("miami-dade")
    assert gone["status"] == "unavailable" and gone["stations"][0]["observation"] is None
    assert gone["stations"][0]["id"] == "8723214"  # The verified station still exists.


def test_noaa_observation_age_is_not_extended_by_retrieval():
    feed = NoaaWaterFeed(lambda sid: observation_response(sid, NOW), clock=lambda: NOW + timedelta(minutes=31))
    assert feed.get("miami-dade")["status"] == "stale"


def test_noaa_request_fixes_product_datum_units_and_timezone(monkeypatch):
    from io import BytesIO
    from urllib.parse import parse_qs, urlsplit

    requests = []

    def fake(request, timeout):
        requests.append((request, timeout))
        return BytesIO(json.dumps(observation_response("8723214", NOW)).encode())

    monkeypatch.setattr(noaa_water, "urlopen", fake)
    noaa_water.fetch_observation("8723214")
    request, timeout = requests[0]
    query = parse_qs(urlsplit(request.full_url).query)
    assert query["date"] == ["latest"] and query["product"] == ["water_level"]
    assert query["datum"] == ["MLLW"] and query["units"] == ["metric"] and query["time_zone"] == ["gmt"]
    assert timeout == 10


def test_noaa_api_has_both_counties_without_municipality_and_rejects_unknown(server):
    for county in ("miami-dade", "broward"):
        with urlopen(f"{server}/api/noaa-water?county={county}") as response:
            body = json.load(response)
        assert body["county"] == county and body["status"] == "ok"
    with pytest.raises(HTTPError) as error:
        urlopen(f"{server}/api/noaa-water?county=unknown")
    assert error.value.code == 400

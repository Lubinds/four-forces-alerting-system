"""Tide predictions remain separate from measured water levels, completely offline."""

import json
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

import app
import noaa_predictions
from fakes.noaa_water import observation_response, prediction_response
from noaa_prediction_feed import NoaaPredictionFeed
from noaa_water_feed import NoaaWaterFeed

NOW = datetime(2026, 12, 20, 16, 0, tzinfo=timezone.utc)
END = NOW + timedelta(hours=24)


@pytest.mark.parametrize("county,station", [("miami-dade", "8723214"), ("broward", "8722956")])
def test_predictions_are_sorted_upcoming_and_in_the_same_reference(county, station):
    calls = []

    def fetch(sid, start, end):
        calls.append((sid, start, end))
        return prediction_response(sid, start, end)

    feed = NoaaPredictionFeed(fetch, clock=lambda: NOW)
    data = feed.get(county)
    assert data["stationId"] == station and data["status"] == "ok"
    assert data["units"] == "m" and data["datum"] == "MLLW"
    assert [event["type"] for event in data["events"]] == ["high", "low", "high", "low"]
    assert data["events"][1]["value"] < 0
    assert data["validThrough"] == END.isoformat()
    assert feed.get(county) == data and calls == [(station, NOW, END)]


@pytest.mark.parametrize("change", [{"v": "nan"}, {"v": True}, {"v": "inf"}, {"type": "unknown"},
    {"t": "bad"}, {"t": "2026-12-19 15:00"}, {"t": "2026-12-22 16:00"}])
def test_invalid_prediction_events_do_not_become_usable_data(change):
    body = prediction_response("8723214", NOW, END)
    body["predictions"][0].update(change)
    feed = NoaaPredictionFeed(lambda *args: body, clock=lambda: NOW)
    assert feed.get("miami-dade")["status"] == "unavailable"


@pytest.mark.parametrize("body", [{"error": {"message": "outage"}}, {"predictions": "bad"},
    {"predictions": [], "metadata": {"id": "8722956"}}])
def test_prediction_errors_and_identity_mismatch_are_not_empty_success(body):
    with pytest.raises(ValueError):
        noaa_predictions.normalize_predictions(body, "8723214", NOW, END)


def test_predictions_deduplicate_identical_events_and_reject_conflicting_ones():
    body = prediction_response("8723214", NOW, END)
    body["predictions"].append(body["predictions"][0].copy())
    assert len(noaa_predictions.normalize_predictions(body, "8723214", NOW, END)) == 4
    body["predictions"][-1]["v"] = "9.000"
    with pytest.raises(ValueError):
        noaa_predictions.normalize_predictions(body, "8723214", NOW, END)


def test_prediction_refresh_failure_is_bounded_and_does_not_extend_event_time():
    now = [NOW]
    fail = [False]

    def fetch(sid, start, end):
        if fail[0]:
            raise OSError("outage")
        return prediction_response(sid, start, end)

    feed = NoaaPredictionFeed(fetch, clock=lambda: now[0])
    original = feed.get("miami-dade")
    fail[0] = True
    now[0] += timedelta(hours=3)
    stale = feed.get("miami-dade")
    assert stale["status"] == "stale" and stale["refreshFailed"]
    assert len(stale["events"]) == 3 and stale["retrievedAt"] == original["retrievedAt"]
    now[0] += timedelta(hours=4)
    gone = feed.get("miami-dade")
    assert gone["status"] == "unavailable" and gone["events"] == []


def test_predictions_remove_past_events_even_when_cached_and_distinguish_empty():
    now = [NOW]

    def early_tide(station, start, end):
        body = prediction_response(station, start, end)
        body["predictions"][0]["t"] = (start + timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M")
        return body

    feed = NoaaPredictionFeed(early_tide, clock=lambda: now[0])
    feed.get("miami-dade")
    now[0] += timedelta(minutes=15)
    assert len(feed.get("miami-dade")["events"]) == 3
    empty = NoaaPredictionFeed(lambda *args: {"predictions": []}, clock=lambda: NOW)
    assert empty.get("broward")["status"] == "empty"


def test_prediction_outage_is_independent_of_other_county_and_observations():
    def fetch(station, start, end):
        if station == "8722956":
            raise OSError("Broward outage")
        return prediction_response(station, start, end)

    tides = NoaaPredictionFeed(fetch, clock=lambda: NOW)
    water = NoaaWaterFeed(lambda sid: observation_response(sid, NOW), clock=lambda: NOW)
    assert tides.get("broward")["status"] == "unavailable"
    assert tides.get("miami-dade")["status"] == "ok"
    assert water.get("broward")["status"] == "ok"


def test_prediction_request_fixes_station_reference_window_and_high_low_interval(monkeypatch):
    from io import BytesIO
    from urllib.parse import parse_qs, urlsplit

    requests = []

    def fake(request, timeout):
        requests.append((request, timeout))
        return BytesIO(json.dumps(prediction_response("8723214", NOW, END)).encode())

    monkeypatch.setattr(noaa_predictions, "urlopen", fake)
    noaa_predictions.fetch_predictions("8723214", NOW, END)
    request, timeout = requests[0]
    query = parse_qs(urlsplit(request.full_url).query)
    assert query["product"] == ["predictions"] and query["interval"] == ["hilo"]
    assert query["station"] == ["8723214"] and query["units"] == ["metric"]
    assert query["datum"] == ["MLLW"] and query["time_zone"] == ["gmt"]
    assert query["begin_date"] == ["20261220 16:00"] and query["end_date"] == ["20261221 16:00"]
    assert timeout == 10


def test_prediction_endpoint_has_both_counties_without_municipality_and_rejects_unknown(server):
    for county in ("miami-dade", "broward"):
        with urlopen(f"{server}/api/noaa-tides?county={county}") as response:
            data = json.load(response)
        assert data["county"] == county and data["status"] == "ok" and len(data["events"]) == 4
    with pytest.raises(HTTPError) as error:
        urlopen(f"{server}/api/noaa-tides?county=unknown")
    assert error.value.code == 400

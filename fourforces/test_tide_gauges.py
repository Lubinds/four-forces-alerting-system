"""NWS tide gauges: the NWS's own flood category, honest times, and one cached request. Always offline."""

import json
from datetime import datetime, timedelta, timezone
from urllib.request import urlopen

import pytest

from fakes.tide_gauges import gauge_response
from tide_gauge_feed import TideGaugeFeed
from tide_gauges import GAUGES, normalize_gauges

NOW = datetime(2026, 12, 24, 5, 0, tzinfo=timezone.utc)


def test_each_gauge_keeps_the_nws_category_and_our_own_position():
    body = gauge_response(NOW, {"HLIF1": "minor"})
    body["gauges"][-1].update(longitude=-80.11667)  # The feed's wrong Virginia Key position.
    body["gauges"].append({**body["gauges"][0], "lid": "GBPF1"})  # Monroe County: not ours.
    gauges = {gauge["id"]: gauge for gauge in normalize_gauges(body, NOW)}
    assert set(gauges) == set(GAUGES) and len(gauges) == 10
    assert gauges["HLIF1"]["reading"] == {"category": "minor", "heightFt": 1.4, "datum": "MHHW",
                                          "observedAt": "2026-12-24T04:50:00+00:00"}
    assert gauges["VAKF1"]["lon"] == -80.1618


@pytest.mark.parametrize("change", [
    {"floodCategory": "not_defined"}, {"floodCategory": "out_of_service"}, {"floodCategory": None}, {"primary": -999},
    {"primary": "high"}, {"primary": float("nan")}, {"primaryUnit": "m"}, {"validTime": "0001-01-01T00:00:00Z", "primary": -999},
    {"validTime": "2026-12-24T06:00:00Z"}, {"validTime": "soon"}, {"validTime": None},
])
def test_an_unusable_reading_is_missing_never_below_flood_stage(change):
    body = gauge_response(NOW)
    body["gauges"][0]["status"]["observed"].update(change)
    first, second, *_ = normalize_gauges(body, NOW)
    assert first["reading"] is None and second["reading"]["category"] == "no_flooding"


@pytest.mark.parametrize("body", [None, [], {}, {"gauges": None}, {"gauges": []}, {"gauges": [{"lid": "OTHER"}, None]}])
def test_a_response_without_our_gauges_is_a_failure(body):
    with pytest.raises(ValueError):
        normalize_gauges(body, NOW)


def test_one_request_is_reused_and_a_failure_keeps_the_old_readings_with_their_time():
    clock, calls, down = [NOW], [], []

    def fetch():
        calls.append(1)
        if down:
            raise OSError("NWS down")
        return gauge_response(NOW)

    feed = TideGaugeFeed(fetch, clock=lambda: clock[0])
    first = feed.get()
    assert feed.get()["gauges"] == first["gauges"] and first["status"] == "ok" and len(calls) == 1
    down.append(True)
    clock[0] += timedelta(minutes=7)
    stale = feed.get()
    assert stale["status"] == "stale" and stale["gauges"] == first["gauges"] and len(calls) == 2
    feed.get()
    assert len(calls) == 2  # No retry within the minute.
    down.clear()
    clock[0] += timedelta(minutes=1)
    assert feed.get()["status"] == "ok"


def test_an_outage_still_lists_the_gauges_without_readings():
    def fetch():
        raise OSError("NWS down")

    data = TideGaugeFeed(fetch, clock=lambda: NOW).get()
    assert data["status"] == "unavailable" and len(data["gauges"]) == 10
    assert all(gauge["reading"] is None for gauge in data["gauges"])


def test_the_api_serves_every_gauge(server, no_live_tide_gauges):
    no_live_tide_gauges["DRFF1"] = "action"
    with urlopen(f"{server}/api/tide-gauges", timeout=5) as response:
        data = json.load(response)
    assert data["status"] == "ok" and len(data["gauges"]) == 10
    assert next(gauge for gauge in data["gauges"] if gauge["id"] == "DRFF1")["reading"]["category"] == "action"

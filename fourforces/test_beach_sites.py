"""Beach water quality pins: Florida Healthy Beaches sampling sites, never test results."""

import io
import json
from datetime import datetime, timedelta, timezone

import pytest

import beach_site_feed
from beach_site_feed import BeachSiteFeed, beach_site
from fakes.beach_sites import beach_rows, row

NOW = datetime(2026, 12, 19, 22, 0, tzinfo=timezone.utc)


def test_each_county_keeps_only_its_own_sites():
    feed = BeachSiteFeed(beach_rows, clock=lambda: NOW)
    dade, broward = feed.get("miami-dade"), feed.get("broward")
    assert dade["status"] == broward["status"] == "ok"
    assert [site["name"] for site in dade["sites"]] == ["HAULOVER BEACH SOUTH"]
    assert [site["name"] for site in broward["sites"]] == ["BAHIA MAR"]
    site = dade["sites"][0]
    assert site == {"id": "FL329130", "name": "HAULOVER BEACH SOUTH", "lat": 25.90283093, "lon": -80.12177588,
                    "url": site["url"]}
    assert site["url"].startswith("https://www.floridahealth.gov/")
    assert "result" not in json.dumps(dade).lower()  # The source has no results, so the answer has none either.


@pytest.mark.parametrize("bad", [
    row("Dade", "ELSEWHERE", 27.9, -82.8, "FL1"),  # Outside Miami-Dade.
    row("Dade", "NO COORDINATES", None, None, "FL2"),
    row("Dade", "", 25.9, -80.12, "FL3"),  # No name.
    row("Dade", "OTHER HOST", 25.9, -80.12, "FL4", link="https://example.com/beach"),
    row("Dade", "PLAIN HTTP", 25.9, -80.12, "FL5", link="http://www.floridahealth.gov/beach"),
    row("Monroe", "KEY WEST", 24.55, -81.8, "FL6"),
])
def test_unusable_rows_are_dropped(bad):
    assert beach_site(bad, "miami-dade") is None


def test_a_failed_refresh_keeps_the_last_sites_as_stale_and_retries():
    clock = {"now": NOW, "fail": False, "calls": 0}

    def fetch():
        clock["calls"] += 1
        if clock["fail"]:
            raise TimeoutError("layer down")
        return beach_rows()

    feed = BeachSiteFeed(fetch, clock=lambda: clock["now"])
    assert feed.get("broward")["status"] == "ok"
    clock["now"] += timedelta(hours=23)
    feed.get("broward")
    assert clock["calls"] == 1  # Sites are kept for a day.
    clock["now"] += timedelta(hours=2)
    clock["fail"] = True
    stale = feed.get("broward")
    assert stale["status"] == "stale" and len(stale["sites"]) == 1 and clock["calls"] == 2
    assert BeachSiteFeed(fetch, clock=lambda: NOW).get("broward") == {
        "county": "broward", "source": beach_site_feed.SOURCE, "status": "unavailable", "sites": [], "retrievedAt": None}


def test_the_default_fetch_asks_only_for_active_sites_in_both_counties(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"], seen["timeout"] = request.full_url, timeout
        return io.BytesIO(json.dumps({"features": [{"attributes": r} for r in beach_rows()]}).encode())

    monkeypatch.setattr(beach_site_feed, "urlopen", fake_urlopen)
    assert beach_site_feed.fetch_beach_sites() == beach_rows()
    assert seen["url"].startswith(beach_site_feed.SOURCE + "/query?")
    assert "Active%3D%27Yes%27" in seen["url"] and "Dade" in seen["url"] and "Broward" in seen["url"]
    monkeypatch.setattr(beach_site_feed, "urlopen", lambda request, timeout: io.BytesIO(b'{"error": {"code": 400}}'))
    with pytest.raises(ValueError):
        beach_site_feed.fetch_beach_sites()

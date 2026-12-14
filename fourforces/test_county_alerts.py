"""Offline county feed checks with compact, synthetic NWS GeoJSON."""

import io
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

import brief

CITY = brief.load_city()
NOW = datetime(2026, 12, 14, 18, tzinfo=timezone.utc)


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
    sources = brief.nws_sources(CITY, "storms", props, now=NOW, first_id=1)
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


@pytest.mark.parametrize("bad", [None, {}, {"features": None}, {"features": [None]}, {"features": [{}]}])
def test_malformed_feed_is_not_an_empty_success(monkeypatch, bad):
    serve(monkeypatch, bad)
    with pytest.raises(ValueError, match="NWS"):
        brief.fetch_county_nws_features(CITY["county"])


def test_empty_county_feed(monkeypatch):
    serve(monkeypatch, {"type": "FeatureCollection", "features": []})
    assert brief.fetch_county_nws_features(CITY["county"]) == []

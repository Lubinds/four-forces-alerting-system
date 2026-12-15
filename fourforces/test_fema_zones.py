"""Offline FEMA viewport and cache checks."""

import io
import json
from urllib.parse import parse_qs, urlsplit

import pytest

import fema_zones as fema


def test_zone_query_scopes_caches_and_validates_polygons(monkeypatch):
    calls = []

    def upstream(url, timeout):
        query = parse_qs(urlsplit(url).query)
        calls.append(query)
        fips = "12011" if "'12011%'" in query["where"][0] else "12086"
        valid = {"type": "Feature", "properties": {"DFIRM_ID": f"{fips}C", "FLD_ZONE": "AE"},
                 "geometry": {"type": "Polygon", "coordinates": [
                     [[-80.21, 26.10], [-80.18, 26.10], [-80.18, 26.13], [-80.21, 26.10]]
                 ]}}
        foreign = {**valid, "properties": {"DFIRM_ID": "99999C"}}
        payload = {"type": "FeatureCollection", "features": [valid, {**valid, "geometry": None}, foreign]}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(fema, "urlopen", upstream)
    monkeypatch.setattr(fema.time, "time", lambda: 900)
    fema._fetch_polygons.cache_clear()
    bounds = fema.viewport("-80.2207,26.1,-80.17,26.1356")
    assert bounds == (-80.221, 26.1, -80.17, 26.136)
    result = fema.flood_zones("broward", bounds)
    assert result["status"] == "partial"
    assert [f["properties"]["zone"] for f in result["features"]] == ["AE"]
    assert fema.flood_zones("broward", bounds) == result and len(calls) == 1
    assert fema.flood_zones("miami-dade", bounds)["features"][0]["properties"]["dfirm"] == "12086C"
    assert calls[-1]["where"] == ["DFIRM_ID LIKE '12086%'"]
    assert fema.flood_zones("broward", (-81, 25, -79, 27))["status"] == "zoom_in"
    assert len(calls) == 2
    fema._fetch_polygons.cache_clear()


@pytest.mark.parametrize("bounds", ["", "nan,25,-80,26", "-80,26,-81,25", "-181,25,-80,26"])
def test_invalid_viewport(bounds):
    with pytest.raises(ValueError):
        fema.viewport(bounds)

"""Offline FEMA viewport and cache checks."""

import io
import json
from urllib.parse import parse_qs, urlsplit

import pytest
from shapely.geometry import Point, shape as parse_shape

import fema_zones as fema


def test_zone_query_scopes_caches_and_validates_polygons(monkeypatch):
    calls = []

    def upstream(url, timeout):
        query = parse_qs(urlsplit(url).query)
        calls.append(query)
        fips = "12011" if "'12011%'" in query["where"][0] else "12086"
        valid = {"type": "Feature", "properties": {"DFIRM_ID": f"{fips}C", "FLD_ZONE": "AE", "SFHA_TF": "T"},
                 "geometry": {"type": "Polygon", "coordinates": [
                     [[-80.21, 26.10], [-80.18, 26.10], [-80.18, 26.13], [-80.21, 26.10]]
                 ]}}
        foreign = {**valid, "properties": {"DFIRM_ID": "99999C"}}
        # Zone types the map does not show are skipped without marking the view partial.
        hidden = [{**valid, "properties": {**valid["properties"], "FLD_ZONE": zone, "SFHA_TF": "F"}} for zone in ("X", "D")]
        water = {**valid, "properties": {**valid["properties"], "FLD_ZONE": "OPEN WATER", "SFHA_TF": "F"}}
        # A bowtie, as FEMA's simplification sometimes returns, is repaired rather than lost.
        bowtie = {**valid, "geometry": {"type": "Polygon", "coordinates": [
            [[-80.21, 26.10], [-80.18, 26.13], [-80.21, 26.13], [-80.18, 26.10], [-80.21, 26.10]]]}}
        payload = {"type": "FeatureCollection", "features": [valid, {**valid, "geometry": None}, foreign, *hidden, water, bowtie]}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(fema, "urlopen", upstream)
    monkeypatch.setattr(fema.time, "time", lambda: 900)
    fema._fetch_polygons.cache_clear()
    bounds = fema.viewport("-80.2207,26.1,-80.17,26.1356")
    assert bounds == (-80.221, 26.1, -80.17, 26.136)
    result = fema.flood_zones("broward", bounds)
    assert result["status"] == "partial"
    assert [f["properties"]["zone"] for f in result["features"]] == ["AE", "OPEN WATER", "AE"]
    assert fema.flood_zones("broward", bounds) == result and len(calls) == 1
    assert fema.flood_zones("miami-dade", bounds)["features"][0]["properties"]["dfirm"] == "12086C"
    assert calls[-1]["where"] == ["DFIRM_ID LIKE '12086%' AND (SFHA_TF='T' OR FLD_ZONE='OPEN WATER')"]
    assert fema.flood_zones("broward", (-81, 25, -79, 27))["status"] == "zoom_in"
    assert len(calls) == 2
    fema._fetch_polygons.cache_clear()


@pytest.mark.parametrize("bounds", ["", "nan,25,-80,26", "-80,26,-81,25", "-181,25,-80,26"])
def test_invalid_viewport(bounds):
    with pytest.raises(ValueError):
        fema.viewport(bounds)


@pytest.mark.parametrize(("county", "study", "panel", "epoch", "effective"), [
    ("miami-dade", "12086C", "12086C0317L", 1252627200000, "2009-09-11"),
    ("broward", "12011C", "12011C0557J", 1722384000000, "2024-07-31"),
])
def test_firm_panels_return_official_dates_scoped_to_the_clicked_point(monkeypatch, county, study, panel, epoch, effective):
    requests = []

    def upstream(url, timeout):
        location = urlsplit(url)
        assert location.path.endswith("/3/query")
        requests.append(parse_qs(location.query))
        record = {"DFIRM_ID": study, "FIRM_PAN": panel, "EFF_DATE": epoch}
        return io.BytesIO(json.dumps({"features": [
            {"attributes": record}, {"attributes": record},  # The same panel can be duplicated.
            {"attributes": {"DFIRM_ID": study, "FIRM_PAN": "undated"}},
            {"attributes": {**record, "DFIRM_ID": "99999C", "FIRM_PAN": "outside"}},
        ]}).encode())

    monkeypatch.setattr(fema, "urlopen", upstream)
    fema._fetch_panels.cache_clear()
    point = fema.map_point("-80.129,25.788")
    try:
        result = fema.firm_panels(county, point)
        assert result["panels"] == [{"id": panel, "effectiveDate": effective}, {"id": "undated", "effectiveDate": None}]
        assert result["source"].endswith("/3") and result["status"] == "ok"
        assert requests == [{
            "where": [f"DFIRM_ID LIKE '{study[:5]}%'"], "geometry": ["-80.129,25.788"], "geometryType": ["esriGeometryPoint"],
            "inSR": ["4326"], "spatialRel": ["esriSpatialRelIntersects"], "returnGeometry": ["false"],
            "outFields": ["DFIRM_ID,FIRM_PAN,EFF_DATE"], "resultRecordCount": ["10"], "f": ["json"],
        }]
        assert fema.firm_panels(county, point) == result and len(requests) == 1
    finally:
        fema._fetch_panels.cache_clear()


@pytest.mark.parametrize(("county", "fips", "x", "y"), [
    ("miami-dade", "12086", -80.13, 25.79), ("broward", "12011", -80.14, 26.12),
])
def test_a11_preserves_parts_and_holes_and_refreshes_changed_coverage(monkeypatch, county, fips, x, y):
    now = [899.0]
    calls = []

    def ring(west, south, east, north):
        return [[west, south], [east, south], [east, north], [west, north], [west, south]]

    shell = ring(x, y, x + .02, y + .02)
    hole = ring(x + .005, y + .005, x + .015, y + .015)
    second = ring(x + .025, y, x + .030, y + .02)
    shape = {"type": "MultiPolygon", "coordinates": [[shell, hole], [second]]}
    malformed = {"type": "Polygon", "coordinates": [shell[:-1]]}

    def feature(version, geometry):
        return {"type": "Feature", "properties": {"DFIRM_ID": f"{fips}C",
            "FLD_AR_ID": f"{fips}C_{version}", "FLD_ZONE": "AE" if version == "first" else "VE", "SFHA_TF": "T"},
            "geometry": geometry}

    revisions = iter([
        [feature("first", shape), feature("invalid", malformed)],
        [feature("second", shape)],
        [],
    ])

    def fetch(url, timeout):
        query = parse_qs(urlsplit(url).query)
        assert query["where"] == [f"DFIRM_ID LIKE '{fips}%' AND {fema.ZONE_FILTER}"]
        calls.append(query)
        return io.BytesIO(json.dumps({"type": "FeatureCollection", "features": next(revisions)}).encode())

    monkeypatch.setattr(fema, "urlopen", fetch)
    monkeypatch.setattr(fema.time, "time", lambda: now[0])
    fema._fetch_polygons.cache_clear()
    try:
        bounds = fema.viewport(f"{x-.01},{y-.01},{x+.04},{y+.04}")
        first = fema.flood_zones(county, bounds)
        assert first["status"] == "partial" and first["refreshAfterMs"] == 1000
        assert len(first["features"]) == 1
        assert first["features"][0]["geometry"] == shape
        lon, lat = first["features"][0]["properties"]["point"]
        assert parse_shape(shape).contains(Point(lon, lat))
        assert fema.flood_zones(county, bounds) == first and len(calls) == 1
        now[0] += 1
        second_revision = fema.flood_zones(county, bounds)
        assert second_revision["status"] == "ok"
        assert [f["properties"]["zone"] for f in second_revision["features"]] == ["VE"]
        assert [f["properties"]["id"] for f in second_revision["features"]] == [f"{fips}C_second"]
        now[0] += 300
        empty = fema.flood_zones(county, bounds)
        assert empty["status"] == "empty" and empty["features"] == [] and len(calls) == 3
    finally:
        fema._fetch_polygons.cache_clear()

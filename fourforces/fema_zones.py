"""Bounded viewport queries for FEMA's effective flood hazard polygons."""

import json
import math
import time
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import urlopen

if __package__:
    from .counties import COUNTY_FIPS
    from .flood_alerts import warning_geometry
else:
    from counties import COUNTY_FIPS
    from flood_alerts import warning_geometry

SOURCE = "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28"
MAX_SPAN = 0.45  # Degrees. Large county views prompt the user to zoom in.
PAGE_SIZE = 350
MAX_PAYLOAD = 8 * 1024 * 1024


def viewport(raw: str) -> tuple[float, float, float, float]:
    """Parse WGS84 bounds and round outward so nearby views can share a cache entry."""
    west, south, east, north = map(float, raw.split(","))
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("Expected west,south,east,north bounds")
    factor = 1000
    return (math.floor(west * factor) / factor, math.floor(south * factor) / factor,
            math.ceil(east * factor) / factor, math.ceil(north * factor) / factor)


@lru_cache(maxsize=48)
def _fetch_polygons(fips: str, bounds: tuple[float, ...], time_bucket: int) -> dict:
    # The time bucket expires cached views even when FEMA updates the source layer in place.
    query = urlencode({
        "where": f"DFIRM_ID LIKE '{fips}%'",
        "geometry": ",".join(map(str, bounds)),
        "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "DFIRM_ID,FLD_AR_ID,FLD_ZONE,ZONE_SUBTY,SFHA_TF",
        "returnGeometry": "true", "geometryPrecision": 5, "maxAllowableOffset": 0.0001,
        "resultRecordCount": PAGE_SIZE,
        "f": "geojson",
    })
    with urlopen(f"{SOURCE}/query?{query}", timeout=12) as response:
        body = response.read(MAX_PAYLOAD + 1)
    if len(body) > MAX_PAYLOAD:
        return {"status": "zoom_in", "features": []}
    payload = json.loads(body)
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection" or "error" in payload:
        raise ValueError("FEMA returned an invalid feature collection")
    rows = payload.get("features")
    if not isinstance(rows, list):
        raise ValueError("FEMA returned an invalid feature list")
    metadata = payload.get("properties") or {}
    partial = len(rows) >= PAGE_SIZE or payload.get("exceededTransferLimit") is True or (
        isinstance(metadata, dict) and metadata.get("exceededTransferLimit") is True
    )
    features = []
    for row in rows[:PAGE_SIZE]:
        if not isinstance(row, dict):
            partial = True
            continue
        geometry = warning_geometry(row.get("geometry"))
        properties = row.get("properties")
        dfirm = properties.get("DFIRM_ID") if isinstance(properties, dict) else None
        if geometry is None or not isinstance(dfirm, str) or not dfirm.startswith(fips):
            partial = True
            continue
        features.append({"type": "Feature", "geometry": geometry, "properties": {
            "id": properties.get("FLD_AR_ID"),
            "zone": properties.get("FLD_ZONE"),
            "subtype": properties.get("ZONE_SUBTY"),
            "dfirm": dfirm,
            "sfha": properties.get("SFHA_TF"),
        }})
    return {"status": "partial" if partial else "ok" if features else "empty", "features": features}


def flood_zones(county: str, bounds: tuple[float, ...]) -> dict:
    west, south, east, north = bounds
    if east - west > MAX_SPAN or north - south > MAX_SPAN:
        return {"status": "zoom_in", "features": []}
    return _fetch_polygons(COUNTY_FIPS[county], bounds, int(time.time()) // 300)

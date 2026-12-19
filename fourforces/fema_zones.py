"""Bounded viewport queries for FEMA's effective flood hazard polygons."""

import json
import math
import time
from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely.geometry import mapping, shape

if __package__:
    from .counties import COUNTY_FIPS
    from .flood_alerts import validated_polygon
else:
    from counties import COUNTY_FIPS
    from flood_alerts import validated_polygon

NFHL = "https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer"
SOURCE = f"{NFHL}/28"
PANEL_SOURCE = f"{NFHL}/3"
MAX_SPAN = 0.45  # Degrees. Large county views prompt the user to zoom in.
PAGE_SIZE = 350
MAX_PAYLOAD = 8 * 1024 * 1024
CACHE_SECONDS = 300
# The map shows high-risk zones (A and V families) and open water only. Moderate, minimal,
# undetermined, unmapped and unrecognized zones are left out of the data and the legend.
ZONE_FILTER = "(SFHA_TF='T' OR FLD_ZONE='OPEN WATER')"


def repaired(geometry):
    """Validate a zone; if simplification made it self-intersect, repair it instead of losing the area."""
    validated = validated_polygon(geometry)
    if validated is not None:
        return validated
    # Repair only crossed edges: a ring that is not closed or too short stays rejected.
    try:
        kind, coordinates = geometry["type"], geometry["coordinates"]
        polygons = [coordinates] if kind == "Polygon" else coordinates if kind == "MultiPolygon" else []
        rings = [ring for polygon in polygons for ring in polygon]
        if not rings or any(len(ring) < 4 or ring[0] != ring[-1] for ring in rings):
            return None
    except (KeyError, TypeError):
        return None
    try:
        fixed = shape(geometry).buffer(0)
    except Exception:  # noqa: BLE001  Unreadable geometry is dropped by the caller.
        return None
    if fixed.is_empty or fixed.geom_type not in ("Polygon", "MultiPolygon"):
        return None
    return validated_polygon(json.loads(json.dumps(mapping(fixed))))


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
        "where": f"DFIRM_ID LIKE '{fips}%' AND {ZONE_FILTER}",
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
        validated = repaired(row.get("geometry"))
        properties = row.get("properties")
        dfirm = properties.get("DFIRM_ID") if isinstance(properties, dict) else None
        if validated is None or not isinstance(dfirm, str) or not dfirm.startswith(fips):
            partial = True
            continue
        if properties.get("SFHA_TF") != "T" and properties.get("FLD_ZONE") != "OPEN WATER":
            continue  # A zone type the map does not show.
        geometry, polygon = validated
        anchor = polygon.representative_point()
        features.append({"type": "Feature", "geometry": geometry, "properties": {
            "id": properties.get("FLD_AR_ID"),
            "zone": properties.get("FLD_ZONE"),
            "subtype": properties.get("ZONE_SUBTY"),
            "dfirm": dfirm,
            "sfha": properties.get("SFHA_TF"),
            "point": [anchor.x, anchor.y],
        }})
    return {"status": "partial" if partial else "ok" if features else "empty", "features": features}


def flood_zones(county: str, bounds: tuple[float, ...]) -> dict:
    west, south, east, north = bounds
    if east - west > MAX_SPAN or north - south > MAX_SPAN:
        return {"status": "zoom_in", "features": []}
    now = time.time()
    bucket = int(now) // CACHE_SECONDS
    data = _fetch_polygons(COUNTY_FIPS[county], bounds, bucket)
    return {**data, "refreshAfterMs": max(1000, math.ceil(((bucket + 1) * CACHE_SECONDS - now) * 1000))}


def map_point(raw: str) -> tuple[float, float]:
    """Read a longitude and latitude in WGS84 for a FIRM panel lookup."""
    lon, lat = map(float, raw.split(","))
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("Expected longitude,latitude")
    return lon, lat


def _effective_date(value) -> str | None:
    # ArcGIS date fields are epoch milliseconds. A panel date has no local time component.
    if type(value) not in (float, int):
        return None
    try:
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).date().isoformat()
    except (ValueError, OverflowError, OSError):
        return None


@lru_cache(maxsize=128)
def _fetch_panels(fips: str, point: tuple[float, float], time_bucket: int) -> dict:
    query = urlencode({
        "where": f"DFIRM_ID LIKE '{fips}%'",
        "geometry": ",".join(map(str, point)),
        "geometryType": "esriGeometryPoint", "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects", "returnGeometry": "false",
        "outFields": "DFIRM_ID,FIRM_PAN,EFF_DATE", "resultRecordCount": 10, "f": "json",
    })
    with urlopen(f"{PANEL_SOURCE}/query?{query}", timeout=10) as response:
        body = response.read(32769)
    if len(body) > 32768:
        raise ValueError("FEMA panel response exceeded its size limit")
    data = json.loads(body)
    if not isinstance(data, dict) or "error" in data or not isinstance(data.get("features"), list):
        raise ValueError("FEMA returned an invalid panel response")
    panels = []
    seen = set()
    for row in data["features"][:10]:
        attrs = row.get("attributes") if isinstance(row, dict) else None
        if not isinstance(attrs, dict):
            continue
        panel, study = attrs.get("FIRM_PAN"), attrs.get("DFIRM_ID")
        if not isinstance(panel, str) or not panel.strip() or not isinstance(study, str) or not study.startswith(fips):
            continue
        effective = _effective_date(attrs.get("EFF_DATE"))
        if (panel, effective) not in seen:
            panels.append({"id": panel, "effectiveDate": effective})
            seen.add((panel, effective))
    status = "partial" if data.get("exceededTransferLimit") or len(data["features"]) > 10 else "ok" if panels else "empty"
    return {"status": status, "panels": panels, "source": PANEL_SOURCE}


def firm_panels(county: str, point: tuple[float, float]) -> dict:
    """Return published FEMA panel dates at the selected location."""
    return _fetch_panels(COUNTY_FIPS[county], point, int(time.time()) // CACHE_SECONDS)

"""Resolve NWS flood reports against Census county and road geometry."""

import json
import re
import time
from functools import lru_cache
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely.geometry import Point, box, shape
from shapely.ops import unary_union

if __package__:
    from .counties import COUNTY_FIPS
else:
    from counties import COUNTY_FIPS

CENSUS = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb"
COUNTIES = f"{CENSUS}/State_County/MapServer/1"
ROADS = f"{CENSUS}/Transportation/MapServer"
MAX_BYTES = 8 * 1024 * 1024
LIMIT = 10000
# NWS reports commonly round to hundredths of a degree. Keep a generous
# search window but never treat that approximate position as a street pin.
WINDOW = 0.015
UNCERTAINTY = 0.005
MERGE_DISTANCE = 0.0003
CACHE_SECONDS = 3600
SUFFIX = r"(?:street|st|avenue|ave|av|boulevard|blvd|road|rd|drive|dr|lane|ln|way|court|ct|terrace|ter|highway|hwy)"
STREET = rf"(?:[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?\s+){{1,5}}{SUFFIX}\b"
INTERSECTION = re.compile(
    rf"(?:\b(?:at|near|intersection of)\s+|(?:^|[.!?])\s*)(?P<first>{STREET})\s*(?:&|\band\b)\s*(?P<second>{STREET})",
    re.IGNORECASE,
)
ABBREVIATIONS = {
    "street": "st", "st": "st", "avenue": "ave", "av": "ave", "ave": "ave",
    "boulevard": "blvd", "blvd": "blvd", "road": "rd", "rd": "rd",
    "drive": "dr", "dr": "dr", "lane": "ln", "ln": "ln", "court": "ct",
    "ct": "ct", "terrace": "ter", "ter": "ter", "highway": "hwy", "hwy": "hwy",
}


def _fetch(url, params):
    params = {**params, "f": "geojson", "outSR": 4326, "returnGeometry": "true"}
    with urlopen(f"{url}/query?{urlencode(params)}", timeout=12) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Census response is too large")
    data = json.loads(body)
    if (not isinstance(data, dict) or data.get("type") != "FeatureCollection"
            or not isinstance(data.get("features"), list)
            or data.get("exceededTransferLimit") is True):
        raise ValueError("Census returned an incomplete feature collection")
    return data["features"]


@lru_cache(maxsize=4)
def _counties(bucket):
    rows = _fetch(COUNTIES, {"where": "GEOID IN ('12011','12086')", "outFields": "GEOID"})
    found = {}
    for row in rows:
        code = row.get("properties", {}).get("GEOID")
        if code in COUNTY_FIPS.values():
            geometry = shape(row["geometry"])
            if geometry.is_empty or not geometry.is_valid or geometry.geom_type not in ("Polygon", "MultiPolygon"):
                raise ValueError("Invalid Census county boundary")
            found[code] = geometry
    if set(found) != set(COUNTY_FIPS.values()):
        raise ValueError("Missing Census county boundary")
    return found


@lru_cache(maxsize=256)
def _roads(lon, lat, bucket):
    envelope = ",".join(str(value) for value in (lon - WINDOW, lat - WINDOW, lon + WINDOW, lat + WINDOW))
    features = []
    for layer in (2, 6, 8):
        rows = _fetch(f"{ROADS}/{layer}", {
            "where": "1=1", "geometry": envelope, "geometryType": "esriGeometryEnvelope",
            "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "outFields": "NAME",
            "resultRecordCount": LIMIT,
        })
        if len(rows) >= LIMIT:
            raise ValueError("Census road response reached its limit")
        features.extend(rows)
    return features


def _name(value):
    words = re.findall(r"[a-z0-9]+", value.lower())
    words = [re.sub(r"(?<=\d)(st|nd|rd|th)$", "", word) for word in words]
    return " ".join(ABBREVIATIONS.get(word, word) for word in words)


def _point(geometry):
    if not isinstance(geometry, dict) or geometry.get("type") != "Point":
        return None
    coordinates = geometry.get("coordinates")
    if (not isinstance(coordinates, (list, tuple)) or len(coordinates) != 2
            or any(type(value) not in (int, float) for value in coordinates)):
        return None
    lon, lat = coordinates
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        return None
    return Point(lon, lat)


def _intersection(report, origin, bucket):
    matches = list(INTERSECTION.finditer(report.get("remarks") or ""))
    if len(matches) != 1:
        return None
    first, second = (_name(matches[0].group(field)) for field in ("first", "second"))
    if first == second:
        return None
    lines = {first: [], second: []}
    for row in _roads(origin.x, origin.y, bucket):
        name = row.get("properties", {}).get("NAME")
        if not isinstance(name, str) or _name(name) not in lines:
            continue
        try:
            geom = shape(row["geometry"])
        except (KeyError, TypeError, ValueError):
            continue
        if geom.geom_type in ("LineString", "MultiLineString") and not geom.is_empty and geom.is_valid:
            lines[_name(name)].append(geom)
    if not lines[first] or not lines[second]:
        return None
    crossings = unary_union(lines[first]).intersection(unary_union(lines[second]))
    if crossings.geom_type == "Point":
        points = [crossings]
    elif crossings.geom_type == "MultiPoint":
        points = list(crossings.geoms)
    else:
        return None
    # Multiple points at a divided junction are one candidate only when they
    # are very close together. Distinct crossings remain ambiguous.
    if not points or any(points[0].distance(candidate) > MERGE_DISTANCE for candidate in points[1:]):
        return None
    point = points[0]
    if abs(point.x - origin.x) > WINDOW or abs(point.y - origin.y) > WINDOW:
        return None
    return point


def locate_reports(reports, county):
    """Return county reports and reports whose county cannot yet be determined."""
    bucket = int(time.time()) // CACHE_SECONDS
    boundaries = _counties(bucket)
    seen = {}
    unassigned = []
    for original in reports:
        report = {**original, "sourceIds": [original["sourceId"]], "mappedPoint": None}
        origin = _point(original.get("geometry"))
        if origin is None:
            unassigned.append(report)
            continue
        uncertainty = box(origin.x - UNCERTAINTY, origin.y - UNCERTAINTY,
                          origin.x + UNCERTAINTY, origin.y + UNCERTAINTY)
        possible = [code for code, boundary in boundaries.items() if boundary.intersects(uncertainty)]
        if not possible:
            continue
        try:
            point = _intersection(original, origin, bucket)
        except (OSError, HTTPException, ValueError):
            point = None
            report["locationStatus"] = "unavailable"
        if point is not None:
            matched = [code for code, boundary in boundaries.items() if boundary.covers(point)]
            # The named crossing may narrow the source point's possible counties,
            # never move the report into a county the source point rules out.
            if len(matched) == 1 and matched[0] in possible:
                possible = matched
                report["mappedPoint"] = {"type": "Point", "coordinates": [point.x, point.y]}
            elif matched and not set(matched) & set(possible):
                possible = []
                report["locationStatus"] = "conflict"
        if len(possible) != 1:
            report["mappedPoint"] = None
            unassigned.append(report)
            continue
        if possible[0] != COUNTY_FIPS[county]:
            continue
        # Merge only verbatim-equivalent observations. Similarity alone could
        # collapse independent reports or contradictory details.
        key = (report["observedAt"], report["event"], _name(report["location"]), _name(report["remarks"]))
        if key in seen:
            seen[key]["sourceIds"].append(original["sourceId"])
        else:
            seen[key] = report
    return {"reports": list(seen.values()), "unassigned": unassigned}

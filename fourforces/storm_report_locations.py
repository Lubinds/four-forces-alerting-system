"""Resolve NWS flood reports against Census county and road geometry."""

import json
import re
import time
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from functools import lru_cache
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely.geometry import MultiPoint, Point, box, shape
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
# Crossings this close together are one divided-road junction (about 60 m).
MERGE_DISTANCE = 0.0006
CACHE_SECONDS = 3600
# "Steet" is a misspelling seen in NWS Miami remarks. A pin still needs a
# unique Census crossing.
SUFFIX = r"(?:street|steet|st|avenue|ave|av|boulevard|blvd|road|rd|drive|dr|lane|ln|way|court|ct|terrace|ter|highway|hwy)"
WORD = r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)?"
STREET = rf"(?:{WORD}\s+){{1,5}}{SUFFIX}\b"
# The first street may carry leading words ("Flooding at Alpha St"). Census
# names decide where the street name starts.
INTERSECTION = re.compile(rf"(?P<first>{STREET})\s*(?:&|\band\b)\s*(?P<second>{STREET})", re.IGNORECASE)
ENDS_IN_SUFFIX = re.compile(rf"^{SUFFIX}$", re.IGNORECASE)
# A road pair after these words describes an area, not flooding at the junction.
VAGUE = {"near", "nearby", "around", "area", "vicinity", "neighborhood", "between"}
DIRECTIONS = {"n", "s", "e", "w", "ne", "nw", "se", "sw"}
# A repeat product of one observation merges with it. Wording may differ
# slightly ("mentioned"/"mentions"); details that change meaning may not.
CORRECTION = re.compile(r"^\s*corrects?\s+(?:the\s+)?previous\b[^.]*\.\s*", re.IGNORECASE)
DETAIL = {"not", "no", "never", "without", "closed", "open", "reopened", "passable", "impassable", "cleared"}
SIMILAR = 0.9
ABBREVIATIONS = {
    "street": "st", "st": "st", "avenue": "ave", "av": "ave", "ave": "ave",
    "boulevard": "blvd", "blvd": "blvd", "road": "rd", "rd": "rd",
    "drive": "dr", "dr": "dr", "lane": "ln", "ln": "ln", "court": "ct",
    "ct": "ct", "terrace": "ter", "ter": "ter", "highway": "hwy", "hwy": "hwy", "steet": "st",
    "north": "n", "south": "s", "east": "e", "west": "w",
    "northeast": "ne", "northwest": "nw", "southeast": "se", "southwest": "sw",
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


def _key(value):
    return tuple(_name(value).split())


def _same_road(stated, road):
    # A stated name without a direction ("10th St") matches each directional
    # Census road ("SW 10th St", "SE 10th St"). Geometry must then pick one.
    return road == stated or (stated[0] not in DIRECTIONS and road[0] in DIRECTIONS and road[1:] == stated)


def _street(phrase, roads, *, leading):
    """Return the longest part of phrase that names a nearby Census road, with its lines."""
    words = re.findall(WORD, phrase)
    if leading:
        options = [words[start:] for start in range(len(words) - 1)]
    else:
        options = [words[:end] for end in range(len(words), 1, -1) if ENDS_IN_SUFFIX.match(words[end - 1])]
    for option in options:
        stated = _key(" ".join(option))
        lines = [line for road, line in roads if _same_road(stated, road)]
        if lines:
            return words[:len(words) - len(option)] if leading else [], stated, lines
    return None


def _points(geometry):
    if geometry.is_empty:
        return []
    parts = list(geometry.geoms) if hasattr(geometry, "geoms") else [geometry]
    if any(part.geom_type != "Point" for part in parts):
        return None  # Overlapping roads give no single junction.
    return parts


def _intersection(report, origin, bucket):
    remarks = report.get("remarks") or ""
    matches = list(INTERSECTION.finditer(remarks))
    if len(matches) != 1:
        return None
    match = matches[0]
    roads = []
    for row in _roads(origin.x, origin.y, bucket):
        name = row.get("properties", {}).get("NAME")
        if not isinstance(name, str) or not _key(name):
            continue
        try:
            geom = shape(row["geometry"])
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        if geom.geom_type in ("LineString", "MultiLineString") and not geom.is_empty and geom.is_valid:
            roads.append((_key(name), geom))
    first = _street(match.group("first"), roads, leading=True)
    second = _street(match.group("second"), roads, leading=False)
    if first is None or second is None or first[1] == second[1]:
        return None
    before = re.findall(WORD, remarks[:match.start("first")])[-3:] + first[0]
    if VAGUE & {word.lower() for word in before}:
        return None
    points = _points(unary_union(first[2]).intersection(unary_union(second[2])))
    # Several crossing points are one junction only when they are very close
    # together. Distinct crossings remain ambiguous and stay in text.
    if not points or any(a.distance(b) > MERGE_DISTANCE for a in points for b in points):
        return None
    point = MultiPoint(points).centroid
    if abs(point.x - origin.x) > WINDOW or abs(point.y - origin.y) > WINDOW:
        return None
    return point, [" ".join(first[1]), " ".join(second[1])]


def _remark_words(text):
    return _name(CORRECTION.sub("", text)).split()


def _same_observation(first, second):
    """Repeat products of one observation: same time, event, locality and source point."""
    if (first["observedAt"], first["event"], _name(first["location"])) != (
            second["observedAt"], second["event"], _name(second["location"])):
        return False
    if (first.get("geometry") or {}).get("coordinates") != (second.get("geometry") or {}).get("coordinates"):
        return False
    if CORRECTION.match(first["remarks"]) or CORRECTION.match(second["remarks"]):
        return True  # NWS replaces the earlier wording of the same report.
    if first["mappedPoint"] != second["mappedPoint"]:
        return False
    words = _remark_words(first["remarks"]), _remark_words(second["remarks"])
    # Depths, counts, times and negations must agree, or the reports conflict.
    if len({frozenset(w for w in group if any(c.isdigit() for c in w) or w in DETAIL) for group in words}) != 1:
        return False
    return SequenceMatcher(None, *words).ratio() >= SIMILAR


def _merge(kept, repeat):
    corrected = CORRECTION.match(repeat["remarks"]) and not CORRECTION.match(kept["remarks"])
    primary, other = (repeat, kept) if corrected else (kept, repeat)
    alternates = [*kept.get("alternateRemarks", []), *repeat.get("alternateRemarks", [])]
    if other["remarks"] != primary["remarks"]:
        alternates.append({"sourceId": other["sourceId"], "remarks": other["remarks"]})
    merged = {**primary, "sourceIds": kept["sourceIds"] + repeat["sourceIds"]}
    merged.pop("alternateRemarks", None)
    if alternates:
        merged["alternateRemarks"] = alternates
    return merged


def _deduplicate(reports):
    kept = []
    for report in reports:
        index = next((i for i, earlier in enumerate(kept) if _same_observation(earlier, report)), None)
        if index is None:
            kept.append(report)
        else:
            kept[index] = _merge(kept[index], report)
    return kept


# A report leaves the current layer this long after its NWS event time.
# Flash flooding on roads usually recedes within hours, close to the 3-6 hour
# span of a typical flash flood warning. Coastal flooding follows tides, so it
# keeps two cycles. Retrieval time never extends a report.
MAX_AGE = {"Flood": timedelta(hours=6), "Flash Flood": timedelta(hours=6), "Coastal Flood": timedelta(hours=12)}
CLOCK_SKEW = timedelta(minutes=10)


def expires_at(report):
    """Return when the report leaves the current layer, or None for an unusable time."""
    try:
        observed = datetime.fromisoformat(report["observedAt"])
    except (KeyError, TypeError, ValueError):
        return None
    if observed.tzinfo is None:
        return None
    return observed + MAX_AGE.get(report.get("event"), MAX_AGE["Flood"])


def _current(records, now):
    """Keep records still current at now; count aged ones and unusable or future times."""
    current, aged, future = [], 0, 0
    for record in records:
        expiry = expires_at(record)
        if expiry is None or datetime.fromisoformat(record["observedAt"]) > now + CLOCK_SKEW:
            future += 1
        elif expiry <= now:
            aged += 1
        else:
            current.append({**record, "expiresAt": expiry.isoformat()})
    return current, aged, future


def _record(original, status):
    return {**original, "sourceIds": [original["sourceId"]], "mappedPoint": None, "locationStatus": status}


def locate_reports(reports, county):
    """Return county reports and reports whose county cannot yet be determined.

    Each record's locationStatus is one of: located (mappedPoint set), text
    (county known, no pin), unavailable (road lookup failed), conflict (the
    named crossing is outside the source point's county), uncertain (the
    rounded point spans the county line) or missing (no usable point).
    """
    bucket = int(time.time()) // CACHE_SECONDS
    boundaries = _counties(bucket)
    located = []
    unassigned = []
    roads_down = False
    for original in reports:
        report = _record(original, "text")
        origin = _point(original.get("geometry"))
        if origin is None:
            report["locationStatus"] = "missing"
            unassigned.append(report)
            continue
        uncertainty = box(origin.x - UNCERTAINTY, origin.y - UNCERTAINTY,
                          origin.x + UNCERTAINTY, origin.y + UNCERTAINTY)
        possible = [code for code, boundary in boundaries.items() if boundary.intersects(uncertainty)]
        if not possible:
            continue
        point = None
        if roads_down:
            # One failed road lookup marks the rest without waiting on more timeouts.
            if len(INTERSECTION.findall(original.get("remarks") or "")) == 1:
                report["locationStatus"] = "unavailable"
        else:
            try:
                point, roads = _intersection(original, origin, bucket) or (None, None)
            except (OSError, HTTPException, ValueError):
                roads_down = True
                report["locationStatus"] = "unavailable"
        if point is not None:
            matched = [code for code, boundary in boundaries.items() if boundary.covers(point)]
            # The named crossing may narrow the source point's possible counties,
            # never move the report into a county the source point rules out.
            if len(matched) == 1 and matched[0] in possible:
                possible = matched
                report["mappedPoint"] = {"type": "Point", "coordinates": [point.x, point.y]}
                report["roads"] = roads  # The two named streets, normalized, for closure matching.
                report["locationStatus"] = "located"
            elif matched and not set(matched) & set(possible):
                possible = []
                report["locationStatus"] = "conflict"
        if len(possible) != 1:
            report["mappedPoint"] = None
            if report["locationStatus"] == "text":
                report["locationStatus"] = "uncertain"
            unassigned.append(report)
            continue
        if possible[0] != COUNTY_FIPS[county]:
            continue
        located.append(report)
    return {"reports": _deduplicate(located), "unassigned": _deduplicate(unassigned)}


def locate_county(reports, county, *, now=None):
    """County view for the API: current reports only, and never raises on a Census outage.

    Aged reports, and reports dated in the future or without a time zone, are
    left out after county assignment and counted for this view only.
    locationStatus is ok, partial (some road lookups failed) or unavailable
    (no county boundaries, so every report stays unassigned as text).
    """
    now = now or datetime.now(timezone.utc)
    try:
        result = locate_reports(reports, county)
    except (OSError, HTTPException, ValueError):
        result = {"reports": [], "unassigned": _deduplicate([_record(report, "unavailable") for report in reports])}
        status = "unavailable"
    else:
        records = result["reports"] + result["unassigned"]
        status = "partial" if any(record["locationStatus"] == "unavailable" for record in records) else "ok"
    located, aged, future = _current(result["reports"], now)
    unassigned, aged_unassigned, future_unassigned = _current(result["unassigned"], now)
    return {"reports": located, "unassigned": unassigned, "locationStatus": status, "checkedAt": now.isoformat(),
            "agedCount": aged + aged_unassigned, "futureCount": future + future_unassigned}

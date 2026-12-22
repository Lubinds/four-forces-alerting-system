"""NASA VIIRS CSV acquisition and centroid-only county attribution."""

import csv
import io
import math
import re
from datetime import datetime, timedelta
from urllib.parse import quote
from urllib.request import Request, urlopen

from shapely.geometry import Point

if __package__:
    from .counties import COUNTY_FIPS
    from .storm_report_locations import _counties
else:
    from counties import COUNTY_FIPS
    from storm_report_locations import _counties

SOURCE = "https://firms.modaps.eosdis.nasa.gov/"
PRODUCTS = {"VIIRS_NOAA20_NRT": "N20", "VIIRS_NOAA21_NRT": "N21"}
AREA = "-80.88,25.12,-80.05,26.36"
MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 20000
WINDOW = timedelta(hours=24)
REQUIRED = {"latitude", "longitude", "scan", "track", "acq_date", "acq_time", "satellite", "instrument", "confidence", "version", "frp", "daynight"}


def fetch_csv(product, key):
    if product not in PRODUCTS or not key:
        raise ValueError("Invalid FIRMS configuration")
    # Never return/log the request URL or upstream exceptions: NASA puts the key in the path.
    url = f"{SOURCE}api/area/csv/{quote(key, safe='')}/{product}/{AREA}/2"
    with urlopen(Request(url, headers={"User-Agent": "FourForces/1.0", "Accept": "text/csv"}), timeout=12) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("FIRMS response too large")
    return body.decode("utf-8-sig")


def number(value, minimum, maximum):
    result = float(value)
    if not math.isfinite(result) or not minimum <= result <= maximum:
        raise ValueError("Invalid FIRMS number")
    return result


def parse_csv(text, product, now):
    if product not in PRODUCTS or not isinstance(text, str):
        raise ValueError("Invalid FIRMS product")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not REQUIRED.issubset(reader.fieldnames) or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError("Invalid FIRMS CSV schema")
    detections, seen = [], set()
    rejected = aged = duplicates = total = 0
    for row in reader:
        total += 1
        if total > MAX_ROWS:
            raise ValueError("FIRMS row limit exceeded")
        try:
            if None in row or any(row[name] is None for name in REQUIRED):
                raise ValueError("Incomplete row")
            lat, lon = number(row["latitude"], 25.12, 26.36), number(row["longitude"], -80.88, -80.05)
            if (row["satellite"] != PRODUCTS[product] or row["instrument"] != "VIIRS"
                    or row["confidence"] not in ("l", "n", "h") or row["daynight"] not in ("D", "N")
                    or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:NRT|URT|RT)?", row["version"])):
                raise ValueError("Invalid VIIRS metadata")
            hhmm = row["acq_time"]
            if not re.fullmatch(r"\d{1,4}", hhmm) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["acq_date"]):
                raise ValueError("Invalid UTC acquisition time")
            hhmm = hhmm.zfill(4)
            observed = datetime.fromisoformat(f'{row["acq_date"]}T{hhmm[:2]}:{hhmm[2:]}:00+00:00')
            if observed > now + timedelta(minutes=5):
                raise ValueError("Future acquisition")
            detection = {"product": product, "satellite": row["satellite"], "instrument": "VIIRS", "lat": lat, "lon": lon,
                         "observedAt": observed.isoformat(), "expiresAt": (observed + WINDOW).isoformat(),
                         "confidence": {"l": "low", "n": "nominal", "h": "high"}[row["confidence"]],
                         "frpMw": number(row["frp"], 0, 1000000), "scanKm": number(row["scan"], 0.001, 10),
                         "trackKm": number(row["track"], 0.001, 10), "daynight": row["daynight"], "version": row["version"]}
            detection["id"] = f"{product}:{observed.isoformat()}:{lat}:{lon}"
        except (ValueError, TypeError, OverflowError):
            rejected += 1
            continue
        if observed + WINDOW <= now:
            aged += 1
        elif detection["id"] in seen:
            duplicates += 1
        else:
            seen.add(detection["id"])
            detections.append(detection)
    if rejected and rejected == total:
        raise ValueError("No usable FIRMS rows")
    return {"detections": detections, "rejectedCount": rejected, "agedCount": aged, "duplicateCount": duplicates}


def county_boundaries(now):
    """Share the existing validated, hourly Census county polygon cache; no road lookup."""
    return _counties(int(now.timestamp()) // 3600)


def assign_counties(detections, boundaries):
    assigned, ambiguous = [], []
    for detection in detections:
        point = Point(detection["lon"], detection["lat"])
        matches = [county for county, code in COUNTY_FIPS.items() if boundaries[code].covers(point)]
        if len(matches) == 1:
            assigned.append({**detection, "county": matches[0], "locationStatus": "centroid"})
        elif matches:
            ambiguous.append({**detection, "locationStatus": "ambiguous"})
        # Outside both polygons is outside coverage, despite the overlapping query boxes.
    return assigned, ambiguous

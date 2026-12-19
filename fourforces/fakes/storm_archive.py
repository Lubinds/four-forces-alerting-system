"""Offline street-report feed for browser and API tests.

The June 2024 NWS Miami archive is replayed relative to the test clock: the
newest county report (Weston, June 12 21:39 UTC) is placed 30 minutes before
`now`, keeping the spacing between reports. That leaves the June 12 reports
current and the June 11 reports aged under the 6-hour rule. Three synthetic
rows, marked by their source IDs, fill what the archive lacks: a current
Miami-Dade pin, a point on the county line and a report without a point.

Census is replaced by the stepped Miami-Dade/Broward line and the four road
pairs that the archive's located reports name.
"""

from datetime import datetime, timedelta

from shapely.geometry import LineString, box, mapping
from shapely.ops import unary_union

from storm_report_replay import archived_reports  # fourforces/ is on sys.path in tests

ANCHOR = "2024-06-12T21:39:00+00:00"
LEAD = timedelta(minutes=30)
MIAMI_DADE = unary_union([box(-80.9, 25.1, -80.0, 25.957), box(-80.2, 25.957, -80.0, 25.974)])
BROWARD = box(-80.9, 25.957, -80.0, 26.35).difference(MIAMI_DADE)
ROADS = {
    "SW 1st Ave": [(-80.1954, 25.75), (-80.1954, 25.78)],
    "SW 10th St": [(-80.21, 25.7644), (-80.19, 25.7644)],
    "Biscayne Blvd": [(-80.1891, 25.77), (-80.1891, 25.80)],
    "NE 14th St": [(-80.20, 25.7882), (-80.18, 25.7882)],
    "NE 8th Ave": [(-80.1403, 25.97), (-80.1403, 26.00)],
    "E Hallandale Beach Blvd": [(-80.16, 25.9858), (-80.12, 25.9858)],
    "N Dixie Hwy": [(-80.1262, 26.22), (-80.1262, 26.25)],
    "E Atlantic Blvd": [(-80.14, 26.2316), (-80.11, 26.2316)],
}
SYNTHETIC = [
    {"sourceId": "synthetic-current-pin", "event": "Flash Flood", "age": timedelta(hours=1), "location": "Miami",
     "remarks": "Street flooding in downtown Miami at Biscayne Blvd and NE 14th St.", "coordinates": [-80.19, 25.79]},
    {"sourceId": "synthetic-county-line", "event": "Flood", "age": timedelta(hours=2), "location": "County line",
     "remarks": "Standing water on roads near the county line.", "coordinates": [-80.30, 25.96]},
    {"sourceId": "synthetic-no-point", "event": "Flood", "age": timedelta(hours=3), "location": "Unknown",
     "remarks": "Flooding reported without a location.", "coordinates": None},
]


def archive_snapshot(now):
    """Return a snapshot shaped like fetch_storm_reports, with times relative to now."""
    shift = now - LEAD - datetime.fromisoformat(ANCHOR)
    reports = []
    for report in archived_reports():
        observed = datetime.fromisoformat(report["observedAt"]) + shift
        reports.append({**report, "observedAt": observed.isoformat(), "publisher": "NOAA National Weather Service"})
    for row in SYNTHETIC:
        geometry = {"type": "Point", "coordinates": row["coordinates"]} if row["coordinates"] else None
        reports.append({"sourceId": row["sourceId"], "publisher": "NOAA National Weather Service", "event": row["event"],
                        "observedAt": (now - row["age"]).isoformat(), "location": row["location"],
                        "remarks": row["remarks"], "geometry": geometry})
    return {"reports": reports, "rejectedCount": 0}


def census_counties(bucket):
    return {"12086": MIAMI_DADE, "12011": BROWARD}


def census_roads(lon, lat, bucket):
    return [{"properties": {"NAME": name}, "geometry": mapping(LineString(points))} for name, points in ROADS.items()]

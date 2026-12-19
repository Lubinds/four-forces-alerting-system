"""Offline official closure notices for tests (M6.6.3). Synthetic, not real notices.

M6.6.1 found no closure source the app may read automatically, so these
notices exist only to exercise the closure_match rules. Each county gets the
same six cases on the street that its current archive pin names
(fakes/storm_archive.py): Biscayne Blvd at NE 14th St in Miami-Dade, and
Dixie Hwy at Atlantic Blvd in Broward. Times are relative to the test clock.
"""

from datetime import timedelta

AGENCY = "Test transportation agency"


def _line(lon, lat, along):
    """A short segment through (lon, lat), north-south or east-west."""
    if along == "ns":
        return {"type": "LineString", "coordinates": [[lon, lat - 0.003], [lon, lat + 0.003]]}
    return {"type": "LineString", "coordinates": [[lon - 0.003, lat], [lon + 0.003, lat]]}


SITES = {
    "miami-dade": {"road": "Biscayne Blvd", "point": (-80.1891, 25.7882), "along": "ns", "other": "broward",
                   # Biscayne Blvd also reaches the Broward line; this copy sits in Broward.
                   "elsewhere": (-80.1400, 25.9800)},
    "broward": {"road": "Dixie Hwy", "point": (-80.1262, 26.2316), "along": "ns", "other": "miami-dade",
                # Miami-Dade has its own S Dixie Hwy; this copy sits in Coral Gables.
                "elsewhere": (-80.2650, 25.7200)},
}


def closure_notices(now):
    """Return the six cases for each county. Expected outcome is in each id."""
    hour = timedelta(hours=1)
    notices = []
    for county, site in SITES.items():
        lon, lat = site["point"]
        segment = _line(lon, lat, site["along"])
        base = {"agency": AGENCY, "county": county, "road": site["road"], "geometry": segment,
                "direction": "both", "lanesClosed": 3, "lanesTotal": 3,
                "startsAt": (now - hour).isoformat(), "endsAt": (now + 2 * hour).isoformat()}
        cases = {
            "active-closed": {},
            "expired": {"startsAt": (now - 5 * hour).isoformat(), "endsAt": (now - hour).isoformat()},
            "northbound-only": {"direction": "NB"},
            "partial-lanes": {"direction": "SB", "lanesClosed": 2},
            "other-county": {"county": site["other"], "geometry": _line(*site["elsewhere"], site["along"])},
            "undated": {"startsAt": None, "endsAt": None},
        }
        for case, extra in cases.items():
            notice_id = f"fixture-{county}-{case}"
            notices.append({**base, **extra, "id": notice_id, "sourceUrl": f"https://example.test/closures/{notice_id}"})
    return notices

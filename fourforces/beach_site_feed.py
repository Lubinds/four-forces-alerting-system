"""Florida Healthy Beaches sampling sites for the Beach water quality pins.

The Florida Department of Health publishes its active sampling sites as a
public ArcGIS layer. The layer has no test results: each site links to its own
results page on floridahealth.gov, so the map shows where testing happens and
never whether a beach is safe now.
"""

import json
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

if __package__:
    from .counties import COUNTY_BOUNDS
else:
    from counties import COUNTY_BOUNDS

SOURCE = ("https://services1.arcgis.com/CY1LXxl9zlJeBuRZ/arcgis/rest/services/"
          "FloridaBeachSamplingPoints/FeatureServer/0")
COUNTY_NAMES = {"miami-dade": "Dade", "broward": "Broward"}  # The layer's own County values.
RESULTS_HOST = "www.floridahealth.gov"
REFRESH = timedelta(hours=24)  # Sampling sites change rarely.
RETRY = timedelta(minutes=5)
MARGIN = 0.05  # Degrees: beach sites sit on the county's coastal edge.


def fetch_beach_sites() -> list[dict]:
    """Active sampling sites in both counties, as the layer's raw attributes."""
    names = ",".join(f"'{name}'" for name in COUNTY_NAMES.values())
    query = urlencode({
        "where": f"Active='Yes' AND County IN ({names})",
        "outFields": "County,SPLocation,SPLat,SPLong,EPAbeachID,Link",
        "returnGeometry": "false", "f": "json",
    })
    request = Request(f"{SOURCE}/query?{query}", headers={"User-Agent": "FourForcesWatch/0.1"})
    with urlopen(request, timeout=12) as response:
        body = json.load(response)
    if "error" in body or not isinstance(body.get("features"), list):
        raise ValueError("Beach sampling layer returned no features")
    return [feature.get("attributes") or {} for feature in body["features"]]


def beach_site(row: dict, county: str) -> dict | None:
    """One pin for a site of this county, or None when the row is unusable."""
    if row.get("County") != COUNTY_NAMES[county]:
        return None
    try:
        lat, lon = float(row["SPLat"]), float(row["SPLong"])
    except (KeyError, TypeError, ValueError):
        return None
    (south, west), (north, east) = COUNTY_BOUNDS[county]
    if not (south - MARGIN <= lat <= north + MARGIN and west - MARGIN <= lon <= east + MARGIN):
        return None
    name = str(row.get("SPLocation") or "").strip()
    link = str(row.get("Link") or "")
    url = urlsplit(link)
    if not name or url.scheme != "https" or url.hostname != RESULTS_HOST:
        return None  # Pins only ever link to the Department of Health's own results pages.
    return {"id": str(row.get("EPAbeachID") or name), "name": name, "lat": lat, "lon": lon, "url": link}


class BeachSiteFeed:
    def __init__(self, fetch=fetch_beach_sites, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch = fetch
        self._clock = clock
        self._lock = Lock()
        self._rows = None
        self._retrieved_at = None
        self._refresh_at = None
        self._failed = False

    def get(self, county: str) -> dict:
        with self._lock:
            now = self._clock()
            if self._refresh_at is None or now >= self._refresh_at:
                self._refresh(now)
            rows, retrieved, failed = self._rows, self._retrieved_at, self._failed
        base = {"county": county, "source": SOURCE}
        if rows is None:
            return {**base, "status": "unavailable", "sites": [], "retrievedAt": None}
        sites = [site for row in rows if (site := beach_site(row, county))]
        return {**base, "status": "stale" if failed else "ok", "sites": sites, "retrievedAt": retrieved.isoformat()}

    def _refresh(self, now) -> None:
        try:
            rows = self._fetch()
            if not isinstance(rows, list):
                raise ValueError("Beach sampling source did not return a list")
        except (OSError, HTTPException, ValueError):
            self._failed = True
            self._refresh_at = now + RETRY
        else:
            self._rows, self._retrieved_at, self._failed = rows, now, False
            self._refresh_at = now + REFRESH

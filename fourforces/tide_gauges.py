"""NWS tide gauges with an official flood stage. The flood category is the NWS's own; none is computed here."""

import json
import math
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SOURCE = "https://api.water.noaa.gov/nwps/v1/gauges"
MAX_BYTES = 2_000_000
CATEGORIES = ("no_flooding", "action", "minor", "moderate", "major")

# Our own list: the feed files Deerfield Beach Pier under Brevard County and places Virginia Key
# 4.5 km east of NOAA's station record (the position used here and by the map).
GAUGES = {
    "ATSF1": {"name": "Dania Beach Pier", "lat": 26.0579, "lon": -80.1089},
    "DRFF1": {"name": "Deerfield Beach Pier", "lat": 26.31206, "lon": -80.072697},
    "HLIF1": {"name": "Haulover", "lat": 25.90376, "lon": -80.12611},
    "IWDF1": {"name": "Deerfield Island", "lat": 26.31643, "lon": -80.081029},
    "MGEF1": {"name": "Middle River", "lat": 26.1384, "lon": -80.1175},
    "NRFF1": {"name": "New River", "lat": 26.118975, "lon": -80.14848},
    "PDBF1": {"name": "Port Laudania", "lat": 26.060327, "lon": -80.127626},
    "PEGF1": {"name": "South Port Everglades", "lat": 26.08167, "lon": -80.11667},
    "SFRF1": {"name": "South Fork New River", "lat": 26.0887, "lon": -80.182},
    "VAKF1": {"name": "Virginia Key", "lat": 25.7314, "lon": -80.1618},
}


def fetch_gauges() -> dict:
    query = urlencode({"bbox.xmin": -80.95, "bbox.ymin": 25.1, "bbox.xmax": -80.0, "bbox.ymax": 26.4,
                       "srid": "EPSG_4326"})
    request = Request(f"{SOURCE}?{query}", headers={"User-Agent": "FourForcesWatch/0.1", "Accept": "application/json"})
    with urlopen(request, timeout=12) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("NWS gauge response too large")
    return json.loads(raw)


def reading(row: dict, now: datetime) -> dict | None:
    """One gauge's current category and time, or None when the NWS gives no usable reading."""
    try:
        observed = row["status"]["observed"]
        height, category = observed["primary"], observed["floodCategory"]
        time = datetime.fromisoformat(observed["validTime"].replace("Z", "+00:00"))
        if category not in CATEGORIES or observed["primaryUnit"] != "ft" or isinstance(height, bool):
            return None  # not_defined, out of service, not current, or a category we do not know.
        if not math.isfinite(height) or height <= -99 or time.astimezone(timezone.utc) > now + timedelta(minutes=5):
            return None
    except (KeyError, TypeError, AttributeError, ValueError):
        return None
    return {"category": category, "heightFt": height, "datum": "MHHW", "observedAt": time.isoformat()}


def normalize_gauges(body: dict, now: datetime) -> list[dict]:
    rows = body.get("gauges") if isinstance(body, dict) else None
    if not isinstance(rows, list):
        raise ValueError("NWS gauge list missing")
    found = {row["lid"]: row for row in rows if isinstance(row, dict) and row.get("lid") in GAUGES}
    if not found:
        raise ValueError("NWS returned none of our gauges")
    return directory({lid: reading(row, now) for lid, row in found.items()})


def directory(readings: dict) -> list[dict]:
    return [{"id": lid, **gauge, "url": f"https://water.noaa.gov/gauges/{lid.lower()}",
             "reading": readings.get(lid)} for lid, gauge in GAUGES.items()]

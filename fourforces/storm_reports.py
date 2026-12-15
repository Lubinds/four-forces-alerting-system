"""Read preliminary flood observations from the NOAA/NWS Local Storm Reports service."""

import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SOURCE = "https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2"
PUBLISHER = "NOAA National Weather Service"
OFFICE = "MFL"
EVENTS = ("Flood", "Flash Flood", "Coastal Flood")
MAX_PAYLOAD = 4 * 1024 * 1024
FIELDS = "objectid,wfo_id,state,descript,loc_desc,remarks,lsr_validtime,idp_filedate,idp_ingestdate"


def _timestamp(value) -> str | None:
    # ArcGIS date attributes are Unix epoch milliseconds in this layer.
    if type(value) is not int or value <= 0:
        return None
    try:
        return datetime.fromtimestamp(value / 1000, timezone.utc).isoformat()
    except (OSError, OverflowError, ValueError):
        return None


def _point(value) -> dict | None:
    if not isinstance(value, dict):
        return None
    lon, lat = value.get("x"), value.get("y")
    if type(lon) not in (int, float) or type(lat) not in (int, float):
        return None
    if -180 <= lon <= 180 and -90 <= lat <= 90:
        return {"type": "Point", "coordinates": [lon, lat]}
    return None


def _report(row) -> dict | None:
    attrs = row.get("attributes") if isinstance(row, dict) else None
    if not isinstance(attrs, dict):
        return None
    if attrs.get("wfo_id") != OFFICE or attrs.get("state") != "FL" or attrs.get("descript") not in EVENTS:
        return None
    source_id = attrs.get("objectid")
    observed_at = _timestamp(attrs.get("lsr_validtime"))
    if type(source_id) is not int or source_id < 1 or observed_at is None:
        return None
    return {
        "sourceId": source_id,
        "publisher": PUBLISHER,
        "sourceUrl": SOURCE,
        "office": OFFICE,
        "event": attrs["descript"],
        "observedAt": observed_at,
        "gisFileAt": _timestamp(attrs.get("idp_filedate")),
        "gisIngestedAt": _timestamp(attrs.get("idp_ingestdate")),
        "location": attrs.get("loc_desc") if isinstance(attrs.get("loc_desc"), str) else "",
        "remarks": attrs.get("remarks") if isinstance(attrs.get("remarks"), str) else "",
        "geometry": _point(row.get("geometry")),
    }


def fetch_storm_reports() -> dict:
    """Fetch an office-wide snapshot of flood reports, including source points and text."""
    events = ", ".join(f"'{event}'" for event in EVENTS)
    query = urlencode({
        "where": f"wfo_id = '{OFFICE}' AND state = 'FL' AND descript IN ({events})",
        "outFields": FIELDS,
        "returnGeometry": "true",
        "outSR": 4326,
        "orderByFields": "lsr_validtime DESC,objectid ASC",
        "f": "json",
    })
    request = Request(f"{SOURCE}/query?{query}", headers={"User-Agent": "FourForcesWatch/0.1"})
    with urlopen(request, timeout=12) as response:
        body = response.read(MAX_PAYLOAD + 1)
    if len(body) > MAX_PAYLOAD:
        raise ValueError("NWS storm report response exceeded its size limit")
    payload = json.loads(body)
    if not isinstance(payload, dict) or "error" in payload or not isinstance(payload.get("features"), list):
        raise ValueError("NWS returned an invalid storm report response")
    if payload.get("exceededTransferLimit") is True:
        raise ValueError("NWS storm report response was truncated")

    rows = payload["features"]
    reports = [report for row in rows if (report := _report(row)) is not None]
    if rows and not reports:
        raise ValueError("NWS returned storm reports without usable attributes")
    return {"reports": reports, "rejectedCount": len(rows) - len(reports)}

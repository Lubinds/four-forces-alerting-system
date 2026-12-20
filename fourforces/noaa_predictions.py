"""NOAA astronomical high/low tide predictions, distinct from observed levels."""

import json
import math
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

if __package__:
    from .noaa_water import SOURCE
else:
    from noaa_water import SOURCE


def fetch_predictions(station: str, start: datetime, end: datetime) -> dict:
    query = urlencode({"station": station, "product": "predictions", "interval": "hilo", "datum": "MLLW",
                       "units": "metric", "time_zone": "gmt", "format": "json", "application": "FourForcesWatch",
                       "begin_date": start.strftime("%Y%m%d %H:%M"), "end_date": end.strftime("%Y%m%d %H:%M")})
    with urlopen(Request(f"{SOURCE}?{query}", headers={"User-Agent": "FourForcesWatch/0.1"}), timeout=10) as response:
        return json.load(response)


def normalize_predictions(body: dict, station: str, start: datetime, end: datetime) -> list[dict]:
    if not isinstance(body, dict) or "error" in body or not isinstance(body.get("predictions"), list):
        raise ValueError("NOAA predictions unavailable")
    if "metadata" in body and (not isinstance(body["metadata"], dict) or body["metadata"].get("id") != station):
        raise ValueError("NOAA prediction station mismatch")
    # NOAA's prediction response normally has no station metadata; identity is bound
    # to our fixed station request, never to an ID supplied by the browser.
    if len(body["predictions"]) > 16:
        raise ValueError("Unexpected prediction count for a 24-hour high/low window")
    events = {}
    try:
        for row in body["predictions"]:
            at = datetime.strptime(row["t"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            if isinstance(row["v"], bool):
                raise ValueError("Invalid predicted height")
            value = float(row["v"])
            if not math.isfinite(value) or not start <= at <= end or row["type"] not in ("H", "L"):
                raise ValueError("Invalid predicted event")
            key = at.isoformat()
            event = {"at": key, "value": value, "type": "high" if row["type"] == "H" else "low"}
            if key in events and events[key] != event:
                raise ValueError("Conflicting predictions")
            events[key] = event
    except (KeyError, TypeError) as exc:
        raise ValueError("Malformed NOAA predictions") from exc
    return [events[key] for key in sorted(events)]

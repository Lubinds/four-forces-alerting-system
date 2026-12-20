"""Verified NOAA coastal stations; water heights are relative to MLLW, not roads."""

import json
import math
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SOURCE = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"

STATIONS = {
    "miami-dade": {"id": "8723214", "name": "Virginia Key", "lat": 25.7314, "lon": -80.1618},
    "broward": {"id": "8722956", "name": "South Port Everglades", "lat": 26.081667, "lon": -80.11667},
}


def station_directory(county: str) -> list[dict]:
    station = STATIONS[county]
    return [{**station, "county": county,
             "url": f"https://tidesandcurrents.noaa.gov/waterlevels.html?id={station['id']}"}]


def fetch_observation(station: str) -> dict:
    query = urlencode({"station": station, "product": "water_level", "date": "latest", "datum": "MLLW",
                       "units": "metric", "time_zone": "gmt", "format": "json", "application": "FourForcesWatch"})
    request = Request(f"{SOURCE}?{query}", headers={"User-Agent": "FourForcesWatch/0.1"})
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def normalize_observation(body: dict, station: str, now: datetime) -> dict | None:
    """Validate identity and time; preserve NOAA quality instead of inventing safety levels."""
    if not isinstance(body, dict) or "error" in body or not isinstance(body.get("metadata"), dict) or body["metadata"].get("id") != station:
        raise ValueError("NOAA station response unavailable or mismatched")
    rows = body.get("data")
    if not isinstance(rows, list):
        raise ValueError("NOAA observation data missing")
    if not rows:
        return None
    try:
        row = max(rows, key=lambda item: item["t"])
        observed = datetime.strptime(row["t"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        if isinstance(row["v"], bool):
            raise ValueError("Invalid water level")
        value = float(row["v"])
        flags = [int(item) for item in row["f"].split(",")]
        quality = row["q"]
        if not math.isfinite(value) or (observed - now).total_seconds() > 300:
            raise ValueError("Invalid value or future observation")
        if quality not in ("p", "v") or len(flags) != 4 or any(item < 0 for item in flags):
            raise ValueError("Unknown NOAA quality")
        return {"value": value, "units": "m", "datum": "MLLW", "observedAt": observed.isoformat(),
                "quality": "preliminary" if quality == "p" else "verified", "flags": flags,
                "qualityFlagged": any(flags)}
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("Malformed NOAA observation") from exc

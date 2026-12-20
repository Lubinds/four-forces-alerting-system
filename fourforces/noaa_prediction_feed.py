"""Independent, bounded NOAA tide-prediction caches for the two coastal stations."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock

if __package__:
    from .noaa_predictions import fetch_predictions, normalize_predictions
    from .noaa_water import SOURCE, STATIONS
else:
    from noaa_predictions import fetch_predictions, normalize_predictions
    from noaa_water import SOURCE, STATIONS

REFRESH = timedelta(hours=1)
RETRY = timedelta(minutes=1)
RETAIN = timedelta(hours=6)


class NoaaPredictionFeed:
    def __init__(self, fetch=fetch_predictions, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch, self._clock = fetch, clock
        self._locks = {county: Lock() for county in STATIONS}
        self._cache = {}

    def get(self, county: str) -> dict:
        with self._locks[county]:
            now = self._clock()
            station = STATIONS[county]["id"]
            cached = self._cache.get(county)
            if cached is None or now >= cached["refreshAt"]:
                start = now.replace(second=0, microsecond=0)
                end = start + timedelta(hours=24)
                try:
                    events = normalize_predictions(self._fetch(station, start, end), station, start, end)
                except (OSError, HTTPException, ValueError):
                    cached = {**(cached or {"events": [], "retrievedAt": None, "validThrough": None, "startsAt": None}),
                              "failed": True, "refreshAt": now + RETRY}
                else:
                    cached = {"events": events, "retrievedAt": now, "validThrough": end, "startsAt": start,
                              "failed": False, "refreshAt": now + REFRESH}
                self._cache[county] = cached
            available = (cached["retrievedAt"] is not None and now - cached["retrievedAt"] <= RETAIN
                         and cached["validThrough"] > now)
            events = [event for event in cached["events"] if datetime.fromisoformat(event["at"]) > now] if available else []
            status = ("stale" if cached["failed"] else "ok" if events else "empty") if available else "unavailable"
            return {"county": county, "stationId": station, "source": SOURCE, "status": status,
                    "events": events, "units": "m", "datum": "MLLW", "refreshFailed": cached["failed"],
                    "retrievedAt": cached["retrievedAt"].isoformat() if cached["retrievedAt"] else None,
                    "startsAt": cached["startsAt"].isoformat() if cached["startsAt"] else None,
                    "validThrough": cached["validThrough"].isoformat() if cached["validThrough"] else None,
                    "checkedAt": now.isoformat()}

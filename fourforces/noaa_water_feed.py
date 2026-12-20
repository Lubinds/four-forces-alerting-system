"""Per-county NOAA observations with independent caches and explicit freshness."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock

if __package__:
    from .noaa_water import SOURCE, STATIONS, fetch_observation, normalize_observation, station_directory
else:
    from noaa_water import SOURCE, STATIONS, fetch_observation, normalize_observation, station_directory

REFRESH = timedelta(minutes=6)
RETRY = timedelta(minutes=1)
FRESH = timedelta(minutes=30)
RETAIN = timedelta(hours=2)


class NoaaWaterFeed:
    def __init__(self, fetch=fetch_observation, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch, self._clock = fetch, clock
        self._locks = {county: Lock() for county in STATIONS}
        self._cache = {}

    def get(self, county: str) -> dict:
        with self._locks[county]:
            now = self._clock()
            cached = self._cache.get(county)
            if cached is None or now >= cached["refreshAt"]:
                try:
                    observation = normalize_observation(self._fetch(STATIONS[county]["id"]), STATIONS[county]["id"], now)
                except (OSError, HTTPException, ValueError):
                    cached = {**(cached or {"observation": None, "retrievedAt": None}),
                              "failed": True, "refreshAt": now + RETRY}
                else:
                    cached = {"observation": observation, "retrievedAt": now.isoformat(),
                              "failed": False, "refreshAt": now + REFRESH}
                self._cache[county] = cached
            observation = cached["observation"]
            if observation:
                age = now - datetime.fromisoformat(observation["observedAt"])
                if age > RETAIN:
                    observation = None
                    status = "unavailable"
                else:
                    status = "stale" if cached["failed"] or age > FRESH else "ok"
            else:
                status = "unavailable" if cached["failed"] else "empty"
            station = {**station_directory(county)[0], "observation": observation, "status": status,
                       "retrievedAt": cached["retrievedAt"], "refreshFailed": cached["failed"]}
            return {"county": county, "source": SOURCE, "status": status,
                    "retrievedAt": cached["retrievedAt"], "checkedAt": now.isoformat(), "stations": [station]}

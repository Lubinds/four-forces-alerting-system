"""Independent county caches and honest USGS observation freshness."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock
from urllib.error import HTTPError

if __package__:
    from . import keys
    from .counties import COUNTY_FIPS
    from .usgs_water import SOURCE, fetch_usgs_water, timestamp
else:
    import keys
    from counties import COUNTY_FIPS
    from usgs_water import SOURCE, fetch_usgs_water, timestamp

FRESH = timedelta(hours=2)
RETAIN = timedelta(hours=24)


class UsgsWaterFeed:
    def __init__(self, fetch=fetch_usgs_water, *, clock=lambda: datetime.now(timezone.utc), authenticated=lambda: bool(keys.usgs())):
        self._fetch, self._clock, self._authenticated = fetch, clock, authenticated
        self._locks = {county: Lock() for county in COUNTY_FIPS}
        self._cache = {}
        self._metadata = {county: {} for county in COUNTY_FIPS}

    def get(self, county):
        with self._locks[county]:
            now = self._clock()
            authenticated = self._authenticated()
            interval = timedelta(minutes=15) if authenticated else timedelta(hours=1)
            cached = self._cache.get(county)
            if cached is None or now >= cached["refreshAt"]:
                try:
                    data = self._fetch(county, now, self._metadata[county])
                    if not isinstance(data, dict) or not isinstance(data.get("stations"), list) or data.get("status") not in ("ok", "partial", "empty"):
                        raise ValueError("Malformed USGS snapshot")
                except (OSError, HTTPException, ValueError) as exc:
                    limited = isinstance(exc, HTTPError) and exc.code == 429
                    retry = timedelta(hours=1) if limited or not authenticated else timedelta(minutes=5)
                    cached = {**(cached or {"data": {"county": county, "source": SOURCE, "stations": [], "status": "unavailable"}, "retrievedAt": None}),
                              "failed": True, "rateLimited": limited, "refreshAt": now + retry}
                else:
                    cached = {"data": data, "retrievedAt": now.isoformat(), "failed": False,
                              "rateLimited": bool(data.get("rateLimited")),
                              "refreshAt": now + (timedelta(hours=1) if data.get("rateLimited") else interval)}
                self._cache[county] = cached
            data = deepcopy(cached["data"])
            statuses = []
            for station in data["stations"]:
                reading_states = []
                for reading in station["readings"]:
                    age = now - timestamp(reading["observedAt"])
                    if age > RETAIN or age < -timedelta(minutes=5):
                        reading["value"], reading["status"] = None, "unavailable"
                    else:
                        reading["status"] = "stale" if cached["failed"] or age > FRESH else "ok"
                    reading_states.append(reading["status"])
                station["status"] = "ok" if "ok" in reading_states else "stale" if "stale" in reading_states else "unavailable"
                statuses.extend(reading_states)
            if cached["failed"]:
                status = "stale" if any(state != "unavailable" for state in statuses) else "unavailable"
            elif data["status"] == "partial":
                status = "partial"
            elif not statuses:
                status = "empty"
            elif all(state == "unavailable" for state in statuses):
                status = "unavailable"
            elif all(state == "stale" for state in statuses):
                status = "stale"
            else:
                status = "partial" if any(state != "ok" for state in statuses) else "ok"
            return {**data, "status": status, "retrievedAt": cached["retrievedAt"], "checkedAt": now.isoformat(),
                    "nextCheckAt": cached["refreshAt"].isoformat(), "refreshFailed": cached["failed"],
                    "rateLimited": cached["rateLimited"], "freshForSeconds": int(FRESH.total_seconds()),
                    "retainForSeconds": int(RETAIN.total_seconds())}

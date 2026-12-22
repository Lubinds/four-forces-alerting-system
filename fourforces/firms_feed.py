"""One regional cache, separate satellite results, and no credential-bearing errors."""

import csv
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock
from urllib.error import HTTPError

if __package__:
    from . import keys
    from .counties import COUNTY_FIPS
    from .firms_detections import PRODUCTS, SOURCE, assign_counties, county_boundaries, fetch_csv, parse_csv
else:
    import keys
    from counties import COUNTY_FIPS
    from firms_detections import PRODUCTS, SOURCE, assign_counties, county_boundaries, fetch_csv, parse_csv


class FirmsFeed:
    def __init__(self, fetch=fetch_csv, *, boundaries=county_boundaries, credential=keys.firms,
                 clock=lambda: datetime.now(timezone.utc)):
        self._fetch, self._boundaries, self._credential, self._clock = fetch, boundaries, credential, clock
        self._lock, self._cache, self._key = Lock(), {}, None

    def get(self, county):
        if county not in COUNTY_FIPS:
            raise ValueError("Unsupported county")
        with self._lock:
            now, key = self._clock(), self._credential()
            if key != self._key:
                self._cache, self._key = {}, key
            base = {"county": county, "source": SOURCE, "configured": bool(key), "detections": [], "unassigned": [],
                    "checkedAt": now.isoformat(), "windowHours": 24, "products": {}, "locationStatus": "unavailable"}
            if not key:
                return {**base, "status": "not_configured", "nextCheckAt": (now + timedelta(minutes=1)).isoformat()}
            detections, products = [], {}
            for product in PRODUCTS:
                cached = self._cache.get(product)
                if cached is None or now >= cached["next"]:
                    try:
                        parsed = parse_csv(self._fetch(product, key), product, now)
                    except (OSError, HTTPException, ValueError, UnicodeError, csv.Error) as exc:
                        limited = isinstance(exc, HTTPError) and exc.code == 429
                        unauthorized = isinstance(exc, HTTPError) and exc.code in (401, 403)
                        cached = {**(cached or {"detections": [], "retrievedAt": None}), "failed": True,
                                  "rateLimited": limited, "next": now + timedelta(minutes=60 if limited or unauthorized else 5)}
                    else:
                        cached = {**parsed, "retrievedAt": now.isoformat(), "failed": False, "rateLimited": False,
                                  "next": now + timedelta(minutes=15)}
                    self._cache[product] = cached
                current = [{**row, "stale": cached["failed"], "retrievedAt": cached["retrievedAt"]}
                           for row in cached["detections"] if datetime.fromisoformat(row["expiresAt"]) > now
                           and datetime.fromisoformat(row["observedAt"]) <= now + timedelta(minutes=5)]
                status = ("stale" if current else "unavailable") if cached["failed"] else (
                    "partial" if cached.get("rejectedCount") else "ok" if current else "empty")
                products[product] = {"status": status, "retrievedAt": cached["retrievedAt"], "rateLimited": cached["rateLimited"],
                                     "rejectedCount": cached.get("rejectedCount", 0), "duplicateCount": cached.get("duplicateCount", 0),
                                     "agedCount": cached.get("agedCount", 0) + len(cached["detections"]) - len(current)}
                detections.extend(current)
            location = "ok"
            try:
                assigned, ambiguous = assign_counties(detections, self._boundaries(now)) if detections else ([], [])
            except (OSError, HTTPException, ValueError, KeyError, TypeError):
                assigned, ambiguous, location = [], [{**row, "locationStatus": "unavailable"} for row in detections], "unavailable"
            states = [item["status"] for item in products.values()]
            if all(state == "unavailable" for state in states):
                status = "unavailable"
            elif location != "ok" or ambiguous or any(state in ("unavailable", "partial", "stale") for state in states):
                status = "stale" if all(state in ("unavailable", "stale") for state in states) and detections else "partial"
            else:
                status = "ok" if any(row["county"] == county for row in assigned) else "empty"
            return deepcopy({**base, "status": status, "products": products, "locationStatus": location,
                             "detections": [row for row in assigned if row["county"] == county], "unassigned": ambiguous,
                             "nextCheckAt": min(item["next"] for item in self._cache.values()).isoformat()})

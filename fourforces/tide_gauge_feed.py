"""One cached NWS request for every tide gauge. Readings keep their own time, so the page can judge their age."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock

if __package__:
    from .tide_gauges import SOURCE, directory, fetch_gauges, normalize_gauges
else:
    from tide_gauges import SOURCE, directory, fetch_gauges, normalize_gauges

REFRESH = timedelta(minutes=6)
RETRY = timedelta(minutes=1)


class TideGaugeFeed:
    def __init__(self, fetch=fetch_gauges, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch, self._clock = fetch, clock
        self._lock, self._gauges, self._failed, self._refresh_at = Lock(), [], False, None

    def get(self) -> dict:
        with self._lock:
            now = self._clock()
            if self._refresh_at is None or now >= self._refresh_at:
                try:
                    self._gauges, self._failed = normalize_gauges(self._fetch(), now), False
                except (OSError, HTTPException, ValueError):
                    self._failed = True  # Keep the last readings: each still carries its own time.
                self._refresh_at = now + (RETRY if self._failed else REFRESH)
            status = "ok" if not self._failed else "stale" if self._gauges else "unavailable"
            return {"source": SOURCE, "status": status, "checkedAt": now.isoformat(),
                    "gauges": self._gauges or directory({})}

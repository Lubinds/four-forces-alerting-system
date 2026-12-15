"""Share one NOAA storm report refresh across local API requests."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from math import ceil
from threading import Lock

if __package__:
    from .storm_reports import OFFICE, PUBLISHER, SOURCE, fetch_storm_reports
else:
    from storm_reports import OFFICE, PUBLISHER, SOURCE, fetch_storm_reports

REFRESH = timedelta(minutes=5)
RETRY = timedelta(minutes=1)
STALE_LIMIT = timedelta(minutes=30)


class StormReportFeed:
    def __init__(self, fetch=fetch_storm_reports, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch = fetch
        self._clock = clock
        self._lock = Lock()
        self._snapshot = None
        self._retrieved_at = None
        self._refresh_at = None
        self._failed = False

    def get(self) -> dict:
        with self._lock:
            now = self._clock()
            if self._refresh_at is None or now >= self._refresh_at:
                self._refresh()
                now = self._clock()

            snapshot = self._snapshot
            if snapshot is None or (self._failed and now - self._retrieved_at >= STALE_LIMIT):
                status, snapshot = "unavailable", {"reports": [], "rejectedCount": 0}
            else:
                status = "stale" if self._failed else "ok"
            return {
                **snapshot,
                "status": status,
                "office": OFFICE,
                "publisher": PUBLISHER,
                "sourceUrl": SOURCE,
                "retrievedAt": self._retrieved_at.isoformat() if self._retrieved_at else None,
                "refreshAfterMs": max(1000, ceil((self._refresh_at - now).total_seconds() * 1000)),
            }

    def _refresh(self) -> None:
        try:
            snapshot = self._fetch()
        except (OSError, HTTPException, ValueError):
            self._failed = True
            self._refresh_at = self._clock() + RETRY
        else:
            self._snapshot = snapshot
            self._retrieved_at = self._clock()
            self._failed = False
            self._refresh_at = self._retrieved_at + REFRESH

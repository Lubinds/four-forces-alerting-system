"""Official road closures for a county, kept apart from street reports (M6.6.4).

M6.6.1 found no official closure source the app may read automatically, so
the default feed has no fetcher and answers "links-only": the official pages
to check, never a closure or an opening. A fetcher (tests, or a source
approved later) returns closure notices in the closure_match format.
"""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock

if __package__:
    from .closure_match import closure_status
else:
    from closure_match import closure_status

REFRESH = timedelta(minutes=5)
RETRY = timedelta(minutes=1)
STALE_LIMIT = timedelta(minutes=30)
# Official pages to check. Miami-Dade's page refused automated requests in
# M6.6.1, so it is linked without its content having been read.
LINKS = {
    "miami-dade": [
        {"agency": "Florida Department of Transportation", "name": "FL511 traffic and closures", "url": "https://www.fl511.com/"},
        {"agency": "Miami-Dade County", "name": "Road and lane closures", "url": "https://www.miamidade.gov/global/transportation/road-closures.page"},
    ],
    "broward": [
        {"agency": "Florida Department of Transportation", "name": "FL511 traffic and closures", "url": "https://www.fl511.com/"},
        {"agency": "Broward County", "name": "Roadway updates", "url": "https://www.broward.org/Closures"},
    ],
}


class RoadClosureFeed:
    def __init__(self, fetch=None, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch = fetch
        self._clock = clock
        self._lock = Lock()
        self._notices = None
        self._retrieved_at = None
        self._refresh_at = None
        self._failed = False

    def get(self, county: str, reports=()) -> dict:
        """Closures for one county and, for each located street report, its closure status."""
        now = self._clock()
        base = {"county": county, "links": LINKS[county], "checkedAt": now.isoformat()}
        if self._fetch is None:
            return {**base, "status": "links-only", "closures": [], "retrievedAt": None, "statusByReport": {}}
        with self._lock:
            if self._refresh_at is None or now >= self._refresh_at:
                self._refresh(now)
            notices, retrieved, failed = self._notices, self._retrieved_at, self._failed
        if notices is None or (failed and now - retrieved >= STALE_LIMIT):
            return {**base, "status": "unavailable", "closures": [], "retrievedAt": None, "statusByReport": {}}
        own = [notice for notice in notices if notice.get("county") == county]
        by_report = {}
        for report in reports:
            if report.get("locationStatus") == "located":
                key = "+".join(report.get("sourceIds") or [report.get("sourceId")])
                by_report[key] = closure_status(report, notices, county, now)
        return {**base, "status": "stale" if failed else "ok", "closures": own,
                "retrievedAt": retrieved.isoformat(), "statusByReport": by_report}

    def _refresh(self, now) -> None:
        try:
            notices = self._fetch()
            if not isinstance(notices, list):
                raise ValueError("Closure source did not return a list")
        except (OSError, HTTPException, ValueError):
            self._failed = True
            self._refresh_at = now + RETRY
        else:
            self._notices, self._retrieved_at, self._failed = notices, now, False
            self._refresh_at = now + REFRESH

"""Short-lived county warning snapshots for the local map."""

from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from threading import Lock


class FloodWarningFeed:
    """Share successful refreshes across tabs and retry upstream failures after 30 seconds."""

    def __init__(self, fetch, *, clock=lambda: datetime.now(timezone.utc)):
        self._fetch = fetch
        self._clock = clock
        self._lock = Lock()
        self._snapshot = None
        self._checked_at = None
        self._retry_at = None
        self._failed = False

    def get(self) -> dict:
        with self._lock:
            now = self._clock()
            if self._retry_at is None or now >= self._retry_at:
                self._refresh()
            now = self._clock()
            if self._snapshot is None or (self._failed and now - self._checked_at >= timedelta(minutes=10)):
                return {"status": "unavailable", "layers": {}, "notices": []}

            notices = [
                notice for notice in self._snapshot["notices"]
                if datetime.fromisoformat(notice["expiresAt"]) > now
            ]
            active_ids = {notice["id"] for notice in notices}
            layers = {
                key: {**layer, "features": [] if self._failed else [
                    feature for feature in layer["features"] if feature["id"] in active_ids
                ]}
                for key, layer in self._snapshot["layers"].items()
            }
            return {"status": "stale" if self._failed else "ok", "layers": layers, "notices": notices}

    def _refresh(self) -> None:
        try:
            snapshot = self._fetch()
        except (OSError, HTTPException, ValueError):  # Includes timeouts, truncated responses and invalid JSON.
            self._failed = True
        else:
            self._snapshot = snapshot
            self._checked_at = self._clock()
            self._failed = False
        self._retry_at = self._clock() + timedelta(seconds=30 if self._failed else 60)

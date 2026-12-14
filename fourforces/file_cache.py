import json
import threading
import time
from pathlib import Path

CACHE_TTL_S = 600
CACHE_PATH = Path(__file__).with_name(".cache.json")


class FileCache:
    """Tiny TTL cache in one JSON file. Expired entries are dropped on write."""

    def __init__(self, path: Path = CACHE_PATH, ttl_s: int = CACHE_TTL_S, clock=time.time):
        self.path, self.ttl_s, self.clock = Path(path), ttl_s, clock
        self._lock = threading.Lock()  # The board runs topics in parallel threads.

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def get(self, key: str):
        with self._lock:
            entry = self._load().get(key)
        if entry and self.clock() - entry["at"] < self.ttl_s:
            return entry["value"]
        return None

    def set(self, key: str, value) -> None:
        now = self.clock()
        with self._lock:
            data = {k: v for k, v in self._load().items() if now - v["at"] < self.ttl_s}
            data[key] = {"at": now, "value": value}
            tmp = self.path.with_name(self.path.name + ".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.path)  # Atomic: readers never see a half-written file.

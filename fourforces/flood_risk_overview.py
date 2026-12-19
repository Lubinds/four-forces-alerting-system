"""The largest high-risk FEMA flood zones (A and V) of a county, merged for the default map view.

FEMA draws its flood hazard layer only at street scale, so the county view uses this snapshot.
It keeps zones of about 1 km² or more, merges each family into one smoothed shape, saves it to
disk and rebuilds it weekly. Zoomed in, the map switches to every zone from fema_zones.py.
"""

import json
import math
import threading
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

if __package__:
    from .counties import COUNTY_BOUNDS, COUNTY_FIPS
    from .flood_alerts import validated_polygon
    from .fema_zones import SOURCE
else:
    from counties import COUNTY_BOUNDS, COUNTY_FIPS
    from flood_alerts import validated_polygon
    from fema_zones import SOURCE

SNAPSHOT_PATH = Path(__file__).with_name(".flood_risk_overview.json")
TILE = 0.45            # Degrees, the same bound as a detailed FEMA view.
PAGE_SIZE = 1000       # FEMA allows up to 2,000 records a page.
MAX_PAGES = 40         # Per tile, a guard against a source that never stops paging.
SIMPLIFY = 0.0015      # Degrees, about 150 m: enough for a county-wide view.
MIN_AREA = 2e-6        # Square degrees, about 2 ha. Smaller slivers vanish at county scale.
LARGE_AREA = 1e-4      # Square degrees, about 1 km²: the zones the county view shows.
SMOOTH = 0.002         # Degrees, about 200 m: closes narrow gaps between neighboring zones.
VERSION = 2            # Snapshots saved in another shape are rebuilt.
MAX_PAYLOAD = 16 * 1024 * 1024
REFRESH_S = 7 * 86400  # FEMA maps change rarely.
RETRY_S = 3600


def fetch_page(fips: str, bounds: tuple[float, float, float, float], offset: int) -> dict:
    """One page of simplified high-risk zones for a county within bounds."""
    query = urlencode({
        "where": f"DFIRM_ID LIKE '{fips}%' AND SFHA_TF='T'",
        "geometry": ",".join(map(str, bounds)),
        "geometryType": "esriGeometryEnvelope", "inSR": 4326, "outSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "DFIRM_ID,FLD_AR_ID,FLD_ZONE",
        "returnGeometry": "true", "geometryPrecision": 4, "maxAllowableOffset": SIMPLIFY,
        "orderByFields": "OBJECTID", "resultOffset": offset, "resultRecordCount": PAGE_SIZE,
        "f": "geojson",
    })
    for attempt in range(3):  # FEMA sometimes resets a connection; a retry usually succeeds.
        try:
            with urlopen(f"{SOURCE}/query?{query}", timeout=30) as response:
                body = response.read(MAX_PAYLOAD + 1)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
    if len(body) > MAX_PAYLOAD:
        raise ValueError("FEMA overview page exceeded its size limit")
    return json.loads(body)


def tiles(county: str) -> list[tuple[float, float, float, float]]:
    """Cover the county's bounds with tiles no larger than TILE degrees."""
    (south, west), (north, east) = COUNTY_BOUNDS[county]
    columns, rows = math.ceil((east - west) / TILE), math.ceil((north - south) / TILE)
    width, height = (east - west) / columns, (north - south) / rows
    return [(round(west + c * width, 5), round(south + r * height, 5),
             round(west + (c + 1) * width, 5), round(south + (r + 1) * height, 5))
            for r in range(rows) for c in range(columns)]


def repaired(geometry):
    """Validate a zone; if simplification made it self-intersect, repair it instead of losing the area."""
    validated = validated_polygon(geometry)
    if validated is not None:
        return validated
    try:
        fixed = shape(geometry).buffer(0)
    except Exception:  # noqa: BLE001  Unreadable geometry is dropped by the caller.
        return None
    if fixed.is_empty or fixed.geom_type not in ("Polygon", "MultiPolygon"):
        return None
    return validated_polygon(json.loads(json.dumps(mapping(fixed))))


def build(county: str, fetch=fetch_page) -> dict:
    """Collect, validate and simplify the county's high-risk zones. Raises if any page fails."""
    fips = COUNTY_FIPS[county]
    seen, zones, dropped = set(), {"A": [], "V": []}, 0
    for bounds in tiles(county):
        for page in range(MAX_PAGES):
            payload = fetch(fips, bounds, page * PAGE_SIZE)
            if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection" or "error" in payload:
                raise ValueError("FEMA returned an invalid feature collection")
            rows = payload.get("features")
            if not isinstance(rows, list):
                raise ValueError("FEMA returned an invalid feature list")
            for row in rows:
                properties = row.get("properties") if isinstance(row, dict) else None
                if not isinstance(properties, dict) or not str(properties.get("DFIRM_ID", "")).startswith(fips):
                    dropped += 1
                    continue
                key = properties.get("FLD_AR_ID")
                if key in seen:
                    continue  # The same zone reached from a neighboring tile.
                validated = repaired(row.get("geometry"))
                if validated is None or validated[1].area < MIN_AREA:
                    dropped += 1
                    continue
                seen.add(key)
                zone = str(properties.get("FLD_ZONE") or "A").upper()
                zones["V" if zone.startswith("V") else "A"].append(validated[1])
            more = payload.get("exceededTransferLimit") is True or (
                isinstance(payload.get("properties"), dict) and payload["properties"].get("exceededTransferLimit") is True)
            if not more and len(rows) < PAGE_SIZE:
                break
        else:
            raise ValueError("FEMA kept paging past the overview limit")
    return merged(zones, dropped)


def merged(zones: dict, dropped: int) -> dict:
    """One smoothed shape per family from the large zones; V comes last so it draws on top."""
    features, total, shown = [], 0.0, 0.0
    for family in ("A", "V"):
        total += sum(polygon.area for polygon in zones[family])
        large = [polygon for polygon in zones[family] if polygon.area >= LARGE_AREA]
        shown += sum(polygon.area for polygon in large)
        if not large:
            continue
        shape_ = unary_union(large).buffer(SMOOTH).buffer(-SMOOTH).simplify(SIMPLIFY / 1.5)
        validated = validated_polygon(json.loads(json.dumps(mapping(shape_)))) if not shape_.is_empty else None
        if validated is not None:
            features.append({"type": "Feature", "geometry": validated[0], "properties": {"zone": family}})
    return {"features": features, "droppedSmall": dropped,
            "zonesShown": sum(polygon.area >= LARGE_AREA for family in zones.values() for polygon in family),
            "zonesTotal": sum(map(len, zones.values())),
            "areaShown": round(shown / total, 3) if total else 0}


class FloodRiskOverview:
    """Serve each county's snapshot from disk, rebuilding it in the background when it is old."""

    def __init__(self, fetch=fetch_page, *, clock=time.time, path: Path | None = SNAPSHOT_PATH,
                 background: bool = True):
        self.fetch, self.clock, self.path, self.background = fetch, clock, path, background
        self._lock = threading.Lock()
        self._building: set[str] = set()
        self._failed_at: dict[str, float] = {}
        self._snapshots = self._load()

    def _load(self) -> dict:
        if self.path is None:
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}
        return {county: entry for county, entry in data.items()
                if county in COUNTY_FIPS and isinstance(entry, dict) and entry.get("version") == VERSION
                and isinstance(entry.get("features"), list)}

    def _save(self) -> None:
        if self.path is None:
            return
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self._snapshots, separators=(",", ":")), encoding="utf-8")
        temporary.replace(self.path)

    def _build(self, county: str) -> None:
        try:
            result = build(county, self.fetch)
        except Exception:  # noqa: BLE001  Any source failure keeps the previous snapshot.
            with self._lock:
                self._failed_at[county] = self.clock()
                self._building.discard(county)
            return
        with self._lock:
            self._snapshots[county] = {**result, "builtAt": self.clock(), "source": SOURCE, "version": VERSION}
            self._failed_at.pop(county, None)
            self._building.discard(county)
            self._save()

    def warm(self) -> None:
        """Start building any missing or old county snapshot."""
        for county in COUNTY_FIPS:
            self._maybe_build(county)

    def _maybe_build(self, county: str) -> None:
        with self._lock:
            snapshot = self._snapshots.get(county)
            fresh = snapshot and self.clock() - snapshot.get("builtAt", 0) < REFRESH_S
            waiting = self.clock() - self._failed_at.get(county, -RETRY_S) < RETRY_S
            if fresh or waiting or county in self._building:
                return
            self._building.add(county)
        if self.background:
            threading.Thread(target=self._build, args=(county,), daemon=True).start()
        else:
            self._build(county)

    def get(self, county: str) -> dict:
        self._maybe_build(county)
        with self._lock:
            snapshot = self._snapshots.get(county)
            building, failed = county in self._building, county in self._failed_at
        if snapshot is None:
            return {"status": "loading" if building else "unavailable", "features": []}
        old = self.clock() - snapshot["builtAt"] >= REFRESH_S
        return {"status": "stale" if old and failed else "ok", "features": snapshot["features"],
                "zonesShown": snapshot["zonesShown"], "zonesTotal": snapshot["zonesTotal"],
                "areaShown": snapshot["areaShown"],
                "builtAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(snapshot["builtAt"]))}

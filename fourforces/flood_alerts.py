"""Select official flood notices for the county map from NWS GeoJSON."""

import re
from datetime import datetime, timezone
from math import isfinite
from urllib.parse import unquote

from shapely.errors import GEOSException
from shapely.geometry import shape

ALERT_URL = "https://api.weather.gov/alerts/"
ALERT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9:._-]*")
NO_SENT_TIME = datetime.min.replace(tzinfo=timezone.utc)


def _alert_url_id(value):
    if isinstance(value, str) and value.startswith(ALERT_URL):
        identifier = unquote(value[len(ALERT_URL):])
        if ALERT_ID.fullmatch(identifier):
            return identifier
    return None


def _timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    return stamp if stamp.tzinfo else None


def _references(properties):
    references = properties.get("references")
    if not isinstance(references, list):
        return
    for reference in references:
        if not isinstance(reference, dict):
            continue
        identifier = reference.get("identifier")
        if isinstance(identifier, str) and ALERT_ID.fullmatch(identifier):
            yield identifier
        else:
            identifier = _alert_url_id(reference.get("@id"))
            if identifier:
                yield identifier


# One map layer per topic: Air's storms and smoke, Water's two flood topics and rip currents, Fire's heat and wildfire.
LAYER_TOPICS = {
    "storms": "storms", "smoke": "smoke", "flood": "rain_flooding", "coastal": "coastal_flooding",
    "rip": "rip_currents", "heat": "heat", "wildfire": "wildfire",
}


def select_flood_alerts(features: list[dict], topics: dict, *, now: datetime) -> list[dict]:
    """Return current notices and their source geometry for later validation."""
    layer_of = {event: layer for layer, topic in LAYER_TOPICS.items() for event in topics[topic].get("nws_events", ())}
    allowed = set(layer_of)

    latest = {}
    withdrawn = set()
    for feature in features:
        properties = feature["properties"]
        source = properties.get("@id") or feature.get("id")
        identifier = _alert_url_id(source)
        if properties.get("status") != "Actual" or not identifier:
            continue
        message = properties.get("messageType")
        if message == "Cancel":
            withdrawn.add(identifier)
            withdrawn.update(_references(properties))
            continue
        if message == "Update":
            withdrawn.update(_references(properties))
        event = properties.get("event")
        if message not in ("Alert", "Update") or not isinstance(event, str) or event not in allowed:
            continue
        sent = _timestamp(properties.get("sent")) or NO_SENT_TIME
        if identifier not in latest or sent > latest[identifier][0]:
            latest[identifier] = (sent, feature, source)

    selected = []
    for identifier, (_, feature, source) in latest.items():
        if identifier in withdrawn:
            continue
        properties = feature["properties"]
        ends = _timestamp(properties.get("ends"))
        expires = _timestamp(properties.get("expires"))
        active_until = min(ends, expires) if ends and expires else ends or expires
        if not active_until or active_until <= now:
            continue
        event = properties["event"]
        area, headline = properties.get("areaDesc"), properties.get("headline")
        selected.append({
            "type": "Feature",
            "id": identifier,
            "geometry": feature.get("geometry"),
            "properties": {
                "event": event,
                "layer": layer_of[event],
                "area": area if isinstance(area, str) else "",
                "headline": headline if isinstance(headline, str) and headline else event,
                "endsAt": (ends or active_until).isoformat(),
                "expiresAt": active_until.isoformat(),
                "url": source,
            },
        })
    return selected


def _valid_position(position) -> bool:
    if not isinstance(position, list) or len(position) not in (2, 3):
        return False
    if any(type(value) not in (int, float) for value in position):
        return False
    lon, lat, *altitude = position
    return -180 <= lon <= 180 and -90 <= lat <= 90 and all(isfinite(value) for value in altitude)


def _valid_polygon(rings) -> bool:
    return isinstance(rings, list) and bool(rings) and all(
        isinstance(ring, list) and len(ring) >= 4 and ring[0] == ring[-1] and all(map(_valid_position, ring))
        for ring in rings
    )


def validated_polygon(geometry):
    """Check GeoJSON rings and return the geometry and parsed polygon."""
    if not isinstance(geometry, dict):
        return None
    kind, coordinates = geometry.get("type"), geometry.get("coordinates")
    if kind not in ("Polygon", "MultiPolygon") or not isinstance(coordinates, list):
        return None
    polygons = [coordinates] if kind == "Polygon" else coordinates
    try:
        if not polygons or not all(map(_valid_polygon, polygons)):
            return None
        # Check topology after structural validation. Shapely can automatically
        # close rings on construction, so it cannot check the source ring closure.
        candidate = {"type": kind, "coordinates": coordinates}
        polygon = shape(candidate)
        if not polygon.is_empty and polygon.is_valid:
            return candidate, polygon
    except (GEOSException, TypeError, ValueError, OverflowError):
        return None
    return None


def warning_geometry(geometry) -> dict | None:
    """Keep the original rings of a valid GeoJSON polygon or multipolygon."""
    validated = validated_polygon(geometry)
    return validated[0] if validated else None


def flood_snapshot(features: list[dict], topics: dict, *, now: datetime) -> dict:
    """Return one drawable feature collection per layer and every current text notice."""
    layers = {
        key: {"type": "FeatureCollection", "features": [], "updatedAt": now.isoformat()}
        for key in LAYER_TOPICS
    }
    notices = []
    for feature in select_flood_alerts(features, topics, now=now):
        geometry = warning_geometry(feature["geometry"])
        properties = feature["properties"]
        notices.append({"id": feature["id"], **properties, "hasGeometry": geometry is not None})
        if geometry is not None:
            layers[properties["layer"]]["features"].append({**feature, "geometry": geometry})
    return {"layers": layers, "notices": notices}

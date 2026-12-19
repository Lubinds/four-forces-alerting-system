"""Official closure matching rules (M6.6.2). Functions only.

M6.6.1 found no official closure source the app may read automatically, so
these rules are the gate a future source must pass. They never state that a
road is open: without a matching current notice, closure status is unknown.

A closure notice is a dict:
    id, agency, sourceUrl, county ("miami-dade" | "broward"), road,
    geometry (GeoJSON LineString for the closed segment, from the source),
    direction ("NB" | "SB" | "EB" | "WB" | "both"),
    lanesClosed and lanesTotal (ints; lanesTotal may be None if unstated),
    startsAt and endsAt (ISO 8601 with a time zone; endsAt may be None for
    "until further notice", startsAt is required).

A street report is a located county record from storm_report_locations.
"""

import re
from datetime import datetime

from shapely.geometry import Point, shape

if __package__:
    from .storm_report_locations import MERGE_DISTANCE, _key, _same_road
else:
    from storm_report_locations import MERGE_DISTANCE, _key, _same_road

DIRECTIONS = {"NB": "northbound", "SB": "southbound", "EB": "eastbound", "WB": "westbound"}
STATED = re.compile(r"\b(north|south|east|west)\s*-?\s*bound\b", re.IGNORECASE)


def _time(value):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.tzinfo else None


def stated_directions(remarks):
    """Directions a report states in its remarks, as NB/SB/EB/WB codes."""
    return {f"{word[0].upper()}B" for word in STATED.findall(remarks or "")}


def _period(notice, now):
    """Return None when the notice is current, otherwise why it is not."""
    starts, ends = _time(notice.get("startsAt")), notice.get("endsAt")
    if starts is None:
        return "undated"
    if starts > now:
        return "not-started"
    if ends is not None:
        ends = _time(ends)
        if ends is None:
            return "undated"
        if ends <= now:
            return "expired"
    return None


def _on_segment(notice, report):
    """The report's pin lies on the notice's segment, and the segment is on a road the report names."""
    point = (report.get("mappedPoint") or {}).get("coordinates")
    try:
        segment = shape(notice["geometry"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return False
    if not point or segment.geom_type != "LineString" or not segment.is_valid:
        return False
    if segment.distance(Point(point)) > MERGE_DISTANCE:
        return False
    road = _key(notice.get("road", ""))
    named = [_key(name) for name in report.get("roads", [])]
    return bool(road) and any(_same_road(name, road) or _same_road(road, name) for name in named)


def check_closure(report, notice, county, now):
    """Classify one notice against one report.

    Returns {"match": "closed" | "partial", ...} for a matching current notice,
    or {"match": None, "reason": ...}. The reason never implies the road is open.
    """
    if notice.get("county") != county:
        return {"match": None, "reason": "other-county"}
    if report.get("locationStatus") != "located":
        return {"match": None, "reason": "no-pin"}
    reason = _period(notice, now)
    if reason:
        return {"match": None, "reason": reason}
    if not _on_segment(notice, report):
        return {"match": None, "reason": "other-segment"}
    direction = notice.get("direction")
    stated = stated_directions(report.get("remarks"))
    if direction not in {*DIRECTIONS, "both"}:
        return {"match": None, "reason": "no-direction"}
    if stated and direction != "both" and direction not in stated:
        return {"match": None, "reason": "other-direction"}
    closed, total = notice.get("lanesClosed"), notice.get("lanesTotal")
    if not isinstance(closed, int) or closed < 1:
        return {"match": None, "reason": "no-lanes"}
    full = isinstance(total, int) and closed >= total
    return {
        "match": "closed" if full else "partial",
        "direction": direction,
        "lanesClosed": closed,
        "lanesTotal": total if isinstance(total, int) else None,
        "notice": {key: notice.get(key) for key in ("id", "agency", "sourceUrl", "road", "startsAt", "endsAt")},
    }


def closure_status(report, notices, county, now):
    """Closure status for one street report.

    "closed" or "partial" only for a current official notice on the same
    segment and direction; otherwise "unknown". Every matching notice is kept
    and attributed: a full closure in one direction and a lane closure in the
    other are both shown, never merged. A flood report alone never makes a
    road closed, and an expired notice never makes it open.
    """
    matches, excluded = [], {}
    for notice in notices:
        result = check_closure(report, notice, county, now)
        if result["match"]:
            matches.append(result)
        else:
            excluded[result["reason"]] = excluded.get(result["reason"], 0) + 1
    status = "closed" if any(m["match"] == "closed" for m in matches) else "partial" if matches else "unknown"
    return {"status": status, "matches": matches, "excluded": excluded}

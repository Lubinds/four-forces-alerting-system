"""Approximate Boil water pins: the county's places named in each boil-water finding.

No utility publishes boil-water notices as map data, so a pin sits on the named
city or neighborhood's marker point, never on the affected blocks. Each place
keeps the finding texts that named it, so the popup says why it is pinned.
"""

import re

TOPIC = "boil_water"


def places_named(text: str, areas: list[dict]) -> list[str]:
    """Ids of the areas named in `text`, in reading order. Longer names are matched first,
    so "North Miami Beach" is not also "Miami Beach"."""
    found, taken = {}, []
    for area in sorted(areas, key=lambda item: len(item["name"]), reverse=True):
        pattern = r"(?<![\w-])" + re.escape(area["name"]).replace(r"\ ", r"\s+") + r"(?![\w-])"
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            span = range(match.start(), match.end())
            if any(span.start < other.stop and other.start < span.stop for other in taken):
                continue  # Part of a longer name already found.
            taken.append(span)
            found.setdefault(area["id"], match.start())
    return sorted(found, key=found.get)


def boil_water_places(data: dict, city: dict) -> list[dict]:
    """Pins for one boil-water brief: each named place once, with the findings that name it."""
    areas = [area for area in city["neighborhoods"] if isinstance(area.get("lat"), (int, float))]
    by_id = {area["id"]: area for area in areas}
    places: dict[str, dict] = {}
    for finding in data.get("findings") or []:
        text = str(finding.get("text") or "")
        # Only the finding's own words: its scope is the searched area, which says nothing about the notice.
        for area_id in places_named(text, areas):
            area = by_id[area_id]
            place = places.setdefault(area_id, {key: area[key] for key in ("id", "name", "lat", "lon")} | {"findings": []})
            if text and text not in place["findings"]:
                place["findings"].append(text)
    return list(places.values())


def add_boil_water_places(data: dict, city: dict) -> dict:
    """Adds `places` to a boil-water brief, or to the boil-water brief of a board. Other topics are unchanged."""
    if data.get("kind") == "board":
        brief = data.get("briefs", {}).get(TOPIC)
        if brief is not None:
            brief["places"] = boil_water_places(brief, city)
    elif data.get("topic") == TOPIC:
        data["places"] = boil_water_places(data, city)
    return data

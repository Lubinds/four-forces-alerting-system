"""Synthetic Florida Healthy Beaches rows, shaped like the Department of Health layer's attributes."""

DETAIL = ("https://www.floridahealth.gov/community-environmental-public-health/environmental-public-health/"
          "water-quality/beach-water-quality/beach-detail/")


def row(county, name, lat, lon, beach_id, link=None):
    return {"County": county, "SPLocation": name, "SPLat": lat, "SPLong": lon, "EPAbeachID": beach_id,
            "Link": link or f"{DETAIL}?County={county}&SPLocation={name.replace(' ', '+')}"}


def beach_rows() -> list[dict]:
    """One site per county."""
    return [
        row("Dade", "HAULOVER BEACH SOUTH", 25.90283093, -80.12177588, "FL329130"),
        row("Broward", "BAHIA MAR", 26.11286112, -80.10441667, "FL557837"),
    ]

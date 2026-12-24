"""Synthetic NWS gauge list in the live feed's shape; never observations."""

from datetime import timedelta

from tide_gauges import GAUGES

HEIGHTS = {"no_flooding": -0.4, "action": 1.1, "minor": 1.4, "moderate": 1.9, "major": 2.7}


def gauge_response(now, levels=None, minutes=10):
    """levels: {gauge id: flood category}; every other gauge reads below flood stage."""
    observed = (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"gauges": [{"lid": lid, "name": gauge["name"], "latitude": gauge["lat"], "longitude": gauge["lon"],
                        "status": {"observed": {"primary": HEIGHTS.get(category, -999), "primaryUnit": "ft",
                                                "floodCategory": category, "validTime": observed}}}
                       for lid, gauge in GAUGES.items()
                       for category in [(levels or {}).get(lid, "no_flooding")]]}

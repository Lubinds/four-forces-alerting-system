"""County choices for the FourForces web app and CLI."""

import json
from copy import deepcopy
from pathlib import Path

DEFAULT_COUNTY = "miami-dade"
COUNTY_BOUNDS = {
    "miami-dade": [[25.12, -80.88], [25.98, -80.10]],
    "broward": [[25.95, -80.88], [26.36, -80.05]],
}
COUNTY_FIPS = {"miami-dade": "12086", "broward": "12011"}
BROWARD_CONFIG = Path(__file__).with_name("broward.json")
MIAMI_CONFIG = Path(__file__).with_name("miami.json")


def load_city(path: Path = MIAMI_CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_county(county: str) -> dict:
    if county not in COUNTY_BOUNDS:
        raise ValueError(f"Unknown county '{county}'.")
    miami = load_city()
    return miami if county == DEFAULT_COUNTY else broward_config(miami)


def broward_config(miami: dict) -> dict:
    """Load Broward municipalities and reuse approved regional topics."""
    city = deepcopy(miami)
    broward = load_city(BROWARD_CONFIG)
    overrides = broward.pop("topic_overrides")
    city.update(broward)
    for topic, policy in overrides.items():
        city["topics"][topic].update(policy)
    return city

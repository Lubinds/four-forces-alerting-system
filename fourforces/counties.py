"""County choices for the South Florida web map."""

from copy import deepcopy

COUNTY_BOUNDS = {
    "miami-dade": [[25.12, -80.88], [25.98, -80.10]],
    "broward": [[25.95, -80.88], [26.36, -80.05]],
}
COUNTY_FIPS = {"miami-dade": "12086", "broward": "12011"}


def broward_config(miami: dict) -> dict:
    """Reuse regional topics and sources for county-wide Broward searches."""
    city = deepcopy(miami)
    city["_meta"]["city_id"] = "broward"
    city["county"] = {
        "name": "Broward County", "state": "FL", "aliases": ["Broward"],
        "official_domains": ["broward.org"], "nws_same_code": "012011", "nws_county_zone": "FLC011",
    }
    city["neighborhoods"] = []
    local_domains = {"fdotmiamidade.com", "northmiamifl.gov", "citynmb.com"}
    for topic in city["topics"].values():
        topic["official_domains"] = [host for host in topic["official_domains"] if host not in local_domains]
        topic["lookup_links"] = [link for link in topic.get("lookup_links", []) if "miami" not in link["url"]]
    return city

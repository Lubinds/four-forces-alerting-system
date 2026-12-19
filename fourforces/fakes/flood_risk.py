"""Synthetic FEMA pages for the high-risk flood zone overview. Tests never call hazards.fema.gov."""

# One high-risk A zone and one V zone per county, both well inside the county-wide view.
ZONES = {
    "12086": [("fixture-md-a", "AE", (-80.37, 25.80)), ("fixture-md-v", "VE", (-80.14, 25.70))],
    "12011": [("fixture-bw-a", "AE", (-80.20, 26.10)), ("fixture-bw-v", "VE", (-80.10, 26.20))],
}


def square(lon, lat, half=0.02):
    return {"type": "Polygon", "coordinates": [[
        [lon - half, lat - half], [lon + half, lat - half], [lon + half, lat + half],
        [lon - half, lat + half], [lon - half, lat - half]]]}


def flood_risk_page(fips, bounds, offset):
    """One FEMA-shaped page: the county's zones whose centers fall inside the tile."""
    west, south, east, north = bounds
    features = [] if offset else [
        {"type": "Feature", "geometry": square(lon, lat),
         "properties": {"DFIRM_ID": f"{fips}C", "FLD_AR_ID": key, "FLD_ZONE": zone}}
        for key, zone, (lon, lat) in ZONES[fips] if west <= lon < east and south <= lat < north
    ]
    return {"type": "FeatureCollection", "features": features}

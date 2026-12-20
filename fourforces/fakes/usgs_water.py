"""Synthetic USGS OGC features in both counties; no saved live measurements."""

SITES = {"miami-dade": ("USGS-02286328", "C-8 CANAL AT NORTH MIAMI (TEST)", -80.19497, 25.90022, "086"),
         "broward": ("USGS-261300080280001", "N. NEW RIVER CANAL (TEST)", -80.45989, 26.22914, "011")}


def feature_collection(features, more=False):
    return {"type": "FeatureCollection", "features": features, "links": [{"rel": "next", "href": "https://untrusted.example/next"}] if more else []}


def source_rows(county, now):
    sid, name, lon, lat, code = SITES[county]
    geometry = {"type": "Point", "coordinates": [lon, lat]}
    station = {"type": "Feature", "id": sid, "geometry": geometry,
               "properties": {"id": sid, "monitoring_location_name": name, "state_code": "12", "county_code": code,
                              "site_type": "Canal", "vertical_datum": "NAVD88"}}
    latest, definitions = [], []
    for index, parameter in enumerate(("00065", "00060")):
        series = f"test-{county}-{parameter}"
        units = "ft" if parameter == "00065" else "ft^3/s"
        latest.append({"type": "Feature", "id": f"unstable-row-{index}", "geometry": geometry,
            "properties": {"monitoring_location_id": sid, "time_series_id": series, "parameter_code": parameter,
                           "statistic_id": "00011", "time": now.isoformat(), "value": "2.64" if index == 0 else "-15.2",
                           "unit_of_measure": units, "approval_status": "Provisional", "qualifier": None}})
        definitions.append({"type": "Feature", "id": series, "properties": {"id": series,
            "monitoring_location_id": sid, "parameter_code": parameter, "unit_of_measure": units,
            "statistic_id": "00011", "computation_identifier": "Instantaneous", "primary": "Primary",
            "sublocation_identifier": "UPSTREAM" if index == 0 else None, "web_description": None}})
    return latest, {sid: station}, {row["id"]: row for row in definitions}


def snapshot(county, now, metadata):
    if __package__ and "." in __package__:
        from ..usgs_water import normalize_snapshot
    else:
        from usgs_water import normalize_snapshot
    latest, locations, series = source_rows(county, now)
    return normalize_snapshot(county, latest, locations, series, now)

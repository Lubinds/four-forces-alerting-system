"""Modern USGS surface-water retrieval and normalization; no flood inference."""

import json
import math
import re
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

if __package__:
    from . import keys
    from .counties import COUNTY_BOUNDS, COUNTY_FIPS
else:
    import keys
    from counties import COUNTY_BOUNDS, COUNTY_FIPS

SOURCE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections"
PARAMETERS = {"00065": {"units": "ft", "reference": "local_gage_zero"},
              "00060": {"units": "ft^3/s", "reference": "discharge"}}
PAGE_SIZE = 500
MAX_PAGES = 3
MAX_STATIONS = 200
METADATA_AGE = timedelta(hours=24)
LOCATION_ID = re.compile(r"USGS-\d{8,15}\Z")
SERIES_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")


def timestamp(value) -> datetime:
    if not isinstance(value, str):
        raise ValueError("USGS time missing")
    time = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if time.utcoffset() is None:
        raise ValueError("USGS time has no time zone")
    return time.astimezone(timezone.utc)


def feature_properties(feature):
    properties = feature.get("properties") if isinstance(feature, dict) else None
    return properties if isinstance(properties, dict) else {}


def request_collection(collection: str, query: dict) -> dict:
    if collection not in ("latest-continuous", "monitoring-locations", "time-series-metadata"):
        raise ValueError("Unknown USGS collection")
    headers = {"Accept": "application/geo+json", "User-Agent": "FourForcesWatch/0.1"}
    if key := keys.usgs():
        headers["X-Api-Key"] = key
    url = f"{SOURCE}/{collection}/items?{urlencode({'f': 'json', 'limit': PAGE_SIZE, **query})}"
    with urlopen(Request(url, headers=headers), timeout=12) as response:
        raw = response.read(5_000_001)
    if len(raw) > 5_000_000:
        raise ValueError("USGS response too large")
    body = json.loads(raw)
    if not isinstance(body, dict) or body.get("type") != "FeatureCollection" or not isinstance(body.get("features"), list):
        raise ValueError("USGS did not return features")
    return body


def pages(collection, query, request, max_pages=MAX_PAGES):
    """Use bounded local offsets, never follow a provider URL to another host."""
    features, offset = [], 0
    for _ in range(max_pages):
        body = request(collection, {**query, "offset": offset})
        rows = body.get("features")
        if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
            raise ValueError("Malformed USGS page")
        features.extend(rows)
        offset += len(rows)
        links = body.get("links") or []
        if not isinstance(links, list):
            raise ValueError("Malformed USGS page links")
        more = any(link.get("rel") == "next" for link in links if isinstance(link, dict))
        matched = body.get("numberMatched")
        more = more or (isinstance(matched, int) and matched > offset)
        if not more:
            return features, False
        if not rows:
            break
    return features, True


def metadata_records(collection, ids, cache, now, request):
    store = cache.setdefault(collection, {"fetchedAt": {}, "items": {}})
    wanted = sorted(sid for sid in ids if sid not in store["items"] or
                    now - store["fetchedAt"][sid] > METADATA_AGE)
    partial = False
    for offset in range(0, len(wanted), 100):
        batch = wanted[offset:offset + 100]
        query = {"filter": "id IN (" + ",".join(f"'{sid}'" for sid in batch) + ")", "filter-lang": "cql2-text"}
        try:
            rows, truncated = pages(collection, query, request, max_pages=1)
            found = set()
            for row in rows:
                sid = row.get("id") if isinstance(row, dict) else None
                if sid in batch:
                    store["items"][sid] = row
                    store["fetchedAt"][sid] = now
                    found.add(sid)
            partial = partial or truncated or found != set(batch)
        except (OSError, HTTPException, ValueError) as exc:
            partial = True
            if isinstance(exc, HTTPError) and exc.code == 429:
                cache["rateLimited"] = True
            break  # Do not hammer the provider after a quota or source failure.
    return store["items"], partial


def point(feature):
    geometry = feature.get("geometry") or {}
    coordinates = geometry.get("coordinates")
    if geometry.get("type") != "Point" or not isinstance(coordinates, list) or len(coordinates) < 2:
        raise ValueError("USGS station has no point")
    if any(isinstance(value, bool) for value in coordinates[:2]):
        raise ValueError("Invalid coordinate")
    lon, lat = map(float, coordinates[:2])
    if not math.isfinite(lon) or not math.isfinite(lat):
        raise ValueError("Invalid coordinate")
    return lon, lat


def station_record(feature, county):
    sid, properties = feature["id"], feature["properties"]
    if not LOCATION_ID.fullmatch(sid) or properties.get("state_code") != "12" or properties.get("county_code") != COUNTY_FIPS[county][2:]:
        raise ValueError("USGS county identity mismatch")
    if properties.get("id", sid) != sid:
        raise ValueError("USGS station identity mismatch")
    lon, lat = point(feature)
    (south, west), (north, east) = COUNTY_BOUNDS[county]
    if not south - .05 <= lat <= north + .05 or not west - .05 <= lon <= east + .05:
        raise ValueError("USGS point outside county vicinity")
    name = properties.get("monitoring_location_name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("USGS station name missing")
    return {"id": sid, "county": county, "name": name[:300], "lat": lat, "lon": lon,
            "siteType": str(properties.get("site_type") or ""),
            "url": f"https://waterdata.usgs.gov/monitoring-location/{sid}/", "readings": []}


def reading_record(feature, station, series, now):
    properties = feature["properties"]
    definition = series["properties"]
    sid, code = properties["time_series_id"], properties["parameter_code"]
    expected = PARAMETERS.get(code)
    if not expected or not SERIES_ID.fullmatch(sid) or series["id"] != sid:
        raise ValueError("Unsupported USGS time series")
    if properties["monitoring_location_id"] != station["id"] or definition.get("monitoring_location_id") != station["id"]:
        raise ValueError("USGS observation identity mismatch")
    if (definition.get("parameter_code") != code or properties.get("unit_of_measure") != expected["units"]
            or definition.get("unit_of_measure") != expected["units"]
            or definition.get("statistic_id") != properties.get("statistic_id")
            or definition.get("computation_identifier") != "Instantaneous" or definition.get("primary") != "Primary"):
        raise ValueError("USGS reference, unit or computation mismatch")
    lon, lat = point(feature)
    if abs(lon - station["lon"]) > .01 or abs(lat - station["lat"]) > .01:
        raise ValueError("USGS observation point mismatch")
    observed = timestamp(properties["time"])
    if observed > now + timedelta(minutes=5) or observed < now - timedelta(hours=24):
        raise ValueError("USGS observation outside current window")
    if isinstance(properties["value"], bool):
        raise ValueError("Invalid USGS value")
    value = float(properties["value"])
    if not math.isfinite(value):
        raise ValueError("Invalid USGS value")
    approval = properties.get("approval_status") or "Unknown"
    if not isinstance(approval, str):
        raise ValueError("Malformed USGS approval")
    qualifiers = properties.get("qualifier") or []
    if isinstance(qualifiers, str):
        qualifiers = [qualifiers]
    if not isinstance(qualifiers, list) or any(not isinstance(item, str) for item in qualifiers):
        raise ValueError("Malformed USGS qualifiers")
    return {"seriesId": sid, "parameterCode": code, "statisticId": properties.get("statistic_id"),
            "value": value, **expected, "observedAt": observed.isoformat(),
            "quality": {"Provisional": "provisional", "Approved": "approved"}.get(approval, "unknown"),
            "approvalStatus": approval[:80], "qualifiers": [item[:100] for item in qualifiers[:20]],
            "sublocation": str(definition.get("sublocation_identifier") or "")[:200],
            "description": str(definition.get("web_description") or "")[:300]}


def normalize_snapshot(county, features, locations, series, now, *, partial=False):
    stations, rejected, duplicates = {}, 0, 0
    for feature in locations.values():
        try:
            station = station_record(feature, county)
            stations[station["id"]] = station
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    latest, conflicts = {}, set()
    for feature in features:
        try:
            properties = feature["properties"]
            station = stations[properties["monitoring_location_id"]]
            record = reading_record(feature, station, series[properties["time_series_id"]], now)
            key = (station["id"], record["seriesId"])
            previous = latest.get(key)
            if previous and previous["observedAt"] == record["observedAt"]:
                if previous != record:
                    conflicts.add(key)
                else:
                    duplicates += 1
            elif previous is None or record["observedAt"] > previous["observedAt"]:
                latest[key] = record
        except (ValueError, KeyError, TypeError, AttributeError):
            rejected += 1
    for key, record in latest.items():
        if key not in conflicts:
            stations[key[0]]["readings"].append(record)
    active_ids = {sid for feature in features if isinstance(sid := feature_properties(feature).get("monitoring_location_id"), str)}
    result = [station for sid, station in sorted(stations.items()) if sid in active_ids]
    partial = partial or bool(rejected or conflicts)
    return {"county": county, "source": SOURCE, "status": "partial" if partial else "ok" if result else "empty",
            "stations": result, "recordCount": len(features), "rejectedCount": rejected + len(conflicts),
            "duplicateCount": duplicates, "coverageLimited": partial}


def fetch_usgs_water(county, now, metadata, request=request_collection):
    metadata["rateLimited"] = False
    start, end = now - timedelta(hours=24), now + timedelta(minutes=5)
    features, truncated = pages("latest-continuous", {"state_code": "12", "county_code": COUNTY_FIPS[county][2:],
        "datetime": f"{start.isoformat()}/{end.isoformat()}", "filter": "parameter_code IN ('00060','00065')",
        "filter-lang": "cql2-text", "properties": "monitoring_location_id,time_series_id,parameter_code,statistic_id,time,value,unit_of_measure,approval_status,qualifier"}, request)
    ids = sorted({sid for row in features if isinstance(sid := feature_properties(row).get("monitoring_location_id"), str)
                  and LOCATION_ID.fullmatch(sid)})
    limited = len(ids) > MAX_STATIONS
    ids = ids[:MAX_STATIONS]
    selected = [row for row in features if feature_properties(row).get("monitoring_location_id") in ids]
    series_ids = {sid for row in selected if isinstance(sid := feature_properties(row).get("time_series_id"), str)
                  and SERIES_ID.fullmatch(sid)}
    locations, location_partial = metadata_records("monitoring-locations", ids, metadata, now, request)
    series, series_partial = metadata_records("time-series-metadata", series_ids, metadata, now, request)
    result = normalize_snapshot(county, selected, locations, series, now,
                                partial=truncated or limited or location_partial or series_partial or len(selected) != len(features))
    return {**result, "rateLimited": metadata["rateLimited"]}

"""Offline checks for source coordinates and county membership in the storm report resolver.

The county shapes copy the real Miami-Dade/Broward line: about 25.957 N west of
-80.2 and about 25.974 N toward the coast. NWS points are rounded to 0.01 degrees.
"""

import pytest
from shapely.geometry import box, mapping, LineString
from shapely.ops import unary_union

import storm_report_locations as locations

MIAMI_DADE = unary_union([box(-80.9, 25.1, -80.0, 25.957), box(-80.2, 25.957, -80.0, 25.974)])
BROWARD = box(-80.9, 25.957, -80.0, 26.35).difference(MIAMI_DADE)


def road(name, *points):
    return {"properties": {"NAME": name}, "geometry": mapping(LineString(points))}


@pytest.fixture
def census(monkeypatch):
    roads = []
    monkeypatch.setattr(locations, "_counties", lambda bucket: {"12086": MIAMI_DADE, "12011": BROWARD})
    monkeypatch.setattr(locations, "_roads", lambda lon, lat, bucket: roads)
    return roads


def report(source_id, coordinates, remarks="Flooding reported."):
    geometry = None if coordinates is None else {"type": "Point", "coordinates": coordinates}
    return {"sourceId": source_id, "event": "Flood", "observedAt": "2024-06-12T19:00:00+00:00",
            "location": "Test", "remarks": remarks, "geometry": geometry}


def ids(result):
    return {key: [r["sourceId"] for r in result[key]] for key in ("reports", "unassigned")}


def test_points_on_each_side_of_the_shared_boundary_join_only_their_county(census):
    points = {1: [-80.30, 25.94], 2: [-80.30, 25.98], 3: [-80.14, 25.96], 4: [-80.14, 25.99]}
    reports = [report(key, value, f"Flooding report {key}.") for key, value in points.items()]
    assert ids(locations.locate_reports(reports, "miami-dade")) == {"reports": [1, 3], "unassigned": []}
    assert ids(locations.locate_reports(reports, "broward")) == {"reports": [2, 4], "unassigned": []}


@pytest.mark.parametrize("coordinates", [[-80.30, 25.96], [-80.14, 25.97]])
def test_rounded_points_spanning_the_boundary_stay_unassigned_without_a_pin(census, coordinates):
    for county in ("miami-dade", "broward"):
        result = locations.locate_reports([report(1, coordinates)], county)
        assert ids(result) == {"reports": [], "unassigned": [1]}
        assert result["unassigned"][0]["mappedPoint"] is None


def test_a_unique_crossing_settles_a_spanning_point_inside_one_county(census):
    census += [road("Alpha St", (-80.32, 25.962), (-80.28, 25.962)),
               road("Beta Ave", (-80.302, 25.95), (-80.302, 25.97))]
    item = report(1, [-80.30, 25.96], "Water over the road at Alpha Street and Beta Avenue.")
    broward = locations.locate_reports([item], "broward")
    assert ids(broward) == {"reports": [1], "unassigned": []}
    assert broward["reports"][0]["mappedPoint"]["coordinates"] == pytest.approx([-80.302, 25.962])
    assert ids(locations.locate_reports([item], "miami-dade")) == {"reports": [], "unassigned": []}


def test_a_crossing_on_the_boundary_line_does_not_pick_a_county(census):
    census += [road("Alpha St", (-80.32, 25.957), (-80.28, 25.957)),
               road("Beta Ave", (-80.302, 25.95), (-80.302, 25.97))]
    item = report(1, [-80.30, 25.96], "Water over the road at Alpha St and Beta Ave.")
    assert locations._intersection(item, locations.Point(-80.30, 25.96), 0) is not None
    result = locations.locate_reports([item], "broward")
    assert ids(result) == {"reports": [], "unassigned": [1]} and result["unassigned"][0]["mappedPoint"] is None


def test_a_crossing_outside_the_source_points_county_is_a_conflict(census):
    # The source point can only be in Miami-Dade, but the named crossing is in Broward.
    census += [road("Alpha St", (-80.16, 25.9745), (-80.12, 25.9745)),
               road("Beta Ave", (-80.14, 25.96), (-80.14, 25.98))]
    item = report(1, [-80.14, 25.96], "Water over the road at Alpha St and Beta Ave.")
    for county in ("miami-dade", "broward"):
        result = locations.locate_reports([item], county)
        assert ids(result) == {"reports": [], "unassigned": [1]}
        assert result["unassigned"][0]["mappedPoint"] is None
        assert result["unassigned"][0]["locationStatus"] == "conflict"


@pytest.mark.parametrize("geometry", [
    None, {"type": "Point", "coordinates": None}, {"type": "Point", "coordinates": [-80.2]},
    {"type": "Point", "coordinates": [-80.2, 25.9, 0]}, {"type": "Point", "coordinates": ["-80.2", "25.9"]},
    {"type": "Point", "coordinates": [True, 25.9]}, {"type": "Point", "coordinates": [float("nan"), 25.9]},
    {"type": "Point", "coordinates": [-80.2, float("inf")]}, {"type": "Point", "coordinates": [-200, 25.9]},
    {"type": "LineString", "coordinates": [[-80.2, 25.9], [-80.1, 25.9]]},
])
def test_missing_or_invalid_coordinates_are_kept_as_unassigned_text(census, geometry):
    item = {**report(1, None), "geometry": geometry}
    for county in ("miami-dade", "broward"):
        result = locations.locate_reports([item], county)
        assert ids(result) == {"reports": [], "unassigned": [1]}
        assert result["unassigned"][0]["remarks"] == item["remarks"]


@pytest.mark.parametrize("coordinates", [[-81.39, 25.86], [-79.5, 26.1], [-80.2, 26.6]])
def test_out_of_county_reports_are_left_out_of_both_counties(census, coordinates):
    for county in ("miami-dade", "broward"):
        assert ids(locations.locate_reports([report(1, coordinates)], county)) == {"reports": [], "unassigned": []}

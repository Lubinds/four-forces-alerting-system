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


# M6.4.3: a pin needs the report and Census geometry to identify one junction.
# The source point is Miami at -80.20, 25.76, well inside Miami-Dade.
MIAMI = [-80.20, 25.76]


def pin(remarks, *roads):
    item = report(1, MIAMI, remarks)
    return locations.locate_reports([item], "miami-dade")["reports"][0]["mappedPoint"]


def test_a_sentence_opening_phrase_is_not_read_as_part_of_the_street_name(census):
    census += [road("Alpha St", (-80.21, 25.762), (-80.19, 25.762)), road("Beta Ave", (-80.198, 25.75), (-80.198, 25.77))]
    assert pin("Flooding at Alpha St and Beta Ave.")["coordinates"] == pytest.approx([-80.198, 25.762])
    assert pin("Significant ponding seen at the intersection of Alpha Street and Beta Avenue.") is not None


def test_a_street_without_its_direction_resolves_only_through_a_unique_crossing(census):
    census += [road("SW 1st Ave", (-80.1955, 25.75), (-80.1955, 25.77)),
               road("SW 10th St", (-80.21, 25.7644), (-80.193, 25.7644)),
               road("SE 10th St", (-80.192, 25.7644), (-80.18, 25.7644))]
    point = pin("Significant ponding seen on the roads at the intersection of SW 1st Ave and 10th St.")
    assert point["coordinates"] == pytest.approx([-80.1955, 25.7644])
    census.append(road("SE 1st Ave", (-80.185, 25.75), (-80.185, 25.77)))
    assert pin("Ponding at 1st Ave and 10th St.") is None  # SW/SW and SE/SE both cross.


def test_a_divided_junction_is_one_pin_but_distinct_crossings_stay_text(census):
    census += [road("SW 1st Ave", (-80.19565, 25.75), (-80.19565, 25.77)),
               road("SW 1st Ave", (-80.19524, 25.75), (-80.19524, 25.77)),
               road("SW 10th St", (-80.21, 25.7644), (-80.19, 25.7644))]
    assert pin("Flooding at SW 1st Ave and SW 10th St.")["coordinates"] == pytest.approx([-80.195445, 25.7644])
    census.append(road("SW 1st Ave", (-80.199, 25.75), (-80.199, 25.77)))  # A second, separate crossing.
    assert pin("Flooding at SW 1st Ave and SW 10th St.") is None


def test_named_directions_parentheses_and_the_steet_misspelling_still_need_census_names(census):
    census += [road("NE 8th Ave", (-80.2, 25.75), (-80.2, 25.77)), road("E Hallandale Beach Blvd", (-80.21, 25.761), (-80.19, 25.761)),
               road("NE 14th St", (-80.21, 25.765), (-80.19, 25.765)), road("Biscayne Blvd", (-80.199, 25.75), (-80.199, 25.77))]
    assert pin("Post mentioned blocked roads (NE 8th Ave and East Hallandale Beach Blvd) due to heavy rain.") is not None
    assert pin("Street flooding in downtown Miami at Biscayne Blvd and NE 14th Steet.") is not None
    assert pin("Flooding at Biscayne Blvd and NW 14th St.") is None  # Census has NE 14th St only.
    assert pin("Flooding at Weston Road & Emerald Estates Drive.") is None  # Not in Census.


@pytest.mark.parametrize("remarks", [
    "Water around warehouses near Alpha St and Beta Ave at 615 PM.",
    "Flooded streets in the area of Alpha St and Beta Ave in Miami.",
    "In a neighborhood near Alpha St and Beta Ave in North Miami.",
    "Flooding at Alpha St and Beta Ave. More flooding at Beta Ave and Gamma Rd.",
    "Flooding at Alpha St and Alpha Street.",
])
def test_locality_only_or_several_junctions_stay_in_text(census, remarks):
    census += [road("Alpha St", (-80.21, 25.762), (-80.19, 25.762)), road("Beta Ave", (-80.198, 25.75), (-80.198, 25.77)),
               road("Gamma Rd", (-80.21, 25.758), (-80.19, 25.758))]
    assert pin(remarks) is None


# M6.4.4: one observation in several NWS products appears once with every source ID.
HALLANDALE = [-80.14, 25.99]
BLOCKED = "City of Hallandale Beach social media post {} blocked roads (NE 8th Ave and East Hallandale Beach Blvd) due to heavy rainfall."


def broward(*items):
    return locations.locate_reports(list(items), "broward")


@pytest.fixture
def hallandale(census):
    census += [road("NE 8th Ave", (-80.1403, 25.97), (-80.1403, 26.0)),
               road("E Hallandale Beach Blvd", (-80.16, 25.9858), (-80.12, 25.9858))]
    return census


def test_the_hallandale_repeat_appears_once_with_both_source_ids(hallandale):
    result = broward(report("A", HALLANDALE, BLOCKED.format("mentioned")), report("B", HALLANDALE, BLOCKED.format("mentions")))
    assert [r["sourceIds"] for r in result["reports"]] == [["A", "B"]]
    merged = result["reports"][0]
    assert merged["mappedPoint"] is not None and merged["remarks"] == BLOCKED.format("mentioned")
    assert merged["alternateRemarks"] == [{"sourceId": "B", "remarks": BLOCKED.format("mentions")}]


def test_a_correction_replaces_the_earlier_wording_and_keeps_it_attributed(census):
    earlier = report(10, HALLANDALE, "I-95 southbound traffic is being diverted. Entrances have been closed.")
    corrected = report(7, HALLANDALE, "Corrects previous flash flood report from 2 NW Fort Lauderdale. "
                                      "I-95 southbound traffic is being diverted. Entrances have been closed due to flooding.")
    merged = broward(earlier, corrected)["reports"]
    assert len(merged) == 1 and merged[0]["sourceIds"] == [10, 7] and merged[0]["sourceId"] == 7
    assert merged[0]["remarks"] == corrected["remarks"]
    assert merged[0]["alternateRemarks"] == [{"sourceId": 10, "remarks": earlier["remarks"]}]


@pytest.mark.parametrize("change", [
    {"remarks": BLOCKED.format("mentioned").replace("blocked roads", "6 inches of water on")},  # different detail
    {"remarks": BLOCKED.format("mentioned").replace("blocked roads", "roads not blocked")},  # contradicts
    {"remarks": "Water up to the bottom of cars at NE 8th Ave and East Hallandale Beach Blvd."},  # different account
    {"observedAt": "2024-06-11T19:45:00+00:00"},  # later observation
    {"event": "Flash Flood"},  # the helper defaults to Flood
    {"geometry": {"type": "Point", "coordinates": [-80.14, 25.98]}},  # different source point
])
def test_distinct_or_conflicting_observations_stay_separate_and_attributable(hallandale, change):
    first = report("A", HALLANDALE, BLOCKED.format("mentioned"))
    second = {**report("B", HALLANDALE, BLOCKED.format("mentioned")), **change}
    result = broward(first, second)
    assert sorted(r["sourceIds"] for r in result["reports"] + result["unassigned"]) == [["A"], ["B"]]
    assert all("alternateRemarks" not in r for r in result["reports"])


def test_numbers_must_agree_for_a_repeat(census):
    result = broward(report("A", HALLANDALE, "About 3 to 4 inches of water on the roads in Hallandale Beach."),
                     report("B", HALLANDALE, "About 6 to 12 inches of water on the roads in Hallandale Beach."))
    assert [r["sourceIds"] for r in result["reports"]] == [["A"], ["B"]]


def test_repeats_without_a_county_are_merged_in_the_unassigned_list(census):
    remarks = "Flooding reported in a neighborhood near the county line."
    result = broward(report("A", [-80.30, 25.96], remarks), report("B", [-80.30, 25.96], remarks), report("C", None, remarks))
    assert [r["sourceIds"] for r in result["unassigned"]] == [["A", "B"], ["C"]]


# M6.5.1: only current reports reach the county view.
from datetime import datetime, timedelta, timezone

NOW = datetime(2026, 12, 18, 20, 0, tzinfo=timezone.utc)


def dated(source_id, age, event="Flash Flood"):
    item = report(source_id, MIAMI, f"Flooding report {source_id}.")
    return {**item, "event": event, "observedAt": (NOW - age).isoformat()}


def test_reports_leave_the_county_view_by_event_age_and_carry_their_expiry(census):
    reports = [dated(1, timedelta(hours=5, minutes=59)), dated(2, timedelta(hours=6)),
               dated(3, timedelta(hours=11), "Coastal Flood"), dated(4, timedelta(hours=12), "Coastal Flood"),
               dated(5, timedelta(minutes=-9)), dated(6, timedelta(minutes=-11)),
               {**dated(7, timedelta(hours=1)), "observedAt": "2026-12-18T19:00:00"}]
    view = locations.locate_county(reports, "miami-dade", now=NOW)
    assert [r["sourceId"] for r in view["reports"]] == [1, 3, 5]
    assert view["agedCount"] == 2 and view["futureCount"] == 2 and view["checkedAt"] == NOW.isoformat()
    assert view["reports"][0]["expiresAt"] == (NOW + timedelta(minutes=1)).isoformat()
    assert view["reports"][1]["expiresAt"] == (NOW + timedelta(hours=1)).isoformat()


def test_retrieval_time_never_extends_a_report_and_outages_keep_the_age_rule(census, monkeypatch):
    old = {**dated(1, timedelta(hours=7)), "gisIngestedAt": NOW.isoformat()}
    assert locations.locate_county([old], "miami-dade", now=NOW)["reports"] == []

    monkeypatch.setattr(locations, "_counties", lambda bucket: (_ for _ in ()).throw(TimeoutError()))
    view = locations.locate_county([old, dated(2, timedelta(hours=1))], "miami-dade", now=NOW)
    assert view["locationStatus"] == "unavailable" and view["agedCount"] == 1
    assert [r["sourceId"] for r in view["unassigned"]] == [2] and view["unassigned"][0]["expiresAt"]

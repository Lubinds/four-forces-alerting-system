"""M6.6.2 closure matching rules, offline."""

from datetime import datetime, timedelta, timezone

import pytest

from closure_match import check_closure, closure_status, stated_directions

NOW = datetime(2026, 12, 18, 20, 0, tzinfo=timezone.utc)
# Biscayne Blvd runs north-south through the NE 14th St junction pin.
REPORT = {"sourceId": "r1", "locationStatus": "located", "roads": ["biscayne blvd", "ne 14th st"],
          "mappedPoint": {"type": "Point", "coordinates": [-80.1891, 25.7882]},
          "remarks": "Street flooding at Biscayne Blvd and NE 14th St."}
SEGMENT = {"type": "LineString", "coordinates": [[-80.1891, 25.785], [-80.1891, 25.792]]}


def notice(**extra):
    item = {"id": "n1", "agency": "Test DOT", "sourceUrl": "https://example.test/closures/n1", "county": "miami-dade",
            "road": "Biscayne Blvd", "geometry": SEGMENT, "direction": "both", "lanesClosed": 3, "lanesTotal": 3,
            "startsAt": (NOW - timedelta(hours=1)).isoformat(), "endsAt": (NOW + timedelta(hours=2)).isoformat()}
    return {**item, **extra}


def reason(report=REPORT, county="miami-dade", **extra):
    return check_closure(report, notice(**extra), county, NOW).get("reason")


def test_a_current_full_closure_on_the_same_segment_matches_with_attribution():
    result = check_closure(REPORT, notice(), "miami-dade", NOW)
    assert result["match"] == "closed" and result["direction"] == "both"
    assert result["notice"]["agency"] == "Test DOT" and result["notice"]["id"] == "n1"
    assert closure_status(REPORT, [notice()], "miami-dade", NOW)["status"] == "closed"
    # A directional Census name ("NE 14th St") also matches a notice that omits the prefix.
    assert check_closure(REPORT, notice(road="14th St", geometry={"type": "LineString",
        "coordinates": [[-80.192, 25.7882], [-80.186, 25.7882]]}), "miami-dade", NOW)["match"] == "closed"


def test_partial_lane_closures_stay_partial():
    result = check_closure(REPORT, notice(lanesClosed=2, lanesTotal=3), "miami-dade", NOW)
    assert (result["match"], result["lanesClosed"], result["lanesTotal"]) == ("partial", 2, 3)
    assert check_closure(REPORT, notice(lanesTotal=None), "miami-dade", NOW)["match"] == "partial"
    assert reason(lanesClosed=0) == "no-lanes"


@pytest.mark.parametrize(("extra", "expected"), [
    ({"endsAt": (NOW - timedelta(minutes=1)).isoformat()}, "expired"),
    ({"endsAt": NOW.isoformat()}, "expired"),
    ({"startsAt": (NOW + timedelta(minutes=5)).isoformat()}, "not-started"),
    ({"startsAt": None}, "undated"),
    ({"startsAt": "2026-12-18T14:00:00"}, "undated"),  # No time zone.
    ({"endsAt": "next week"}, "undated"),
])
def test_only_a_current_dated_notice_counts(extra, expected):
    assert reason(**extra) == expected


def test_an_open_ended_closure_stays_current():
    assert check_closure(REPORT, notice(endsAt=None), "miami-dade", NOW)["match"] == "closed"


def test_same_road_name_elsewhere_never_matches():
    assert reason(county="broward") == "other-county"
    # Biscayne Blvd also exists far north of the pin; the segment, not the name, decides.
    far = {"type": "LineString", "coordinates": [[-80.17, 25.95], [-80.17, 25.97]]}
    assert reason(geometry=far) == "other-segment"
    assert reason(road="NE 2nd Ave") == "other-segment"
    assert reason(geometry={"type": "Point", "coordinates": [-80.1891, 25.7882]}) == "other-segment"
    assert reason(geometry=None) == "other-segment"


def test_direction_must_agree_when_the_report_states_one():
    assert stated_directions("Southbound lanes flooded; north-bound open") == {"SB", "NB"}
    southbound = {**REPORT, "remarks": "Southbound Biscayne Blvd and NE 14th St flooded."}
    assert reason(report=southbound, direction="NB") == "other-direction"
    assert check_closure(southbound, notice(direction="SB"), "miami-dade", NOW)["match"] == "closed"
    assert check_closure(southbound, notice(direction="both"), "miami-dade", NOW)["match"] == "closed"
    # A report that states no direction keeps the notice's own direction.
    assert check_closure(REPORT, notice(direction="NB"), "miami-dade", NOW)["direction"] == "NB"
    assert reason(direction=None) == "no-direction"


def test_unpinned_reports_and_flood_reports_alone_never_establish_a_closure():
    text = {**REPORT, "locationStatus": "text", "mappedPoint": None}
    assert reason(report=text) == "no-pin"
    assert closure_status(REPORT, [], "miami-dade", NOW) == {"status": "unknown", "matches": [], "excluded": {}}
    closed_words = {**REPORT, "remarks": "Biscayne Blvd and NE 14th St closed due to flooding."}
    assert closure_status(closed_words, [], "miami-dade", NOW)["status"] == "unknown"


def test_expired_closures_never_read_as_reopened_and_conflicts_stay_attributed():
    expired = notice(endsAt=(NOW - timedelta(hours=1)).isoformat())
    status = closure_status(REPORT, [expired], "miami-dade", NOW)
    assert status["status"] == "unknown" and status["excluded"] == {"expired": 1}
    both = closure_status(REPORT, [notice(id="full", direction="NB"),
                                   notice(id="lane", agency="City", direction="SB", lanesClosed=1, lanesTotal=3)],
                          "miami-dade", NOW)
    assert both["status"] == "closed"
    assert [(m["notice"]["id"], m["notice"]["agency"], m["match"], m["direction"]) for m in both["matches"]] == [
        ("full", "Test DOT", "closed", "NB"), ("lane", "City", "partial", "SB")]


# M6.6.3: the offline fixtures against the replayed archive, in both counties.
@pytest.fixture
def archive_pins(monkeypatch):
    import storm_report_locations as locations
    from fakes import storm_archive

    monkeypatch.setattr(locations, "_counties", storm_archive.census_counties)
    monkeypatch.setattr(locations, "_roads", storm_archive.census_roads)
    snapshot = storm_archive.archive_snapshot(NOW)
    return {county: [r for r in locations.locate_county(snapshot["reports"], county, now=NOW)["reports"]
                     if r["locationStatus"] == "located"] for county in ("miami-dade", "broward")}


@pytest.mark.parametrize("county", ["miami-dade", "broward"])
def test_fixture_cases_in_each_county(archive_pins, county):
    from fakes.closure_notices import closure_notices

    notices = closure_notices(NOW)
    assert len(notices) == 12 and len({n["id"] for n in notices}) == 12
    [pin] = archive_pins[county]
    status = closure_status(pin, notices, county, NOW)
    assert status["status"] == "closed"
    matched = {m["notice"]["id"].removeprefix(f"fixture-{county}-"): (m["match"], m["direction"]) for m in status["matches"]}
    assert matched == {"active-closed": ("closed", "both"), "northbound-only": ("closed", "NB"),
                       "partial-lanes": ("partial", "SB")}
    # The other county's six notices are excluded by county, including the copy of this
    # county's road placed there. The other county's same-named copy placed in this county
    # (Biscayne Blvd near the line, or S Dixie Hwy) passes the county check and fails on segment.
    assert status["excluded"] == {"expired": 1, "undated": 1, "other-county": 6, "other-segment": 1}

    stated = {**pin, "remarks": pin["remarks"] + " Southbound lanes are under water."}
    southbound = closure_status(stated, notices, county, NOW)
    assert {m["notice"]["id"].removeprefix(f"fixture-{county}-") for m in southbound["matches"]} == {"active-closed", "partial-lanes"}
    assert southbound["excluded"]["other-direction"] == 1

    # Without its own county's active notices, nothing matches and status stays unknown, never open.
    others = [n for n in notices if not n["id"].endswith(("active-closed", "northbound-only", "partial-lanes"))]
    assert closure_status(pin, others, county, NOW)["status"] == "unknown"

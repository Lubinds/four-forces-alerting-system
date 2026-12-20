"""Approximate Boil water pins: places named in boil-water findings, matched against the county's areas."""

import app
from boil_water_places import add_boil_water_places, boil_water_places, places_named

DADE = app.CITIES["miami-dade"]
AREAS = DADE["neighborhoods"]


def finding(text, scope="Miami-Dade County"):
    return {"text": text, "kind": "reported_notice", "scope": scope, "applies_at": "", "evidence_ids": ["e1"],
            "conflict": False}


def test_longer_names_win_over_the_names_inside_them():
    assert places_named("Precautionary boil water notice in North Miami Beach.", AREAS) == ["north_miami_beach"]
    assert places_named("Boil water notices in Miami Beach and North Miami.", AREAS) == ["miami_beach", "north_miami"]
    assert places_named("Aviso de hervir el agua en DORAL y en Hialeah Gardens.", AREAS) == ["doral", "hialeah_gardens"]


def test_county_and_partial_words_name_no_place():
    assert places_named("Miami-Dade Water and Sewer lifted a boil water order.", AREAS) == []
    assert places_named("Doralville and Kendallwood residents", AREAS) == []


def test_each_place_keeps_the_findings_that_name_it_and_ignores_the_search_scope():
    data = {"findings": [
        finding("Boil water notice for parts of Doral after a main break."),
        finding("Notice for Doral rescinded on Friday."),
        finding("Utility says no notice is active.", scope="Doral"),
    ]}
    places = boil_water_places(data, DADE)
    assert [place["id"] for place in places] == ["doral"]
    assert places[0]["findings"] == ["Boil water notice for parts of Doral after a main break.",
                                     "Notice for Doral rescinded on Friday."]
    assert {"lat", "lon", "name"} <= places[0].keys()


def test_only_boil_water_briefs_get_places():
    board = {"kind": "board", "briefs": {"boil_water": {"findings": [finding("Notice in Hialeah.")]},
                                         "rip_currents": {"findings": [finding("High risk at Key Biscayne.")]}}}
    add_boil_water_places(board, DADE)
    assert [p["id"] for p in board["briefs"]["boil_water"]["places"]] == ["hialeah"]
    assert "places" not in board["briefs"]["rip_currents"]
    brief = add_boil_water_places({"topic": "boil_water", "findings": [finding("Notice in Medley.")]}, DADE)
    assert [p["id"] for p in brief["places"]] == ["medley"]
    assert "places" not in add_boil_water_places({"topic": "heat", "findings": [finding("Hot in Medley.")]}, DADE)

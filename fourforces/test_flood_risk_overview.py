"""The default high-risk flood zone overview: built offline from FEMA-shaped pages, cached on disk."""

import json

import pytest

import flood_risk_overview as fro
from counties import COUNTY_BOUNDS
from fakes.flood_risk import flood_risk_page, square


def feature(key, zone="AE", fips="12011", geometry=None):
    return {"type": "Feature", "geometry": geometry or square(-80.2, 26.1),
            "properties": {"DFIRM_ID": f"{fips}C", "FLD_AR_ID": key, "FLD_ZONE": zone}}


class Clock:
    def __init__(self, now=1_800_000_000):
        self.now = now

    def __call__(self):
        return self.now


@pytest.mark.parametrize("county", list(COUNTY_BOUNDS))
def test_tiles_cover_the_county_within_the_detailed_view_limit(county):
    (south, west), (north, east) = COUNTY_BOUNDS[county]
    tiles = fro.tiles(county)
    assert all(e - w <= fro.TILE and n - s <= fro.TILE for w, s, e, n in tiles)
    assert min(t[0] for t in tiles) == west and max(t[2] for t in tiles) == east
    assert min(t[1] for t in tiles) == south and max(t[3] for t in tiles) == north
    area = sum((e - w) * (n - s) for w, s, e, n in tiles)
    assert area == pytest.approx((east - west) * (north - south))


def test_build_pages_until_fema_stops_and_keeps_only_valid_county_zones(monkeypatch):
    monkeypatch.setattr(fro, "tiles", lambda county: [(-80.5, 25.9, -80.0, 26.4)])
    monkeypatch.setattr(fro, "PAGE_SIZE", 3)
    bowtie = {"type": "Polygon", "coordinates": [[[-80.3, 26.0], [-80.2, 26.1], [-80.3, 26.1], [-80.2, 26.0], [-80.3, 26.0]]]}
    pages = {
        0: {"type": "FeatureCollection", "exceededTransferLimit": True, "features": [
            feature("a"), feature("v", zone="VE", geometry=square(-80.1, 26.2)), feature("other", fips="12086")]},
        3: {"type": "FeatureCollection", "properties": {"exceededTransferLimit": True}, "features": [
            feature("tiny", geometry=square(-80.2, 26.1, half=0.0001)), feature("bowtie", geometry=bowtie),
            feature("a")]},  # The same zone again is not repeated.
        6: {"type": "FeatureCollection", "features": [feature("broken", geometry={"type": "Point", "coordinates": [0, 0]})]},
    }
    offsets = []

    def fetch(fips, bounds, offset):
        offsets.append(offset)
        return pages[offset]

    result = fro.build("broward", fetch)
    assert offsets == [0, 3, 6]
    zones = [f["properties"] for f in result["features"]]
    # The bowtie that simplification can produce is repaired, not lost.
    assert zones == [{"zone": "A"}, {"zone": "V"}, {"zone": "A"}]
    assert result["droppedSmall"] == 3  # Another county, a sliver and a non-polygon.


@pytest.mark.parametrize("payload", [{"error": {"code": 400}}, {"type": "FeatureCollection"}, []])
def test_build_fails_on_an_invalid_fema_answer(payload):
    with pytest.raises(ValueError):
        fro.build("broward", lambda *args: payload)


def test_build_stops_a_source_that_never_stops_paging(monkeypatch):
    monkeypatch.setattr(fro, "tiles", lambda county: [(-80.5, 25.9, -80.0, 26.4)])
    monkeypatch.setattr(fro, "MAX_PAGES", 3)
    with pytest.raises(ValueError, match="paging"):
        fro.build("broward", lambda *args: {"type": "FeatureCollection", "exceededTransferLimit": True, "features": []})


def test_snapshot_is_saved_reused_and_refreshed_weekly(tmp_path):
    path, clock, calls = tmp_path / "overview.json", Clock(), []

    def fetch(*args):
        calls.append(args)
        return flood_risk_page(*args)

    first = fro.FloodRiskOverview(fetch, clock=clock, path=path, background=False)
    answer = first.get("broward")
    assert answer["status"] == "ok" and len(answer["features"]) == 2
    assert answer["builtAt"] == "2027-01-15T08:00:00Z"
    built = len(calls)
    assert json.loads(path.read_text())["broward"]["source"] == fro.SOURCE

    # A restart within a week reads the disk copy without calling FEMA.
    clock.now += fro.REFRESH_S - 1
    second = fro.FloodRiskOverview(fetch, clock=clock, path=path, background=False)
    assert second.get("broward")["features"] == answer["features"] and len(calls) == built
    clock.now += 1
    assert second.get("broward")["status"] == "ok" and len(calls) > built


def test_failed_rebuild_keeps_the_old_copy_as_stale_and_waits_before_retrying(tmp_path):
    path, clock = tmp_path / "overview.json", Clock()
    fro.FloodRiskOverview(flood_risk_page, clock=clock, path=path, background=False).get("miami-dade")
    clock.now += fro.REFRESH_S
    calls = []

    def down(*args):
        calls.append(args)
        raise OSError("FEMA is down")

    overview = fro.FloodRiskOverview(down, clock=clock, path=path, background=False)
    answer = overview.get("miami-dade")
    assert answer["status"] == "stale" and len(answer["features"]) == 2
    assert overview.get("miami-dade")["status"] == "stale" and len(calls) == 1  # No retry within the hour.
    clock.now += fro.RETRY_S
    overview.get("miami-dade")
    assert len(calls) == 2


def test_no_snapshot_reports_loading_while_building_then_unavailable_on_failure(tmp_path):
    overview = fro.FloodRiskOverview(lambda *args: (_ for _ in ()).throw(OSError()), path=None, background=False)
    assert overview.get("broward") == {"status": "unavailable", "features": []}
    waiting = fro.FloodRiskOverview(flood_risk_page, path=None, background=False)
    waiting._building.add("broward")  # A background build is in progress.
    assert waiting.get("broward") == {"status": "loading", "features": []}


def test_a_damaged_snapshot_file_is_ignored(tmp_path):
    path = tmp_path / "overview.json"
    path.write_text("{not json")
    overview = fro.FloodRiskOverview(flood_risk_page, path=path, background=False)
    assert overview.get("broward")["status"] == "ok"

"""Whole-element layers stay cheap: switching elements back and forth reuses what already loaded.

Other tests turn the board cache off so each one starts clean; this one uses the real file cache,
in a temporary file, because repeat cost is what it measures.
"""

from collections import Counter
from urllib.parse import urlsplit

import pytest

import app
from test_water_map import chrome, page, choose_force, settle, playwright  # noqa: F401

MAP_FEEDS = ("/api/noaa-water", "/api/noaa-tides", "/api/usgs-water", "/api/firms", "/api/beach-sites")
FORCES = ("water", "fire", "air", "land")


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_switching_elements_reuses_loaded_layers_and_boards(page, tmp_path, monkeypatch, no_live_noaa_water,
                                                            no_live_noaa_tides, no_live_usgs_water, no_live_firms,
                                                            web_clients):
    monkeypatch.setattr(app, "CACHE", app.ff.FileCache(tmp_path / "cache.json"))
    tavily, claude = web_clients
    requests = Counter()
    page.on("request", lambda req: requests.update([urlsplit(req.url).path])
            if urlsplit(req.url).path in MAP_FEEDS else None)

    def spent():
        return {"map requests": sum(requests.values()), "NOAA": len(no_live_noaa_water),
                "NOAA tides": len(no_live_noaa_tides), "USGS": len(no_live_usgs_water),
                "NASA": len(no_live_firms), "Tavily": len(tavily.calls), "Claude": len(claude.calls)}

    for force in FORCES:  # First visit to each element: its board and its map layers load once.
        choose_force(page, force)
        settle(page)
    playwright.expect(page.locator(".noaa-water-pin, .usgs-water-pin, .firms-fire-pin")).to_have_count(0)  # Land shows.
    first = spent()

    for force in FORCES * 3:  # Twelve more switches, every element three times, inside the refresh windows.
        choose_force(page, force)
        settle(page)
    choose_force(page, "water")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)  # The pins come back from memory.
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(2)
    settle(page)
    again = spent()

    print("\nafter one visit to each element:", first, "\nafter 13 more switches:", again)
    assert first["Tavily"] > 0 and first["NASA"] > 0  # The first visits really loaded.
    assert again == first  # Nothing paid or outside is called again.

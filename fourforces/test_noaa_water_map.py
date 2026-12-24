"""NOAA coastal stations in the existing Water topic, without live requests."""

import pytest
import app

from test_ui_baseline import wait_for_event
from test_water_map import chrome, page, settle, choose_force, choose_topic, open_layers, playwright  # noqa: F401


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_noaa_is_an_opt_in_water_subitem_without_a_paid_search(page, no_live_noaa_water, no_live_noaa_tides, web_clients):
    # The test link opens the whole Water element, which includes its NOAA layer like every other Water layer.
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    choose_topic(page, "water", "rain_flooding")  # Another Water chip hides it.
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(0)
    chip = page.locator('[data-force="water"] [data-topic="noaa_water"]')
    playwright.expect(chip).to_have_text("NOAA tides & water levels")
    playwright.expect(chip).to_have_attribute("aria-pressed", "false")
    playwright.expect(page.locator("#noaa-status")).to_have_text("Off")
    settle(page)
    searches = (len(web_clients[0].calls), len(web_clients[1].calls))
    chip.click()
    playwright.expect(chip).to_have_attribute("aria-pressed", "true")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    playwright.expect(page.locator("#noaa-status")).to_contain_text("Astronomical tide predictions")
    playwright.expect(page.locator("#selected-topics")).to_contain_text("NOAA tides & water levels")
    playwright.expect(page.locator("#go")).to_be_hidden()
    assert (len(web_clients[0].calls), len(web_clients[1].calls)) == searches  # The chip starts no paid search.
    assert set(no_live_noaa_water) == {"8723214", "8722956"}
    assert set(no_live_noaa_tides) == {"8723214", "8722956"}
    searches = (len(web_clients[0].calls), len(web_clients[1].calls))
    page.reload()  # A shared link to the chip opens it again without a paid search.
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    assert (len(web_clients[0].calls), len(web_clients[1].calls)) == searches
    choose_topic(page, "water", "coastal_flooding")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(0)
    playwright.expect(page.locator("#go")).to_be_hidden()  # Redesign D5: a searched chip shows its board; no Get brief.
    playwright.expect(page.locator("#result")).to_be_visible()
    settle(page)  # #result shows placeholder lines while the chip's board still runs; count once it is done.
    searches = len(web_clients[0].calls)
    choose_force(page, "water")  # The whole element includes its NOAA layer, like every other Water layer.
    playwright.expect(page.locator("#result")).to_be_visible()
    playwright.expect(chip).to_have_attribute("aria-pressed", "true")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    settle(page)  # Count after any search the click started, so a new board would show up here.
    assert len(web_clients[0].calls) == searches  # The map-only item does not invalidate the real board cache.


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_noaa_station_pins_cover_both_counties_and_follow_noaa_subitem(page):
    choose_topic(page, "water", "noaa_water")
    pins = page.locator(".noaa-water-pin")
    playwright.expect(pins).to_have_count(2)
    assert page.locator('[title="NOAA · Virginia Key"]').count() == 1
    assert page.locator('[title="NOAA · South Port Everglades"]').count() == 1
    pins.first.press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("NOAA")
    playwright.expect(popup).to_contain_text("Observed level: 0.286 m · MLLW")
    playwright.expect(popup).to_contain_text("Preliminary")
    playwright.expect(popup.locator(".noaa-tides h4")).to_have_text("Upcoming tide predictions")
    playwright.expect(popup.locator(".noaa-tides li")).to_have_count(4)
    playwright.expect(popup.locator(".noaa-tides")).to_contain_text("High tide · 0.626 m · MLLW")
    playwright.expect(popup.locator('time[data-source="observation"]')).to_have_count(2)
    playwright.expect(popup.locator('a[href*="waterlevels.html"]')).to_have_attribute("href", "https://tidesandcurrents.noaa.gov/waterlevels.html?id=8723214")
    page.keyboard.press("Escape")
    page.locator('[data-lang="es"]').click()
    page.locator('[title="NOAA · South Port Everglades"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("Nivel observado: 0.302 m · MLLW")
    playwright.expect(popup).to_contain_text("Preliminar")
    playwright.expect(popup.locator(".noaa-tides h4")).to_have_text("Próximas mareas previstas")
    playwright.expect(popup.locator(".noaa-tides li")).to_have_count(4)
    playwright.expect(popup.locator(".noaa-tides")).to_contain_text("Pleamar · 0.774 m · MLLW")
    page.wait_for_function("""() => {
      const popup = document.querySelector('.leaflet-popup');
      const map = document.querySelector('#map').getBoundingClientRect();
      const box = popup.getBoundingClientRect();
      return box.left >= map.left - 2 && box.right <= map.right + 2 && box.top >= map.top - 2 && box.bottom <= map.bottom + 2;
    }""")
    page.keyboard.press("Escape")
    choose_force(page, "air")
    playwright.expect(pins).to_have_count(0)


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_noaa_outage_keeps_station_pin_and_other_county_reading(page, monkeypatch):
    from datetime import datetime, timezone
    from fakes.noaa_water import observation_response

    def fetch(station):
        if station == "8722956":
            raise OSError("Broward station outage")
        return observation_response(station, datetime.now(timezone.utc))

    monkeypatch.setattr(app, "NOAA_WATER", app.NoaaWaterFeed(fetch))
    page.reload()
    choose_topic(page, "water", "noaa_water")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    playwright.expect(page.locator("#noaa-status")).to_contain_text("Miami-Dade: recent observation")
    playwright.expect(page.locator("#noaa-status")).to_contain_text("Broward: unavailable")
    page.locator('[title="NOAA · South Port Everglades"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("unavailable")
    playwright.expect(popup).not_to_contain_text("Observed level:")


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
@pytest.mark.parametrize("county,name", [("miami-dade", "Virginia Key"), ("broward", "South Port Everglades")])
def test_prediction_outage_does_not_hide_station_or_observed_reading(page, monkeypatch, county, name):
    from fakes.noaa_water import prediction_response
    from noaa_water import STATIONS

    def fetch(station, start, end):
        if station == STATIONS[county]["id"]:
            raise OSError("prediction-only outage")
        return prediction_response(station, start, end)

    monkeypatch.setattr(app, "NOAA_TIDES", app.NoaaPredictionFeed(fetch))
    page.reload()
    choose_topic(page, "water", "noaa_water")
    page.locator(f'[title="NOAA · {name}"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("Observed level:")
    playwright.expect(popup.locator(".noaa-tides")).to_contain_text("Tide predictions unavailable")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_slow_predictions_do_not_hold_back_observations_or_close_open_popup(page, monkeypatch):
    from threading import Event
    from fakes.noaa_water import prediction_response

    started, release = Event(), Event()

    def fetch(station, start, end):
        if station == "8723214":
            started.set()
            release.wait(10)
        return prediction_response(station, start, end)

    monkeypatch.setattr(app, "NOAA_TIDES", app.NoaaPredictionFeed(fetch))
    try:
        page.reload()
        choose_topic(page, "water", "noaa_water")
        wait_for_event(page, started)
        page.locator('[title="NOAA · Virginia Key"]').press("Enter")
        popup = page.locator(".leaflet-popup-content").last
        playwright.expect(popup).to_contain_text("Observed level: 0.286 m · MLLW")
        playwright.expect(popup).to_contain_text("Loading tide predictions")
        release.set()
        playwright.expect(popup.locator(".noaa-tides li")).to_have_count(4)
        playwright.expect(popup).to_be_visible()
    finally:
        release.set()

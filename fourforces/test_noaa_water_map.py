"""NOAA coastal stations in the existing Water topic, without live requests."""

import pytest
import app

from test_water_map import chrome, page, choose_force, choose_topic, playwright  # noqa: F401


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_noaa_station_pins_cover_both_counties_and_follow_coastal_topic(page):
    choose_topic(page, "water", "coastal_flooding")
    pins = page.locator(".noaa-water-pin")
    playwright.expect(pins).to_have_count(2)
    assert page.locator('[title="NOAA · Virginia Key"]').count() == 1
    assert page.locator('[title="NOAA · South Port Everglades"]').count() == 1
    pins.first.press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("NOAA")
    playwright.expect(popup).to_contain_text("Observed level: 0.286 m · MLLW")
    playwright.expect(popup).to_contain_text("Preliminary")
    playwright.expect(popup.locator("time")).to_have_count(2)
    playwright.expect(popup.locator("a")).to_have_attribute("href", "https://tidesandcurrents.noaa.gov/waterlevels.html?id=8723214")
    page.keyboard.press("Escape")
    page.locator('[data-lang="es"]').click()
    page.locator('[title="NOAA · South Port Everglades"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("Nivel observado: 0.302 m · MLLW")
    playwright.expect(popup).to_contain_text("Preliminar")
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
    choose_topic(page, "water", "coastal_flooding")
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    playwright.expect(page.locator("#noaa-status")).to_contain_text("Miami-Dade: recent observation")
    playwright.expect(page.locator("#noaa-status")).to_contain_text("Broward: unavailable")
    page.locator('[title="NOAA · South Port Everglades"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("unavailable")
    playwright.expect(popup).not_to_contain_text("Observed level:")

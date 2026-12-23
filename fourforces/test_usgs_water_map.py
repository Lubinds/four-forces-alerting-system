"""USGS is an opt-in direct-data Water sub-item; both counties stay visible."""

import pytest

import app
from test_water_map import chrome, page, settle, open_layers, choose_topic, choose_force, playwright  # noqa: F401


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_usgs_subitem_is_off_by_default_bilingual_and_never_starts_a_paid_search(page, no_live_usgs_water, web_clients):
    # The test link opens the whole Water element, which includes its USGS layer like every other Water layer.
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(2)
    choose_topic(page, "water", "rain_flooding")  # Another Water chip hides it.
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(0)
    chip = page.locator('[data-force="water"] [data-topic="usgs_water"]')
    playwright.expect(chip).to_have_text("USGS water levels & flow")
    playwright.expect(chip).to_have_attribute("aria-pressed", "false")
    playwright.expect(page.locator("#usgs-status")).to_have_text("Off")
    settle(page)
    searches = (len(web_clients[0].calls), len(web_clients[1].calls))
    chip.click()
    playwright.expect(chip).to_have_attribute("aria-pressed", "true")
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(2)
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(0)
    playwright.expect(page.locator("#go")).to_be_hidden()
    assert set(no_live_usgs_water) == {"miami-dade", "broward"}
    assert (len(web_clients[0].calls), len(web_clients[1].calls)) == searches  # The chip starts no paid search.
    page.locator('[title="USGS · C-8 CANAL AT NORTH MIAMI (TEST)"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("2.64 ft")
    playwright.expect(popup).to_contain_text("-15.20 ft³/s")
    playwright.expect(popup).to_contain_text("station's gage zero")
    playwright.expect(popup).to_contain_text("Provisional")
    playwright.expect(popup).not_to_contain_text("NAVD88")
    playwright.expect(popup.locator("time")).to_have_count(3)
    playwright.expect(popup.locator("a")).to_have_attribute("href", "https://waterdata.usgs.gov/monitoring-location/USGS-02286328/")
    page.keyboard.press("Escape")
    page.locator('[data-lang="es"]').click()
    page.locator('[title="USGS · N. NEW RIVER CANAL (TEST)"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("Altura del medidor")
    playwright.expect(popup).to_contain_text("Caudal")
    playwright.expect(popup).to_contain_text("Respecto al cero de esta estación")
    page.wait_for_function("""() => {
      const box = document.querySelector('.leaflet-popup').getBoundingClientRect();
      const map = document.querySelector('#map').getBoundingClientRect();
      return box.left >= map.left-2 && box.right <= map.right+2 && box.top >= map.top-2 && box.bottom <= map.bottom+2;
    }""")
    page.keyboard.press("Escape")
    searches = (len(web_clients[0].calls), len(web_clients[1].calls))
    page.reload()  # A shared link to the chip opens it again without a paid search.
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(2)
    assert (len(web_clients[0].calls), len(web_clients[1].calls)) == searches
    choose_topic(page, "water", "noaa_water")
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(0)
    playwright.expect(page.locator(".noaa-water-pin")).to_have_count(2)
    choose_topic(page, "water", "coastal_flooding")
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(0)
    playwright.expect(page.locator("#go")).to_be_hidden()  # Redesign D5: a searched chip shows its board; no Get brief.
    playwright.expect(page.locator("#result")).to_be_visible()
    settle(page)  # #result shows placeholder lines while the chip's board still runs; count once it is done.
    searches = len(web_clients[0].calls)
    choose_force(page, "water")
    playwright.expect(page.locator("#result")).to_be_visible()
    settle(page)  # Count after any search the click started, so a new board would show up here.
    assert len(web_clients[0].calls) == searches


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
@pytest.mark.parametrize("failed", ["miami-dade", "broward"])
def test_usgs_county_outage_keeps_other_countys_station_and_readings(page, monkeypatch, failed):
    from fakes.usgs_water import snapshot

    def fetch(county, now, metadata):
        if county == failed:
            raise OSError("USGS county outage")
        return snapshot(county, now, metadata)

    monkeypatch.setattr(app, "USGS_WATER", app.UsgsWaterFeed(fetch, authenticated=lambda: False))
    page.reload()  # The test link already loaded both counties; start again against the failing source.
    page.wait_for_function("() => !document.querySelector('#force').disabled")
    choose_topic(page, "water", "usgs_water")
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(1)
    playwright.expect(page.locator("#usgs-status")).to_contain_text("unavailable")
    page.locator(".usgs-water-pin").press("Enter")
    playwright.expect(page.locator(".leaflet-popup-content").last).to_contain_text("2.64 ft")


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_invalid_usgs_shared_link_does_not_retrieve_data(page, no_live_usgs_water, web_clients):
    url = page.url.split("?", 1)[0]
    before = len(no_live_usgs_water)  # The valid test link may already have loaded the Water layers.
    page.goto(url + "?force=water&board_topic=usgs_water&county=unknown&lang=en")
    playwright.expect(page.locator("#result .error")).to_be_visible()
    assert len(no_live_usgs_water) == before
    assert web_clients[0].calls == [] and web_clients[1].calls == []

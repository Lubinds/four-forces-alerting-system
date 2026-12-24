"""Opt-in Fire satellite observations, both counties and no paid searches."""

import pytest

import app
from test_water_map import chrome, page, open_layers, choose_topic, choose_force, playwright  # noqa: F401


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_firms_off_by_default_both_counties_bilingual_mobile_and_direct_only(page, no_live_firms, web_clients):
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(0)
    playwright.expect(page.locator(".firms-pixel-footprint")).to_have_count(0)
    assert len(no_live_firms) == 2  # The area summary's one read of each satellite; the layer adds none.
    choose_topic(page, "fire", "firms_fire")
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(4)
    playwright.expect(page.locator(".firms-pixel-footprint")).to_have_count(4)
    playwright.expect(page.locator("#go")).to_be_hidden()
    playwright.expect(page.locator("#firms-status")).to_contain_text("Miami-Dade")
    playwright.expect(page.locator("#firms-status")).to_contain_text("Broward")
    assert len(no_live_firms) == 2
    assert web_clients[0].calls == [] and web_clients[1].calls == []
    page.locator('[title="NASA FIRMS · miami-dade · N20"]').press("Enter")
    popup = page.locator(".leaflet-popup-content").last
    playwright.expect(popup).to_contain_text("FRP: 3.7 MW")
    playwright.expect(popup).to_contain_text("Nominal")
    playwright.expect(popup).to_contain_text("not confirmed wildfires")
    playwright.expect(popup.locator("time")).to_have_count(2)
    playwright.expect(popup.locator("a")).to_have_attribute("href", "https://firms.modaps.eosdis.nasa.gov/map/#d:24hrs;@-80.4,25.8,9z")
    playwright.expect(popup).to_contain_text("north-aligned approximation")
    popup.get_by_role("button", name="Zoom to pixel footprint", exact=True).click()
    playwright.expect(page.locator(".leaflet-popup")).to_have_count(0)
    assert page.evaluate("testMap.getZoom()") >= 14
    footprint = page.locator('.firms-pixel-footprint[aria-label*="miami-dade"]').last
    assert footprint.bounding_box()["width"] > 20
    footprint.click(position={"x": 5, "y": 5})
    playwright.expect(popup).to_contain_text("Miami-Dade")
    playwright.expect(popup).to_contain_text("FRP: 3.7 MW")
    page.keyboard.press("Escape")
    page.locator('[data-lang="es"]').click()
    page.locator('[title="NASA FIRMS · broward · N21"]').press("Enter")
    playwright.expect(popup).to_contain_text("Confianza de detección")
    playwright.expect(popup).to_contain_text("no son incendios confirmados")
    playwright.expect(popup).to_contain_text("alineado al norte")
    playwright.expect(popup.get_by_role("button", name="Acercar a la huella del píxel", exact=True)).to_have_count(1)
    page.wait_for_function("""() => {
      const box = document.querySelector('.leaflet-popup').getBoundingClientRect();
      const map = document.querySelector('#map').getBoundingClientRect();
      return box.left >= map.left-2 && box.right <= map.right+2 && box.top >= map.top-2 && box.bottom <= map.bottom+2;
    }""")
    page.keyboard.press("Escape")
    page.reload()
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(4)
    playwright.expect(page.locator(".firms-pixel-footprint")).to_have_count(4)
    playwright.expect(page.locator("#empty")).to_be_hidden()
    assert len(no_live_firms) == 2 and web_clients[0].calls == [] and web_clients[1].calls == []
    choose_topic(page, "water", "usgs_water")
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(0)
    playwright.expect(page.locator(".usgs-water-pin")).to_have_count(2)
    playwright.expect(page.locator(".firms-pixel-footprint")).to_have_count(0)
    choose_force(page, "fire")  # The whole Fire element shows its NASA layer too, from the detections already loaded.
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(4)
    playwright.expect(page.locator('.force-topic[data-topic="firms_fire"]')).to_have_attribute("aria-pressed", "true")
    assert len(no_live_firms) == 2


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
def test_firms_unconfigured_and_partial_provider_states_are_honest(page, monkeypatch):
    from datetime import datetime, timezone
    from fakes.firms import boundaries, response

    monkeypatch.setattr(app, "FIRMS", app.FirmsFeed(credential=lambda: None))
    choose_topic(page, "fire", "firms_fire")
    playwright.expect(page.locator("#firms-status")).to_contain_text("not configured")
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(0)
    def fetch(product, key):
        if product == "VIIRS_NOAA21_NRT":
            raise OSError("provider outage")
        return response(product, datetime.now(timezone.utc))
    monkeypatch.setattr(app, "FIRMS", app.FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "test-key"))
    page.reload()
    playwright.expect(page.locator(".firms-fire-pin")).to_have_count(2)
    playwright.expect(page.locator(".firms-pixel-footprint")).to_have_count(2)
    playwright.expect(page.locator("#firms-status")).to_contain_text("incomplete coverage")


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_firms_invalid_link_does_not_load_feed(page):
    url = page.url.split("?", 1)[0]
    page.goto("about:blank")  # Leave the fixture's valid page, whose area summary reads the feed.
    requests = []
    page.on("request", lambda req: requests.append(req.url) if "/api/firms" in req.url or "/api/tide-gauges" in req.url else None)
    page.goto(url + "?force=fire&board_topic=firms_fire&county=unknown&lang=en")
    playwright.expect(page.locator("#result .error")).to_be_visible()
    page.wait_for_load_state("networkidle")
    assert requests == []


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
def test_pixel_footprint_refresh_expiry_invalid_sizes_and_off_use_real_leaflet(page):
    page.evaluate("""async () => {
      const {createFirmsOverlay, firmsDetails} = await import('/firms-fire.mjs');
      window.pixelRender = createFirmsOverlay(L, testMap, (row, zoom) => firmsDetails(document, row, 'en', zoom));
      window.pixelRow = {id:'lifecycle', county:'broward', satellite:'N21', version:'2.0NRT', confidence:'nominal',
        lat:26.1, lon:-80.2, scanKm:.42, trackKm:.39, frpMw:3.7, daynight:'D',
        observedAt:new Date(Date.now()-1200000).toISOString(), expiresAt:new Date(Date.now()+85200000).toISOString()};
      pixelRender({detections:[pixelRow]}, {visible:true, lang:'en'});
      testMap.setView([26.1,-80.2],15,{animate:false});
    }""")
    footprint = page.locator('.firms-pixel-footprint')
    playwright.expect(footprint).to_have_count(1)
    assert footprint.get_attribute("fill-opacity") == "0.35"
    footprint.click(position={"x": 5, "y": 5})
    playwright.expect(page.locator('.leaflet-popup-content').last).to_contain_text('FRP: 3.7 MW')
    page.evaluate("""() => {
      window.savedPixelPath = document.querySelector('.firms-pixel-footprint');
      pixelRow = {...pixelRow, stale:true, frpMw:4.2, retrievedAt:new Date().toISOString()};
      pixelRender({detections:[pixelRow]}, {visible:true, lang:'es'});
    }""")
    assert page.evaluate("savedPixelPath === document.querySelector('.firms-pixel-footprint')")
    assert footprint.get_attribute("fill-opacity") == "0.18" and footprint.get_attribute("stroke-dasharray")
    playwright.expect(page.locator('.leaflet-popup-content').last).to_contain_text('FRP: 4.2 MW')
    page.evaluate("""() => {
      pixelRow = {...pixelRow, trackKm:null};
      pixelRender({detections:[pixelRow]}, {visible:true, lang:'en'});
    }""")
    playwright.expect(footprint).to_have_count(0)
    playwright.expect(page.locator('.firms-fire-pin')).to_have_count(1)
    page.locator('.firms-fire-pin').press('Enter')
    playwright.expect(page.locator('.leaflet-popup-content').last).to_contain_text('Pixel dimensions unavailable')
    playwright.expect(page.locator('.firms-pixel-zoom')).to_have_count(0)
    page.evaluate("""() => {
      pixelRow = {...pixelRow, trackKm:.39};
      pixelRender({detections:[pixelRow]}, {visible:true, lang:'en'});
      pixelRender({detections:[pixelRow]}, {visible:false, lang:'en'});
    }""")
    playwright.expect(footprint).to_have_count(0)
    playwright.expect(page.locator('.firms-fire-pin')).to_have_count(0)
    page.evaluate("pixelRender({detections:[pixelRow]}, {visible:true, lang:'en'})")
    playwright.expect(footprint).to_have_count(1)
    page.evaluate("""() => {
      pixelRow = {...pixelRow, observedAt:new Date(Date.now()-90000000).toISOString(), expiresAt:new Date(Date.now()-3600000).toISOString()};
      pixelRender({detections:[pixelRow]}, {visible:true, lang:'en'});
    }""")
    playwright.expect(footprint).to_have_count(0)
    playwright.expect(page.locator('.firms-fire-pin')).to_have_count(0)

"""A9 and A10. Run with Chrome and uv run --group browser pytest -q fourforces/test_water_map.py."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import app

playwright = pytest.importorskip("playwright.sync_api", reason="Map tests use the optional browser group")
SAMPLE = json.loads((Path(__file__).parent / "fakes/water_layers.json").read_text())


@pytest.fixture(scope="module")
def chrome():
    with playwright.sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome")
        yield browser
        browser.close()


@pytest.fixture
def page(chrome, server, request):
    width, scheme = request.param
    tab = chrome.new_page(viewport={"width": width, "height": 850}, color_scheme=scheme)
    tab.set_default_timeout(5000)
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    # Keep map tiles and all other external requests offline.
    tab.route("**/*", lambda route: route.continue_() if route.request.url.startswith(server + "/") else route.abort())
    # Observe the actual Leaflet instance without adding a test global to the app.
    tab.add_init_script("""
      document.addEventListener("load", ({target}) => {
        if (target.src?.endsWith("/vendor/leaflet.js")) {
          L.Map.addInitHook(function () { window.testMap = this; });
        }
      }, true);
    """)
    try:
        tab.goto(server + "/?force=water&area=doral&lang=en&topic=storms")
        tab.locator("#force:enabled").wait_for()
        tab.locator("#water-refresh:enabled").wait_for()
        yield tab
        assert not errors
    finally:
        tab.close()


def update(page, layer, snapshot):
    page.evaluate("""async ([id, data]) => {
        const {updateWaterLayer} = await import("/app.js");
        updateWaterLayer(id, data);
    }""", [layer, snapshot])


def view(page):
    return page.evaluate("""() => [
        document.querySelector("#area").value, testMap.getCenter(), testMap.getZoom(),
        document.querySelector("#result").innerHTML
    ]""")


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_county_picker_replaces_area_dropdown_and_preserves_marker_selection(page):
    assert page.locator("select#area").count() == 0
    page.locator("#county").select_option("broward")
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("Broward County")
    assert page.locator("#area").input_value() == ""
    assert page.locator(".leaflet-overlay-pane [role=button]").count() == 0
    page.locator("#county").select_option("miami-dade")
    marker = page.locator('.leaflet-overlay-pane [aria-label="Doral"]')
    marker.press("Enter")
    assert page.locator("#area").input_value() == "doral"
    page.locator("#reset-area").click()
    assert page.locator("#area").input_value() == ""


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_fema_toggle_uses_selected_county_and_viewport(page, monkeypatch, web_clients):
    calls = []

    def zones(county, bounds):
        calls.append((county, bounds))
        fixture = SAMPLE["flood"]["features"][0]
        return {"status": "ok", "features": [{**fixture, "properties": {"zone": "AE"}}]}

    monkeypatch.setattr(app, "flood_zones", zones)
    page.wait_for_function("() => testMap.getZoom() === 12")
    page.evaluate("() => testMap.setView([25.8195, -80.3553], 14, {animate:false})")
    assert calls == []
    page.locator("#fema-enabled").check()
    path = page.locator(".leaflet-fema-pane path")
    playwright.expect(path).to_have_count(1)
    assert calls[-1][0] == "miami-dade"
    assert calls[-1][1][0] < -80.3553 < calls[-1][1][2]
    page.locator("#county").select_option("broward")
    playwright.expect(path).to_have_count(0)
    page.wait_for_function("() => testMap.getCenter().lat > 26.10 && testMap.getZoom() < 11")
    page.evaluate("() => testMap.setView([26.121, -80.143], 14, {animate:false})")
    playwright.expect(path).to_have_count(1)
    assert calls[-1][0] == "broward"
    assert calls[-1][1][1] < 26.121 < calls[-1][1][3]
    page.locator("#force").select_option("air")
    playwright.expect(path).to_have_count(0)
    assert page.locator("#fema-panel").is_hidden()
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a9_independent_water_layers(page, web_clients, no_live_nws):
    tavily, claude = web_clients
    flood = page.locator('[data-layer="flood"]')
    coastal = page.locator('[data-layer="coastal"]')
    paths = page.locator(".leaflet-water-pane path")
    finding = page.locator("#result .finding").first
    assert not tavily.calls and not claude.calls
    assert paths.count() == 0

    # Set up a real rendered brief using the two fakes. Only this explicit
    # action may use the providers. Start measuring after the response.
    page.locator("#go").click()
    finding.wait_for()
    assert len(tavily.calls) == len(claude.calls) == 1
    tavily.calls.clear()
    claude.calls.clear()
    no_live_nws.clear()
    requests = []
    page.on("request", lambda req: requests.append(req.url) if "/api/" in req.url else None)
    # Let the initial flight to Doral finish. Calling Leaflet's stop() during
    # that flight can schedule a zoom snap after the test sets its viewport.
    page.wait_for_function("() => testMap.getZoom() === 12")
    page.evaluate("() => { testMap.setView([25.81, -80.26], 10, {animate: false}); }")
    original = view(page)
    assert original[0] == "doral"

    update(page, "flood", SAMPLE["flood"])
    update(page, "coastal", SAMPLE["coastal"])
    assert paths.count() == 0
    page.locator("#board").focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Space")
    assert flood.is_checked() and not coastal.is_checked()
    assert page.locator(".water-flood").count() == 1 and paths.count() == 1
    coastal.check()
    assert paths.count() == 2
    for path in paths.all():
        assert path.bounding_box()["width"] > 0
    assert page.locator(".water-coastal").get_attribute("stroke-dasharray")
    flood.uncheck()
    assert paths.count() == 1 and page.locator(".water-coastal").count() == 1
    flood.check()
    assert view(page) == original and finding.is_visible()

    page.locator('[data-lang="es"]').click()
    assert paths.count() == 2 and view(page) == original
    update(page, "flood", None)
    assert "Datos desactualizados" in page.locator("#flood-status").inner_text()
    assert "Disponible" in page.locator("#coastal-status").inner_text()
    assert paths.count() == 1 and page.locator(".water-coastal").count() == 1
    page.locator('[data-lang="en"]').click()
    assert view(page) == original and finding.is_visible()
    coastal.uncheck()
    assert paths.count() == 0
    coastal.check()
    assert paths.count() == 1

    page.select_option("#force", "air")
    assert page.locator("#water-layers").is_hidden() and paths.count() == 0
    update(page, "flood", SAMPLE["flood"])  # Late data while Water is hidden.
    assert paths.count() == 0
    page.select_option("#force", "water")
    assert paths.count() == 2 and flood.is_checked() and coastal.is_checked()
    assert view(page) == original and finding.is_visible()
    assert not requests and not tavily.calls and not claude.calls and not no_live_nws


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a10_warning_popup_text_only_expiry_and_failed_refresh(page, monkeypatch, web_clients):
    now = datetime.now(timezone.utc)
    page.clock.install(time=now)
    polygon = SAMPLE["flood"]["features"][0]["geometry"]

    def feature(name, *, event="Flash Flood Warning", geometry=polygon, seconds=20, **properties):
        return {"geometry": geometry, "properties": {
            "@id": f"https://api.weather.gov/alerts/urn:oid:test.{name}", "event": event,
            "areaDesc": "Inland Miami-Dade County", "status": "Actual", "messageType": "Alert",
            "expires": (now + timedelta(seconds=seconds)).isoformat(), **properties,
        }}

    active = feature("popup")
    uri = active["properties"]["@id"]
    cancelled = feature("withdrawn", seconds=3600)
    replies = iter([
        [active, active, cancelled, feature("cancel", messageType="Cancel",
         references=[{"@id": cancelled["properties"]["@id"]}]),
         feature("text", event="Coastal Flood Advisory", geometry=None, seconds=3600)],
        TimeoutError(),
        [],
    ])
    calls = []

    def upstream(county):
        calls.append(county)
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(app.ff, "fetch_county_nws_features", upstream)
    monkeypatch.setattr(app, "FLOOD_WARNINGS", app.FloodWarningFeed(
        lambda: app.ff.fetch_county_flood_alerts(app.CITY, now=now), clock=lambda: now,
    ))
    page.locator("#water-refresh").click()
    notice = page.locator("#water-notice-list li")
    playwright.expect(notice).to_have_count(2)
    assert notice.first.get_by_role("link").get_attribute("href") == uri
    assert "no drawable boundary" in notice.last.inner_text()
    page.locator("#board").focus()
    page.keyboard.press("Tab")
    page.keyboard.press("Space")
    page.wait_for_function("() => testMap.getZoom() === 12")
    outline = page.locator(".water-flood")
    playwright.expect(outline).to_have_count(1)
    outline.scroll_into_view_if_needed()
    bounds = outline.bounding_box()
    page.mouse.click(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] * .75)
    popup = page.locator(".leaflet-popup-content")
    popup.wait_for()
    assert "Flash Flood Warning" in popup.inner_text()
    assert "Inland Miami-Dade County" in popup.inner_text() and "Expected end" in popup.inner_text()
    assert popup.get_by_role("link").get_attribute("href") == uri

    # The browser expires a visible boundary even before the next HTTP refresh.
    now += timedelta(seconds=20)
    page.clock.fast_forward(20_000)
    playwright.expect(outline).to_have_count(0)
    playwright.expect(notice).to_have_count(1)
    page.locator("#water-refresh").click()
    playwright.expect(page.locator("#water-refresh")).to_be_enabled()
    assert notice.count() == 1 and len(calls) == 1

    now += timedelta(seconds=40)
    page.locator("#water-refresh").click()
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("refresh failed")
    assert notice.count() == 1 and outline.count() == 0
    page.locator('[data-lang="es"]').click()
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("actualización falló")
    playwright.expect(notice).to_contain_text("Coastal Flood Advisory")
    now += timedelta(seconds=30)
    page.locator("#water-refresh").click()
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("no devolvió avisos vigentes")
    assert notice.count() == 0 and len(calls) == 3
    assert all(not client.calls for client in web_clients)

"""Map browser checks. Run with Chrome and uv run --group browser pytest -q fourforces/test_water_map.py."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event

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


def open_layers(page):
    page.locator("#map-layers-toggle").click()
    playwright.expect(page.locator("#map-layers-panel")).to_be_visible()


@pytest.mark.parametrize(("page", "county", "county_name"), [
    ((1280, "light"), "miami-dade", "Miami-Dade County"),
    ((360, "dark"), "broward", "Broward County"),
], indirect=["page"])
def test_layers_button_keyboard_and_county_panel(page, county, county_name, web_clients):
    page.locator(f'[data-county="{county}"]').click()
    page.locator("#force").select_option("air")
    trigger = page.get_by_role("button", name="Layers", exact=True)
    panel = page.locator(".map-frame #map-layers-panel")
    assert panel.is_hidden() and trigger.get_attribute("aria-expanded") == "false"
    page.locator("#board").focus()
    page.keyboard.press("Tab")
    playwright.expect(trigger).to_be_focused()
    page.keyboard.press("Enter")
    playwright.expect(trigger).to_have_attribute("aria-expanded", "true")
    playwright.expect(panel.locator("#map-layers-county")).to_have_text(county_name)
    playwright.expect(panel.get_by_role("switch")).to_have_count(0)
    assert page.locator("#force").input_value() == "air"

    page.keyboard.press("Tab")
    playwright.expect(panel.get_by_role("button", name="Close", exact=True)).to_be_focused()
    page.keyboard.press("Tab")
    water = panel.get_by_role("button", name="Show Water layers")
    playwright.expect(water).to_be_focused()
    page.keyboard.press("Enter")
    assert page.locator("#force").input_value() == "water"
    playwright.expect(panel.get_by_role("switch")).to_have_count(4)
    playwright.expect(panel.get_by_role("switch", name="FEMA flood zones")).to_be_focused()
    assert panel.evaluate("""el => {
      const panel = el.getBoundingClientRect();
      const map = document.querySelector('#map').getBoundingClientRect();
      return panel.top >= map.top && panel.bottom <= map.bottom &&
        panel.left >= map.left && panel.right <= map.right;
    }""")

    page.keyboard.press("Tab")
    flood = panel.get_by_role("switch", name="Floods and flash floods")
    playwright.expect(flood).to_be_focused()
    page.keyboard.press("Space")
    playwright.expect(flood).to_be_checked()
    url = page.url
    page.keyboard.press("Escape")
    playwright.expect(panel).to_be_hidden()
    playwright.expect(trigger).to_be_focused()
    assert trigger.get_attribute("aria-expanded") == "false" and page.url == url

    open_layers(page)
    playwright.expect(flood).to_be_checked()
    page.locator('[data-lang="es"]').click()
    playwright.expect(panel).to_be_hidden()
    playwright.expect(trigger).to_have_count(0)
    playwright.expect(page.get_by_role("button", name="Capas", exact=True)).to_be_visible()
    open_layers(page)
    playwright.expect(panel.get_by_role("switch", name="Inundaciones y crecidas repentinas")).to_be_checked()
    # Four switches can exceed the phone-width panel; it scrolls, so the last one stays reachable.
    panel.locator("#street-enabled").scroll_into_view_if_needed()
    assert panel.evaluate("""el => {
      const lastSwitch = el.querySelector('#street-label').getBoundingClientRect();
      return lastSwitch.bottom <= el.getBoundingClientRect().bottom;
    }""")
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a13_county_buttons_replace_location_dropdowns_and_keep_marker_selection(page):
    assert page.locator("select#area, select#county").count() == 0
    broward = page.get_by_role("button", name="Broward County", exact=True)
    miami = page.get_by_role("button", name="Miami-Dade County", exact=True)
    playwright.expect(miami).to_have_attribute("aria-pressed", "true")
    broward.press("Enter")
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("Broward County")
    playwright.expect(broward).to_have_attribute("aria-pressed", "true")
    playwright.expect(miami).to_have_attribute("aria-pressed", "false")
    assert page.locator("#area").input_value() == ""
    assert page.locator('.leaflet-overlay-pane [aria-label="Doral"]').count() == 0
    markers = page.locator('.leaflet-overlay-pane [role="button"]')
    playwright.expect(markers).to_have_count(31)
    page.locator('.leaflet-overlay-pane [aria-label="Fort Lauderdale"]').press("Enter")
    playwright.expect(page.locator("#map-scope")).to_contain_text("Fort Lauderdale")
    assert "county=broward" in page.url and "area=fort_lauderdale" in page.url
    page.reload()
    playwright.expect(page.locator("#map-scope")).to_contain_text("Fort Lauderdale")
    playwright.expect(broward).to_have_attribute("aria-pressed", "true")
    miami.click()
    marker = page.locator('.leaflet-overlay-pane [aria-label="Doral"]')
    marker.press("Enter")
    assert page.locator("#area").input_value() == "doral"
    page.locator("#reset-area").click()
    assert page.locator("#area").input_value() == ""


@pytest.mark.parametrize(("page", "old_county", "kind", "new_county", "new_name"), [
    ((1280, "light"), "miami-dade", "brief", "broward", "Broward County"),
    ((360, "dark"), "broward", "board", "miami-dade", "Miami-Dade County"),
], indirect=["page"])
def test_a13_switch_county_during_delayed_search(page, old_county, kind, new_county, new_name, monkeypatch, web_clients):
    blocked, release, completed = Event(), Event(), Event()
    method = getattr(app.Handler, f"run_{kind}")

    def slow(handler, query, emit):
        if app.county_id(query) != old_county:
            return method(handler, query, emit)
        blocked.set()
        try:
            assert release.wait(10)
            if kind == "board":
                raise RuntimeError("Delayed failure from the previous county")
            payload = method(handler, query, emit)
            payload["html"] += '<p id="old-county-result">Delayed result from the previous county</p>'
            return payload
        finally:
            completed.set()

    monkeypatch.setattr(app.Handler, f"run_{kind}", slow)
    if old_county == "broward":
        page.locator('[data-county="broward"]').press("Enter")
    start = page.locator("#board" if kind == "board" else "#go")
    try:
        with page.expect_response(lambda response: f"/api/{kind}?" in response.url):
            start.press("Enter")
        assert blocked.wait(5)
        playwright.expect(start).to_be_disabled()
        target = page.locator(f'[data-county="{new_county}"]')
        playwright.expect(target).to_be_enabled()
        target.press("Enter")
        playwright.expect(target).to_have_attribute("aria-pressed", "true")
        playwright.expect(page.locator("#map-scope")).to_have_text(new_name)
        playwright.expect(page.locator("#progress")).to_be_hidden()
        go = page.locator("#go")
        playwright.expect(go).to_be_enabled()
        go.press("Enter")
        playwright.expect(page.locator("#result")).to_be_visible()
        assert new_name in web_clients[0].calls[-1]["query"]
        release.set()
        assert completed.wait(5)
        playwright.expect(page.locator("#old-county-result, #result .error")).to_have_count(0)
        playwright.expect(page.locator("#map-scope")).to_have_text(new_name)
        assert f"county={new_county}" in page.url
    finally:
        release.set()


@pytest.mark.parametrize(("page", "invalid_query"), [
    ((1280, "light"), "county=unknown"),
    ((360, "dark"), "county=broward&area=doral"),
], indirect=["page"])
def test_a13_invalid_link_stops_automatic_county_retrieval(page, invalid_query, web_clients):
    api_requests = []
    page.on("request", lambda req: api_requests.append(req.url) if "/api/" in req.url else None)
    page.goto(page.url.split("?", 1)[0] + f"?force=water&topic=storms&lang=en&run=brief&{invalid_query}")
    playwright.expect(page.locator("#result .error")).to_contain_text("does not match a supported county")
    assert api_requests and all(url.endswith("/api/config") for url in api_requests)
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a13_legacy_miami_dade_link_opens_matching_brief(page, web_clients):
    page.goto(page.url.split("?", 1)[0] + "?area=doral&topic=storms&lang=en&run=brief")
    playwright.expect(page.locator("#result .finding").first).to_be_visible()
    playwright.expect(page.locator("#map-scope")).to_contain_text("Doral · Miami-Dade County")
    playwright.expect(page.locator('[data-county="miami-dade"]')).to_have_attribute("aria-pressed", "true")
    assert "Doral Miami-Dade County" in web_clients[0].calls[0]["query"]


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a11_fema_toggle_and_panel_dates_for_both_counties(page, monkeypatch, web_clients):
    calls = []
    panel_calls = []
    anchor = {"miami-dade": [-80.363, 25.811], "broward": [-80.141, 26.121]}

    def zones(county, bounds):
        calls.append((county, bounds))
        lon, lat = anchor[county]
        ring = [[lon - .002, lat - .002], [lon + .002, lat - .002],
                [lon + .002, lat + .002], [lon - .002, lat + .002], [lon - .002, lat - .002]]
        return {"status": "ok", "features": [{
            "type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": {"zone": "AE", "point": anchor[county]},
        }]}

    def panels(county, point):
        panel_calls.append((county, point))
        dates = {"miami-dade": ("12086C0317L", "2009-09-11"), "broward": ("12011C0557J", "2024-07-31")}
        name, effective = dates[county]
        return {"status": "ok", "panels": [{"id": name, "effectiveDate": effective}]}

    monkeypatch.setattr(app, "flood_zones", zones)
    monkeypatch.setattr(app, "firm_panels", panels)
    page.wait_for_function("() => testMap.getZoom() === 12")
    page.evaluate("() => testMap.setView([25.8195, -80.3553], 14, {animate:false})")
    assert calls == []
    open_layers(page)
    page.locator("#fema-enabled").check()
    page.locator("#map-layers-close").click()
    path = page.locator(".leaflet-fema-pane path.fema-zone")
    playwright.expect(path).to_have_count(1)
    assert calls[-1][0] == "miami-dade"
    assert calls[-1][1][0] < -80.3553 < calls[-1][1][2]
    path.press("Enter")
    popup = page.locator(".leaflet-popup-content")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", "2009-09-11")
    playwright.expect(popup).to_contain_text("12086C0317L")
    playwright.expect(popup).to_contain_text("Sep 11, 2009")
    assert panel_calls[-1] == ("miami-dade", tuple(anchor["miami-dade"]))
    page.locator('[data-county="broward"]').click()
    playwright.expect(path).to_have_count(0)
    page.wait_for_function("() => testMap.getCenter().lat > 26.10 && testMap.getZoom() < 11")
    page.evaluate("() => testMap.setView([26.121, -80.143], 14, {animate:false})")
    playwright.expect(path).to_have_count(1)
    assert calls[-1][0] == "broward"
    assert calls[-1][1][1] < 26.121 < calls[-1][1][3]
    page.locator('[data-lang="es"]').click()
    path.press("Space")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", "2024-07-31")
    playwright.expect(popup).to_contain_text("12011C0557J")
    playwright.expect(popup).to_contain_text("Fecha de vigencia del panel")
    assert panel_calls[-1] == ("broward", tuple(anchor["broward"]))
    page.locator("#force").select_option("air")
    playwright.expect(path).to_have_count(0)
    assert page.locator("#fema-panel").is_hidden()
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize(("page", "county", "lon", "lat"), [
    ((1280, "light"), "miami-dade", -80.13, 25.79), ((360, "dark"), "broward", -80.14, 26.12),
], indirect=["page"])
def test_a11_fema_revalidates_visible_zones_and_reports_coverage_states(page, county, lon, lat, monkeypatch, web_clients):
    if county == "broward":
        page.locator(f'[data-county="{county}"]').click()
        page.wait_for_function("() => testMap.getCenter().lat > 26.10 && testMap.getZoom() < 11")
    page.evaluate("([lat, lon]) => testMap.setView([lat, lon], 14, {animate:false})", [lat, lon])
    page.clock.install()
    responses = iter([("partial", "AE"), ("ok", "VE"), ("empty", None), ("unavailable", None)])
    requests = []

    def zones(selected, bounds):
        requests.append(selected)
        status, zone = next(responses)
        if status == "unavailable":
            raise TimeoutError()
        geometry = {"type": "Polygon", "coordinates": [[
            [lon-.002, lat-.002], [lon+.002, lat-.002], [lon+.002, lat+.002], [lon-.002, lat-.002],
        ]]}
        features = [{"type": "Feature", "geometry": geometry, "properties": {
            "zone": zone, "point": [lon, lat],
        }}] if zone else []
        return {"status": status, "features": features, "refreshAfterMs": 30_000}

    monkeypatch.setattr(app, "flood_zones", zones)
    monkeypatch.setattr(app, "firm_panels", lambda selected, point: {"status": "empty", "panels": []})
    open_layers(page)
    page.locator("#fema-enabled").check()
    status = page.locator("#fema-status")
    outlines = page.locator(".leaflet-fema-pane path.fema-zone")
    playwright.expect(status).to_contain_text("coverage is incomplete")
    playwright.expect(outlines).to_have_attribute("aria-label", "FEMA zone AE")
    outlines.press("Enter")
    playwright.expect(page.locator(".leaflet-popup-content")).to_contain_text("FEMA returned no panel at this point")
    page.clock.fast_forward(30_000)
    playwright.expect(outlines).to_have_attribute("aria-label", "FEMA zone VE")
    playwright.expect(status).to_contain_text("Effective FEMA flood zones")
    page.clock.fast_forward(30_000)
    playwright.expect(status).to_contain_text("Coverage may be missing")
    playwright.expect(outlines).to_have_count(0)
    page.clock.fast_forward(30_000)
    playwright.expect(status).to_contain_text("FEMA zones are unavailable")
    assert outlines.count() == 0 and requests == [county] * 4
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
    open_layers(page)
    flood.press("Space")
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
    open_layers(page)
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


@pytest.mark.parametrize(("page", "county"), [
    ((1280, "light"), "miami-dade"), ((360, "dark"), "miami-dade"),
    ((1280, "dark"), "broward"), ((360, "light"), "broward"),
], indirect=["page"])
def test_a12_bilingual_legend_and_warning_overlap(page, county, monkeypatch, web_clients):
    lon, lat = (-80.365, 25.811) if county == "miami-dade" else (-80.141, 26.121)
    if county == "broward":
        page.locator(f'[data-county="{county}"]').click()
        page.wait_for_function("() => testMap.getCenter().lat > 26.10 && testMap.getZoom() < 11")
    page.evaluate("([lat, lon]) => testMap.setView([lat, lon], 14, {animate:false})", [lat, lon])

    def zone(code, x, y):
        box = [[x-.0015, y-.0015], [x+.0015, y-.0015], [x+.0015, y+.0015], [x-.0015, y+.0015], [x-.0015, y-.0015]]
        return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [box]},
                "properties": {"zone": code, "point": [x, y]}}

    known = zone("AE", lon, lat)
    zones = [known, zone("Z9", lon + .0035, lat), zone("AREA NOT INCLUDED", lon, lat + .0035)]
    monkeypatch.setattr(app, "flood_zones", lambda selected, bounds: {"status": "ok", "features": zones})
    panel = "12086C0317L" if county == "miami-dade" else "12011C0557J"
    effective = "2009-09-11" if county == "miami-dade" else "2024-07-31"
    monkeypatch.setattr(app, "firm_panels", lambda selected, point: {
        "status": "ok", "panels": [{"id": panel, "effectiveDate": effective}],
    })
    now = datetime.now(timezone.utc)
    source = "https://api.weather.gov/alerts/urn:oid:fixture.a12"
    props = {"event": "Flash Flood Warning", "area": app.CITIES[county]["county"]["name"], "layer": "flood",
             "url": source, "endsAt": (now + timedelta(hours=2)).isoformat(),
             "expiresAt": (now + timedelta(hours=2)).isoformat()}
    warning = {"type": "Feature", "id": "fixture.a12", "geometry": known["geometry"], "properties": props}
    snapshot = {"layers": {
        "flood": {"type": "FeatureCollection", "updatedAt": now.isoformat(), "features": [warning]},
        "coastal": {"type": "FeatureCollection", "updatedAt": now.isoformat(), "features": []},
    }, "notices": [{"id": warning["id"], "hasGeometry": True, **props}]}
    monkeypatch.setattr(app, "BROWARD_WARNINGS" if county == "broward" else "FLOOD_WARNINGS",
                        app.FloodWarningFeed(lambda: snapshot))
    page.locator("#water-refresh").click()

    fema_switch = page.locator("#fema-enabled")
    flood_switch = page.locator('[data-layer="flood"]')
    open_layers(page)
    fema_switch.press("Space")
    flood_switch.press("Space")
    page.locator("#map-layers-close").click()
    legend = page.locator("#fema-legend")
    known_outline = page.locator(".leaflet-fema-pane .fema-zone-a")
    unknown_outline = page.locator(".leaflet-fema-pane .fema-zone-unknown")
    unmapped_outline = page.locator(".leaflet-fema-pane .fema-zone-unmapped")
    flood_outline = page.locator(".leaflet-water-pane .water-flood")
    playwright.expect(legend.locator("summary")).to_have_text("Flood map legend")
    playwright.expect(legend).to_contain_text("Unknown or unrecognized zone")
    playwright.expect(legend).to_contain_text("Unmapped")
    assert legend.locator("[data-legend=zones] li").count() == 9
    assert legend.locator("[data-legend=warnings] li").count() == 2
    playwright.expect(known_outline).to_have_attribute("fill", "url(#fema-map-a)")
    playwright.expect(unknown_outline).to_have_attribute("fill", "url(#fema-map-unknown)")
    playwright.expect(unmapped_outline).to_have_attribute("fill", "url(#fema-map-unmapped)")
    assert legend.locator('rect[fill="url(#fema-legend-a)"]').count() == 1
    same_color = known_outline.evaluate("""path => getComputedStyle(path).stroke ===
        getComputedStyle(document.querySelector('#fema-legend rect[fill="url(#fema-legend-a)"]')).stroke""")
    assert same_color
    playwright.expect(flood_outline).to_have_count(1)
    assert known_outline.get_attribute("d") == flood_outline.get_attribute("d")
    assert int(flood_outline.evaluate("el => getComputedStyle(el.closest('.leaflet-pane')).zIndex")) > int(
        known_outline.evaluate("el => getComputedStyle(el.closest('.leaflet-pane')).zIndex"))

    popup = page.locator(".leaflet-popup-content").filter(has_text="Flash Flood Warning")
    flood_outline.click()
    playwright.expect(popup).to_contain_text("Flash Flood Warning")
    playwright.expect(popup).to_contain_text("Expected end")
    assert popup.get_by_role("link").get_attribute("href") == source
    known_outline.press("Enter")
    # Leaflet leaves an outgoing popup in the DOM during its fade-out.
    playwright.expect(page.locator(".leaflet-popup")).to_have_count(1)
    popup = page.locator(".leaflet-popup-content").filter(has_text="FEMA zone AE")
    playwright.expect(popup).to_contain_text("A family · Special flood hazard")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", effective)
    playwright.expect(popup).to_contain_text(panel)

    page.locator('[data-lang="es"]').click()
    playwright.expect(legend.locator("summary")).to_have_text("Leyenda del mapa de inundaciones")
    playwright.expect(legend).to_contain_text("Avisos vigentes del NWS")
    playwright.expect(legend).to_contain_text("Zona desconocida o no reconocida")
    playwright.expect(legend).to_contain_text("Sin cartografiar")
    unknown_outline.press("Enter")
    popup = page.locator(".leaflet-popup-content").filter(has_text="Zona FEMA Z9")
    playwright.expect(popup).to_contain_text("Zona FEMA Z9")
    playwright.expect(popup).to_contain_text("Zona desconocida o no reconocida")
    playwright.expect(popup).to_contain_text("Fecha de vigencia del panel")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", effective)
    page.locator(".leaflet-popup").filter(has_text="Zona FEMA Z9").locator(".leaflet-popup-close-button").click()
    legend.scroll_into_view_if_needed()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    open_layers(page)
    fema_switch.press("Space")
    playwright.expect(legend).to_be_hidden()
    playwright.expect(known_outline).to_have_count(0)
    playwright.expect(flood_outline).to_have_count(1)
    fema_switch.press("Space")
    playwright.expect(known_outline).to_have_count(1)
    flood_switch.press("Space")
    playwright.expect(flood_outline).to_have_count(0)
    playwright.expect(known_outline).to_have_count(1)
    assert all(not client.calls for client in web_clients)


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
    open_layers(page)
    page.locator('[data-layer="flood"]').press("Space")
    page.locator("#map-layers-close").click()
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

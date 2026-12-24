"""Map browser checks. Run with Chrome and uv run --group browser pytest -q fourforces/test_water_map.py."""

import re
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event
from urllib.parse import parse_qs, urlsplit

import pytest

import app
from network_guard import CHROME_ARGS

playwright = pytest.importorskip("playwright.sync_api", reason="Map tests use the optional browser group")
SAMPLE = json.loads((Path(__file__).parent / "fakes/water_layers.json").read_text())
SEARCHES = {}  # Each page's brief and board requests, in order.


@pytest.fixture(scope="module")
def chrome():
    with playwright.sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome", args=CHROME_ARGS)
        yield browser
        browser.close()


@pytest.fixture
def page(chrome, server, request):
    width, scheme = request.param
    tab = chrome.new_page(viewport={"width": width, "height": 850}, color_scheme=scheme)
    tab.set_default_timeout(5000)
    errors = []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    searches = SEARCHES[tab] = []
    tab.on("request", lambda req: searches.append(req.url)
           if "/api/brief?" in req.url or "/api/board?" in req.url else None)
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
        tab.goto(server + "/?force=water&area=doral&lang=en&topic=rain_flooding")
        # The element menu is a hidden <select> mirrored by buttons in Layers; wait for setup.
        tab.wait_for_function("() => !document.querySelector('#force').disabled")
        tab.locator("#water-refresh:enabled").wait_for()
        # The area summary reads its free feeds once on load; let it finish so tests count only their own requests.
        tab.locator("#area-view[data-loaded]").wait_for()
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
    if page.locator("#map-layers-preview").is_hidden():
        page.locator("#map-layers-toggle").click()
    page.locator("#map-layers-more").click()
    playwright.expect(page.locator("#map-layers-panel")).to_be_visible()


def settle(page):
    """Wait for any search to finish: controls are disabled while one runs."""
    page.wait_for_function("() => !document.querySelector('#force').disabled")


def board_forces(page):
    """The element of each board the page fetched, in order."""
    return [parse_qs(urlsplit(url).query)["force"][0] for url in SEARCHES[page] if "/api/board?" in url]


def assert_layers_only_load_boards(page):
    """Layers may fetch an element's whole board, never a single brief or one topic."""
    for url in SEARCHES[page]:
        query = parse_qs(urlsplit(url).query)
        assert "/api/board?" in url and "topic" not in query, url


LAYER_ON = re.compile(r"\blayer-on\b")


def layer_on(page, layer):
    """A map layer is on when its element, or one of its chips, is chosen."""
    return bool(LAYER_ON.search(page.locator(f'[data-layer="{layer}"]').get_attribute("class") or ""))


def choose_topic(page, force, topic):
    """Pick one topic chip in Layers, which shows only that topic's map layer."""
    if page.locator("#map-layers-panel").is_hidden():
        open_layers(page)
    chip = page.locator(f'#layer-forces .force-row[data-force="{force}"] [data-topic="{topic}"]')
    chip.click()
    playwright.expect(chip).to_have_attribute("aria-pressed", "true")


def choose_force(page, value):
    """Pick an element with its button in Layers, as a user would."""
    if page.locator("#map-layers-panel").is_hidden():
        open_layers(page)
    index = page.evaluate("v => [...document.querySelectorAll('#force option')].slice(1).map(o => o.value).indexOf(v)", value)
    assert index >= 0, value
    page.locator("#layer-forces .force-tile").nth(index).click()
    playwright.expect(page.locator("#layer-forces .force-tile").nth(index)).to_have_attribute("aria-pressed", "true")


# Both counties share one map; choosing an area marker in a county scopes searches to it.
COUNTY_MARKER = {"miami-dade": "Doral", "broward": "Fort Lauderdale"}
COUNTY_NAME = {"miami-dade": "Miami-Dade County", "broward": "Broward County"}


def choose_county(page, county):
    """Scope searches to a county by choosing one of its area markers, then the whole county."""
    if page.locator("#map-layers-panel").is_visible():
        page.locator("#map-layers-close").click()
    page.locator(f'.leaflet-overlay-pane [aria-label="{COUNTY_MARKER[county]}"]').press("Enter")
    playwright.expect(page.locator("#map-scope")).to_contain_text(COUNTY_NAME[county])
    reset = page.locator("#reset-area")
    if reset.is_visible():
        reset.click()
    playwright.expect(page.locator("#map-scope")).to_have_text(re.compile(r"^Miami-Dade (and|y) Broward$"))


@pytest.mark.parametrize(("page", "county", "county_name"), [
    ((1280, "light"), "miami-dade", "Miami-Dade County"),
    ((360, "dark"), "broward", "Broward County"),
], indirect=["page"])
def test_layers_button_keyboard_and_county_panel(page, county, county_name, web_clients):
    choose_county(page, county)
    choose_force(page, "air")
    page.locator("#map-layers-close").click()
    trigger = page.get_by_role("button", name="Layers", exact=True)
    panel = page.locator(".map-frame #map-layers-panel")
    assert panel.is_hidden() and trigger.get_attribute("aria-expanded") == "false"
    # Focus the control just before the Layers button in document order (Get brief is gone, redesign D5).
    page.evaluate("""() => {
        const trigger = document.querySelector("#map-layers-toggle");
        const all = [...document.querySelectorAll("button, a[href], input, select, summary, [tabindex]")].filter((el) =>
            el.offsetParent && !el.disabled && el.tabIndex >= 0);
        all[all.indexOf(trigger) - 1].focus();
    }""")
    page.keyboard.press("Tab")
    playwright.expect(trigger).to_be_focused()
    page.keyboard.press("Enter")
    playwright.expect(trigger).to_have_attribute("aria-expanded", "true")
    preview = page.locator("#map-layers-preview")
    playwright.expect(preview).to_be_visible()
    # One frame for all five: the page may still be smooth-scrolling to the focused button.
    tops = preview.evaluate("el => [...el.querySelectorAll('button')].map((b) => b.getBoundingClientRect().top)")
    assert len(tops) == 5 and max(tops) - min(tops) < 2
    assert preview.evaluate("el => el.scrollWidth <= el.clientWidth")
    for button in preview.locator("button").all():
        page.keyboard.press("Tab")
        playwright.expect(button).to_be_focused()
    page.keyboard.press("Enter")
    # One map shows both counties; the chosen county still scopes searches.
    playwright.expect(panel.locator("#map-layers-county")).to_have_text("Miami-Dade · Broward")
    playwright.expect(page.locator("#map-scope")).to_have_text("Miami-Dade and Broward")
    playwright.expect(panel.get_by_role("switch")).to_have_count(0)
    assert page.locator("#force").input_value() == "air"

    playwright.expect(panel.get_by_role("button", name="Close", exact=True)).to_be_focused()
    # The element buttons come next, in menu order, with the current one pressed.
    elements = panel.locator("#layer-forces .force-tile")
    names = page.locator("#layer-forces .force-tile").all_text_contents()
    playwright.expect(elements).to_have_text(names)
    for button in panel.locator("#layer-forces button").all():
        page.keyboard.press("Tab")
        playwright.expect(button).to_be_focused()
    pressed = page.evaluate("() => [...document.querySelectorAll('#layer-forces .force-tile')].map(b => b.getAttribute('aria-pressed'))")
    values = page.evaluate("() => [...document.querySelectorAll('#force option')].slice(1).map(o => o.value)")
    assert pressed == [str(value == "air").lower() for value in values]
    panel.locator('.force-row[data-force="water"] .force-tile').focus()
    page.keyboard.press("Enter")
    assert page.locator("#force").input_value() == "water"
    # No switches: the whole element shows all seven of its layers, listed as status rows
    # in chip order, each named exactly like its chip.
    playwright.expect(panel.get_by_role("switch")).to_have_count(0)
    rows = panel.locator("#water-layers [data-layer]:visible")
    chips = panel.locator('.force-row[data-force="water"] .force-topic')
    playwright.expect(rows).to_have_count(7)
    playwright.expect(rows.locator("[id$=-label]")).to_have_text(chips.all_text_contents())
    playwright.expect(panel.locator("#flood-label")).to_have_text("Rain & flash floods")
    playwright.expect(panel.locator("#rip-label")).to_have_text("Rip current")
    playwright.expect(panel.locator("#noaa-label")).to_have_text("NOAA tides & water levels")
    for row in rows.all():
        playwright.expect(row).to_have_class(LAYER_ON)
    flood, usgs = panel.locator('[data-layer="flood"]'), panel.locator('[data-layer="usgs"]')
    assert panel.evaluate("""el => {
      const panel = el.getBoundingClientRect();
      return panel.top >= 0 && panel.bottom <= innerHeight &&
        panel.left >= 0 && panel.right <= innerWidth;
    }""")

    rain = panel.locator('.force-row[data-force="water"] [data-topic="rain_flooding"]')
    rain.focus()
    page.keyboard.press("Enter")  # One chip shows only its own layer; every other row stays listed as Off.
    playwright.expect(flood).to_have_class(LAYER_ON)
    playwright.expect(usgs).not_to_have_class(LAYER_ON)
    playwright.expect(rows).to_have_count(7)
    playwright.expect(panel.locator("#beach-status")).to_have_text("Off")
    playwright.expect(panel.locator("#usgs-status")).to_have_text("Off")
    url = page.url
    page.keyboard.press("Escape")
    playwright.expect(panel).to_be_hidden()
    playwright.expect(trigger).to_be_focused()
    assert trigger.get_attribute("aria-expanded") == "false" and page.url == url

    open_layers(page)
    playwright.expect(flood).to_have_class(LAYER_ON)
    page.locator('[data-lang="es"]').click()
    playwright.expect(panel).to_be_hidden()
    playwright.expect(trigger).to_have_count(0)
    playwright.expect(page.get_by_role("button", name="Capas", exact=True)).to_be_visible()
    open_layers(page)
    playwright.expect(panel.locator("#flood-label")).to_have_text("Lluvias e inundaciones repentinas")
    playwright.expect(panel.locator("#usgs-status")).to_have_text("Desactivada")
    playwright.expect(flood).to_have_class(LAYER_ON)
    choose_force(page, "land")
    # Power outage has a row too: it says the layer is text only.
    playwright.expect(panel.locator("#power-label")).to_have_text("Cortes de luz")
    playwright.expect(panel.locator("#power-status")).to_contain_text("Solo texto")
    playwright.expect(panel.locator("#street-label")).to_have_text("Cierres de vías · Calles inundadas")
    panel.locator("#street-label").scroll_into_view_if_needed()
    assert panel.evaluate("""el => {
      const lastSwitch = el.querySelector('#street-label').getBoundingClientRect();
      return lastSwitch.bottom <= el.getBoundingClientRect().bottom;
    }""")
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a13_one_map_markers_choose_county_and_area(page):
    # No location dropdowns or county buttons: one map holds both counties' markers.
    assert page.locator("select#area, select#county, [data-county]").count() == 0
    markers = page.locator('.leaflet-overlay-pane [role="button"]')
    playwright.expect(markers).to_have_count(sum(len(app.map_areas(city)) for city in app.CITIES.values()))
    playwright.expect(page.locator("#map-scope")).to_have_text("Doral · Miami-Dade County")  # The test link opens Doral.
    page.locator('.leaflet-overlay-pane [aria-label="Fort Lauderdale"]').press("Enter")
    playwright.expect(page.locator("#map-scope")).to_have_text("Fort Lauderdale · Broward County")
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("Miami-Dade · Broward")
    assert "county=broward" in page.url and "area=fort_lauderdale" in page.url
    page.reload()
    playwright.expect(page.locator("#map-scope")).to_have_text("Fort Lauderdale · Broward County")
    page.locator('.leaflet-overlay-pane [aria-label="Doral"]').press("Enter")
    playwright.expect(page.locator("#map-scope")).to_have_text("Doral · Miami-Dade County")
    assert page.locator("#area").input_value() == "doral" and "county=miami-dade" in page.url
    page.locator("#reset-area").click()
    assert page.locator("#area").input_value() == ""
    playwright.expect(page.locator("#map-scope")).to_have_text("Miami-Dade and Broward")


@pytest.mark.parametrize(("page", "old_county", "kind", "new_county", "new_name"), [
    ((1280, "light"), "miami-dade", "brief", "broward", "Broward County"),
    ((360, "dark"), "broward", "board", "miami-dade", "Miami-Dade County"),
], indirect=["page"])
def test_a13_switch_county_during_delayed_search(page, server, old_county, kind, new_county, new_name, monkeypatch, web_clients):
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
        choose_county(page, "broward")
    busy = page.locator("#force")  # Every search control is disabled while a search runs.
    try:
        with page.expect_response(lambda response: f"/api/{kind}?" in response.url):
            # A shared link starts either search (Get brief is gone, redesign D5).
            page.goto(server + f"/?county={old_county}&lang=en&run={kind}" + ("&force=water" if kind == "board" else ""))
        assert blocked.wait(5)
        playwright.expect(busy).to_be_disabled()
        # A marker in the other county switches county and cancels the search.
        page.locator(f'.leaflet-overlay-pane [aria-label="{COUNTY_MARKER[new_county]}"]').press("Enter")
        playwright.expect(page.locator("#map-scope")).to_contain_text(new_name)
        playwright.expect(page.locator("#progress")).to_be_hidden()
        playwright.expect(busy).to_be_enabled()
        # A new search in the new county: its Water board, from the area summary.
        page.locator('#element-lines button[data-force="water"]').press("Enter")
        playwright.expect(page.locator("#result .card").first).to_be_attached()
        assert new_name in web_clients[0].calls[-1]["query"]
        release.set()
        assert completed.wait(5)
        playwright.expect(page.locator("#old-county-result, #result .error")).to_have_count(0)
        playwright.expect(page.locator("#map-scope")).to_contain_text(new_name)
        assert f"county={new_county}" in page.url
    finally:
        release.set()


@pytest.mark.parametrize(("page", "invalid_query"), [
    ((1280, "light"), "county=unknown"),
    ((360, "dark"), "county=broward&area=doral"),
], indirect=["page"])
def test_a13_invalid_link_stops_automatic_county_retrieval(page, invalid_query, web_clients):
    url = page.url.split("?", 1)[0]
    # Finish the fixture's valid-page navigation before tracking the invalid link.
    page.goto("about:blank")
    api_requests = []
    page.on("request", lambda req: api_requests.append(req.url) if "/api/" in req.url else None)
    page.goto(url + f"?force=water&topic=storms&lang=en&run=brief&{invalid_query}")
    playwright.expect(page.locator("#result .error")).to_contain_text("does not match a supported county")
    assert api_requests and all(url.endswith("/api/config") for url in api_requests)
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a13_legacy_miami_dade_link_opens_matching_brief(page, web_clients):
    page.goto(page.url.split("?", 1)[0] + "?area=doral&topic=storms&lang=en&run=brief")
    playwright.expect(page.locator("#result .finding").first).to_be_visible()
    playwright.expect(page.locator("#map-scope")).to_contain_text("Doral · Miami-Dade County")
    assert "Doral Miami-Dade County" in web_clients[0].calls[0]["query"]


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a11_fema_toggle_and_panel_dates_for_both_counties(page, monkeypatch, web_clients):
    calls = []
    panel_calls = []
    anchor = {"miami-dade": [-80.363, 25.811], "broward": [-80.141, 26.121]}

    def zones(county, bounds):
        # The map asks for both counties at once; each answers only for its own zone in view.
        calls.append((county, bounds))
        lon, lat = anchor[county]
        if not (bounds[0] < lon < bounds[2] and bounds[1] < lat < bounds[3]):
            return {"status": "ok", "features": []}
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
    open_layers(page)  # Opening Layers turns the default FEMA layer off.
    playwright.expect(page.locator("#fema-enabled")).not_to_be_checked()
    page.wait_for_load_state("networkidle")  # Requests from when it was on.
    calls.clear()
    page.evaluate("() => testMap.setView([25.811, -80.363], 14, {animate:false})")
    page.wait_for_timeout(500)
    assert calls == []  # Moving the map loads no zones while the layer is off.
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    page.locator("#map-layers-close").click()
    path = page.locator(".leaflet-fema-pane path.fema-zone")
    playwright.expect(path).to_have_count(1)
    assert {county for county, _ in calls} == {"miami-dade", "broward"}
    assert calls[-1][1][0] < -80.363 < calls[-1][1][2]
    path.press("Enter")
    popup = page.locator(".leaflet-popup-content")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", "2009-09-11")
    playwright.expect(popup).to_contain_text("12086C0317L")
    playwright.expect(popup).to_contain_text("Sep 11, 2009")
    assert panel_calls[-1] == ("miami-dade", tuple(anchor["miami-dade"]))
    # By keyboard: the popup slides while the map pans to fit it, so a mouse click can miss the button.
    # An open popup holds back new zones on purpose.
    page.locator(".leaflet-popup-close-button").last.press("Enter")
    playwright.expect(page.locator(".leaflet-popup")).to_have_count(0)
    calls.clear()
    page.evaluate("() => testMap.setView([26.121, -80.143], 14, {animate:false})")
    # Closing the popup can still reload the old view, so count only requests for the new one.
    def new_view():
        return sorted(county for county, bounds in calls if bounds[1] < 26.121 < bounds[3])
    for _ in range(100):
        if len(new_view()) >= 2:
            break
        page.wait_for_timeout(50)
    playwright.expect(path).to_have_count(1)
    assert new_view() == ["broward", "miami-dade"], page.evaluate("""() => JSON.stringify({
      center: testMap.getCenter(), zoom: testMap.getZoom(), popups: document.querySelectorAll(".leaflet-popup").length,
      fema: document.querySelector("#fema-enabled").checked, status: document.querySelector("#fema-status")?.textContent })""")
    page.locator('[data-lang="es"]').click()
    path.press("Space")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", "2024-07-31")
    playwright.expect(popup).to_contain_text("12011C0557J")
    playwright.expect(popup).to_contain_text("Fecha de vigencia del panel")
    assert panel_calls[-1] == ("broward", tuple(anchor["broward"]))
    # Choosing an element turns the FEMA layer off.
    choose_force(page, "air")
    playwright.expect(path).to_have_count(0)
    assert page.locator("#fema-panel").is_hidden()
    playwright.expect(page.locator("#fema-enabled")).not_to_be_checked()
    playwright.expect(page.locator("#fema-legend")).to_be_hidden()
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("force", ["air", "water", "fire", "land"])
@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_force_preview_hides_initial_fema_layer(page, force):
    fema = page.locator("#fema-enabled")
    playwright.expect(fema).to_be_checked()
    page.locator("#map-layers-toggle").hover()
    page.locator(f'[data-preview="{force}"]').click()
    playwright.expect(fema).not_to_be_checked()
    playwright.expect(page.locator("#fema-legend")).to_be_hidden()


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_county_wide_brief_fetches_both_counties(page, web_clients):
    page.goto(page.url.split("?", 1)[0] + "?lang=en&run=brief")  # A county-wide shared brief (Get brief is gone, D5).
    playwright.expect(page.locator("#map-scope")).to_have_text("Miami-Dade and Broward")
    result = page.locator("#result")
    playwright.expect(result.get_by_role("heading", name="Miami-Dade County", exact=True)).to_be_visible()
    playwright.expect(result.get_by_role("heading", name="Broward County", exact=True)).to_be_visible()
    queries = [call["query"] for call in web_clients[0].calls]
    assert any("Miami-Dade County" in query for query in queries)
    assert any("Broward County" in query for query in queries)


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_county_wide_brief_keeps_success_if_one_county_fails(page, monkeypatch):
    run_brief = app.Handler.run_brief

    def fail_broward(handler, query, emit):
        if query.get("county") == "broward":
            raise ValueError("Broward test outage")
        return run_brief(handler, query, emit)

    monkeypatch.setattr(app.Handler, "run_brief", fail_broward)
    page.goto(page.url.split("?", 1)[0] + "?lang=en&run=brief")
    result = page.locator("#result")
    playwright.expect(result.get_by_role("heading", name="Miami-Dade County", exact=True)).to_be_visible()
    playwright.expect(result.get_by_role("heading", name="Broward County", exact=True)).to_be_visible()
    playwright.expect(result).to_contain_text("Broward test outage")


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_county_wide_element_board_fetches_and_filters_both_counties(page, web_clients):
    page.locator("#reset-area").click()
    choose_force(page, "air")
    result = page.locator("#result")
    playwright.expect(result.get_by_role("heading", name="Miami-Dade County", exact=True)).to_be_visible()
    playwright.expect(result.get_by_role("heading", name="Broward County", exact=True)).to_be_visible()
    queries = [call["query"] for call in web_clients[0].calls]
    assert any("Miami-Dade County" in query for query in queries)
    assert any("Broward County" in query for query in queries)
    choose_topic(page, "air", "smoke")
    playwright.expect(result).to_be_visible()
    # One chosen topic shows its own section in each county, without the summary cards (redesign step 5).
    for section in result.locator(":scope > section").all():
        assert section.locator("section.topic:not([hidden])").count() == 1
        assert section.locator(".grid").first.is_hidden()


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_county_wide_element_board_keeps_success_if_one_county_fails(page, monkeypatch):
    run_board = app.Handler.run_board

    def fail_broward(handler, query, emit):
        if query.get("county") == "broward":
            raise ValueError("Broward board test outage")
        return run_board(handler, query, emit)

    monkeypatch.setattr(app.Handler, "run_board", fail_broward)
    page.locator("#reset-area").click()
    choose_force(page, "air")
    result = page.locator("#result")
    playwright.expect(result.get_by_role("heading", name="Miami-Dade County", exact=True)).to_be_visible()
    playwright.expect(result.get_by_role("heading", name="Broward County", exact=True)).to_be_visible()
    playwright.expect(result).to_contain_text("Broward board test outage")
    playwright.expect(result.locator("section").first.locator(".card").first).to_be_visible()


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_air_topics_in_layers_reuse_the_element_board(page, web_clients):
    assert page.locator("#topic").is_hidden()
    size = page.locator("#map").bounding_box()
    if page.viewport_size["width"] < 1024:
        assert abs(size["width"] / size["height"] - 16 / 9) < 0.02
    else:  # Redesign step 5: on desktop the map fills a sticky right column and stays fully in view.
        assert size["height"] >= size["width"] * .9 and size["y"] + size["height"] <= page.viewport_size["height"]
    choose_force(page, "air")
    playwright.expect(page.locator("#selected-topics")).to_contain_text("storms · smoke")
    choices = page.locator('[data-force="air"] .force-topic')
    playwright.expect(choices).to_have_text(["Storms", "Smoke"])
    playwright.expect(choices.nth(0)).to_have_attribute("aria-pressed", "true")
    playwright.expect(choices.nth(1)).to_have_attribute("aria-pressed", "true")
    assert page.locator('[data-force="fire"] .force-topic').count() == 3
    choices.nth(1).click()
    assert page.locator("#topic").input_value() == "smoke"
    playwright.expect(page.locator("#selected-topics")).to_contain_text("smoke")
    playwright.expect(page.locator("#selected-topics")).not_to_contain_text("storm")
    playwright.expect(choices.nth(1)).to_have_attribute("aria-pressed", "true")
    playwright.expect(choices.nth(0)).to_have_attribute("aria-pressed", "false")
    settle(page)
    assert board_forces(page) == ["air"]  # The Smoke chip reused the Air board.
    page.locator('[data-force="land"] [data-topic="power_outages"]').click()
    assert page.locator("#force").input_value() == "land"
    assert page.locator("#topic").input_value() == "power_outages"
    choices.nth(1).click()
    page.locator('[data-lang="es"]').click()
    playwright.expect(choices).to_have_text(["Tormentas", "Humo"])
    playwright.expect(choices.nth(1)).to_have_attribute("aria-pressed", "true")
    settle(page)
    # A chip of another element loads that element's whole board; returning to Air loads Air again.
    assert board_forces(page) == ["air", "land", "air"]
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_element_board_loads_once_and_chips_filter_it(page, web_clients):
    tavily, claude = web_clients
    choose_force(page, "water")
    result = page.locator("#result")
    playwright.expect(result).to_be_visible()
    settle(page)
    water = {"coastal_flooding", "rain_flooding", "boil_water", "beach_water_quality", "rip_currents"}
    assert board_forces(page) == ["water"]
    assert {card.get_attribute("href")[1:] for card in result.locator(".card h3 a").all()} == water
    calls = (len(tavily.calls), len(claude.calls))
    # Each chip shows its own card from the loaded board, with no new search.
    for topic in water:
        choose_topic(page, "water", topic)
        playwright.expect(result.locator(".card:not([hidden])")).to_have_count(1)
        assert result.locator(".card:not([hidden]) h3 a").get_attribute("href") == f"#{topic}"
    choose_force(page, "water")
    playwright.expect(result.locator(".card:not([hidden])")).to_have_count(len(water))
    settle(page)
    assert board_forces(page) == ["water"] and (len(tavily.calls), len(claude.calls)) == calls
    assert_layers_only_load_boards(page)


def serve_alerts(monkeypatch, *events):
    """Serve one active NWS alert per event to both counties, each drawn over the same sample area."""
    from flood_alerts import flood_snapshot

    now = datetime.now(timezone.utc)
    shape = SAMPLE["flood"]["features"][0]["geometry"]

    def alert(number, event):
        url = f"https://api.weather.gov/alerts/urn:oid:test-alert.{number}"
        return {"type": "Feature", "id": url, "geometry": shape, "properties": {
            "@id": url, "id": f"urn:oid:test-alert.{number}", "status": "Actual", "messageType": "Alert",
            "event": event, "areaDesc": "Inland Miami-Dade County", "headline": event,
            "sent": now.isoformat(), "expires": (now + timedelta(hours=2)).isoformat()}}

    features = [alert(number, event) for number, event in enumerate(events)]
    feed = app.FloodWarningFeed(lambda: flood_snapshot(features, app.CITY["topics"], now=now))
    monkeypatch.setattr(app, "FLOOD_WARNINGS", feed)
    monkeypatch.setattr(app, "BROWARD_WARNINGS", feed)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_air_chips_show_storm_and_smoke_outlines_and_notices(page, monkeypatch):
    serve_alerts(monkeypatch, "Tornado Warning", "Air Quality Alert", "Heat Advisory")
    storms, smoke, heat = (page.locator(f".leaflet-water-pane .water-{layer}") for layer in ("storms", "smoke", "heat"))
    notices = page.locator("#water-notice-list li")

    # The whole Air element shows both of its layers and only its own notices.
    choose_force(page, "air")
    page.locator("#map-layers-close").click()
    page.locator("#water-refresh").click()
    playwright.expect(storms).to_have_count(1)
    playwright.expect(smoke).to_have_count(1)
    playwright.expect(heat).to_have_count(0)
    assert smoke.get_attribute("stroke-dasharray") and not storms.get_attribute("stroke-dasharray")
    playwright.expect(notices).to_have_count(2)
    playwright.expect(page.locator("#water-help")).to_contain_text("Purple marks storm alerts")
    # Each Air chip shows only its own layer.
    choose_topic(page, "air", "storms")
    playwright.expect(storms).to_have_count(1)
    playwright.expect(smoke).to_have_count(0)
    choose_topic(page, "air", "smoke")
    playwright.expect(storms).to_have_count(0)
    playwright.expect(smoke).to_have_count(1)
    playwright.expect(page.locator('[data-layer="smoke"]')).to_have_class(LAYER_ON)
    # Fire shows its own outline and notice, never Air's.
    choose_force(page, "fire")
    playwright.expect(heat).to_have_count(1)
    playwright.expect(storms).to_have_count(0)
    playwright.expect(smoke).to_have_count(0)
    playwright.expect(notices).to_have_count(1)
    playwright.expect(notices).to_contain_text("Heat Advisory")
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_boil_water_chip_pins_places_named_in_the_water_board(page, monkeypatch):
    doral = next(area for area in app.CITY["neighborhoods"] if area["id"] == "doral")
    named = "Boil water notice for parts of Doral after a water main break."

    def with_places(data, city):
        # The matching itself is covered in test_boil_water_places.py; here the board names Doral.
        brief = data.get("briefs", {}).get("boil_water")
        if brief is not None:
            brief["places"] = [{**{k: doral[k] for k in ("id", "name", "lat", "lon")}, "findings": [named]}]
        return data

    monkeypatch.setattr(app, "add_boil_water_places", with_places)
    pins = page.locator(".leaflet-marker-pane .boil-place-pin")
    status = page.locator("#boil-status")

    open_layers(page)
    playwright.expect(status).to_have_text("Places appear after the Water results load.")
    choose_force(page, "water")  # Loads the whole Water board, boil water included.
    playwright.expect(pins).to_have_count(1)
    playwright.expect(status).to_have_text("1 places named in findings · approximate")
    choose_topic(page, "water", "boil_water")
    playwright.expect(pins).to_have_count(1)
    playwright.expect(page.locator(".leaflet-marker-pane .beach-site-pin")).to_have_count(0)
    page.locator("#map-layers-close").click()
    page.locator(".boil-place-pin[title='Doral']").focus()
    page.keyboard.press("Enter")
    popup = page.locator(".boil-place-detail")
    playwright.expect(popup).to_contain_text("Approximate location")
    playwright.expect(popup).to_contain_text(named)
    choose_force(page, "fire")
    playwright.expect(pins).to_have_count(0)
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_beach_chip_pins_sampling_sites_that_link_to_their_results(page, monkeypatch):
    serve_alerts(monkeypatch, "Rip Current Statement")
    pins = page.locator(".leaflet-marker-pane .beach-site-pin")
    rip = page.locator(".leaflet-water-pane .water-rip")

    # The whole Water element shows the sampling sites of both counties next to its alert layers.
    choose_force(page, "water")
    playwright.expect(pins).to_have_count(2)
    playwright.expect(page.locator("#beach-status")).to_contain_text("2 sampling sites")
    page.locator("#map-layers-close").click()
    page.locator("#water-refresh").click()
    playwright.expect(rip).to_have_count(1)
    # The Beach water quality chip shows only the pins.
    choose_topic(page, "water", "beach_water_quality")
    playwright.expect(pins).to_have_count(2)
    playwright.expect(rip).to_have_count(0)
    playwright.expect(page.locator('[data-layer="beach"]')).to_have_class(LAYER_ON)
    page.locator("#map-layers-close").click()
    page.locator(".beach-site-pin[title='BAHIA MAR']").focus()
    page.keyboard.press("Enter")  # Keyboard users open a pin's popup, wherever it sits in the view.
    popup = page.locator(".beach-site-detail")
    playwright.expect(popup).to_contain_text("this pin shows where water is tested")
    link = popup.get_by_role("link", name="Latest results on floridahealth.gov")
    assert link.get_attribute("href").startswith("https://www.floridahealth.gov/")
    assert link.get_attribute("rel") == "noopener noreferrer"
    # Another chip, or another element, removes the pins.
    choose_topic(page, "water", "rip_currents")
    playwright.expect(pins).to_have_count(0)
    choose_force(page, "fire")
    playwright.expect(pins).to_have_count(0)
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_rip_current_chip_shows_only_rip_and_surf_outlines(page, monkeypatch):
    serve_alerts(monkeypatch, "Rip Current Statement", "Flood Warning", "Coastal Flood Advisory")
    rip, flood, coastal = (page.locator(f".leaflet-water-pane .water-{layer}") for layer in ("rip", "flood", "coastal"))
    notices = page.locator("#water-notice-list li")

    # The whole Water element shows all three of its alert layers.
    choose_force(page, "water")
    page.locator("#map-layers-close").click()
    page.locator("#water-refresh").click()
    playwright.expect(rip).to_have_count(1)
    playwright.expect(flood).to_have_count(1)
    playwright.expect(coastal).to_have_count(1)
    assert rip.get_attribute("stroke-dasharray") == "1 6"
    playwright.expect(notices).to_have_count(3)
    playwright.expect(page.locator("#water-help")).to_contain_text("Dotted lines mark rip current")
    # The Rip current chip shows only its own layer.
    choose_topic(page, "water", "rip_currents")
    playwright.expect(rip).to_have_count(1)
    playwright.expect(flood).to_have_count(0)
    playwright.expect(coastal).to_have_count(0)
    playwright.expect(page.locator('[data-layer="rip"]')).to_have_class(LAYER_ON)
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_fire_chips_show_heat_and_wildfire_outlines_and_notices(page, monkeypatch):
    serve_alerts(monkeypatch, "Heat Advisory", "Red Flag Warning", "Flood Warning")
    heat, wildfire, flood = (page.locator(f".leaflet-water-pane .water-{layer}") for layer in ("heat", "wildfire", "flood"))
    notices = page.locator("#water-notice-list li")

    # The whole Fire element shows both of its layers and only its own notices.
    choose_force(page, "fire")
    page.locator("#map-layers-close").click()
    page.locator("#water-refresh").click()
    playwright.expect(heat).to_have_count(1)
    playwright.expect(wildfire).to_have_count(1)
    playwright.expect(flood).to_have_count(0)
    assert wildfire.get_attribute("stroke-dasharray")
    playwright.expect(notices).to_have_count(2)
    playwright.expect(page.locator("#water-help")).to_contain_text("Orange marks heat alerts")
    # Each Fire chip shows only its own layer.
    choose_topic(page, "fire", "heat")
    playwright.expect(heat).to_have_count(1)
    playwright.expect(wildfire).to_have_count(0)
    choose_topic(page, "fire", "wildfire")
    playwright.expect(heat).to_have_count(0)
    playwright.expect(wildfire).to_have_count(1)
    playwright.expect(page.locator('[data-layer="wildfire"]')).to_have_class(LAYER_ON)
    # Water shows its own outline and notice, never Fire's.
    choose_force(page, "water")
    playwright.expect(flood).to_have_count(1)
    playwright.expect(heat).to_have_count(0)
    playwright.expect(wildfire).to_have_count(0)
    playwright.expect(notices).to_have_count(1)
    playwright.expect(notices).to_contain_text("Flood Warning")
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_water_topic_filters_visible_warning_outlines(page):
    update(page, "flood", SAMPLE["flood"])
    update(page, "coastal", SAMPLE["coastal"])
    flood, coastal = page.locator(".water-flood"), page.locator(".water-coastal")
    # The whole Water element shows both layers; each chip shows only its own layer.
    playwright.expect(flood).to_have_count(1)
    playwright.expect(coastal).to_have_count(1)
    choose_topic(page, "water", "coastal_flooding")
    playwright.expect(flood).to_have_count(0)
    playwright.expect(coastal).to_have_count(1)
    choose_topic(page, "water", "rain_flooding")
    playwright.expect(flood).to_have_count(1)
    playwright.expect(coastal).to_have_count(0)
    # Storms belongs to Air only; Water has no Storms chip.
    playwright.expect(page.locator('[data-force="water"] [data-topic="storms"]')).to_have_count(0)
    playwright.expect(page.locator('[data-force="air"] [data-topic="storms"]')).to_have_count(1)
    choose_topic(page, "water", "boil_water")  # No layer belongs to this topic.
    playwright.expect(flood).to_have_count(0)
    playwright.expect(coastal).to_have_count(0)
    choose_force(page, "water")
    playwright.expect(flood).to_have_count(1)
    playwright.expect(coastal).to_have_count(1)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_more_opens_map_details_without_fema_switch(page):
    page.locator("#map-layers-toggle").hover()
    page.locator("#map-layers-more").click()
    panel = page.locator("#map-layers-panel")
    playwright.expect(panel).to_be_visible()
    playwright.expect(panel.locator("#map-layers-title")).to_have_text("Layers")  # The same name as its button.
    assert not panel.get_by_role("switch", name="FEMA flood zones").count()
    playwright.expect(panel.locator("#layer-forces .force-tile")).to_have_count(4)
    choose_force(page, "water")
    playwright.expect(panel.locator("#flood-label")).to_have_text("Rain & flash floods")
    playwright.expect(panel.get_by_role("switch")).to_have_count(0)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_high_risk_flood_zones_start_on_and_hide_when_selecting_layers_or_elements(page, server, web_clients):
    """The largest A and V zones cover both counties on the wide view; zooming in gives every zone."""
    tavily, claude = web_clients
    overview = page.locator(".leaflet-fema-pane .fema-overview")
    status = page.locator("#fema-status")
    page.goto(server + "/?lang=en")
    page.wait_for_function("() => !document.querySelector('#force').disabled")
    playwright.expect(overview).to_have_count(4)
    open_layers(page)
    playwright.expect(page.locator("#fema-enabled")).not_to_be_checked()
    playwright.expect(overview).to_have_count(0)
    playwright.expect(page.locator("#fema-legend")).to_be_hidden()
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    playwright.expect(overview).to_have_count(4)  # Two fixture zones in each county.
    assert page.locator(".leaflet-fema-pane .fema-overview.fema-zone-v").count() == 2
    playwright.expect(status).to_contain_text("largest high-risk")
    playwright.expect(page.locator("#fema-legend")).to_be_visible()
    assert page.evaluate("() => getComputedStyle(document.querySelector('.fema-overview')).pointerEvents") == "none"

    choose_force(page, "air")
    playwright.expect(page.locator("#fema-enabled")).not_to_be_checked()
    playwright.expect(overview).to_have_count(0)
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    playwright.expect(overview).to_have_count(4)

    # Zoomed in, the overview gives way to the detailed layer and its own status.
    page.evaluate("() => testMap.setView([25.8195, -80.3553], 14, {animate:false})")
    playwright.expect(overview).to_have_count(0)
    playwright.expect(status).not_to_contain_text("largest high-risk")
    page.evaluate("() => testMap.setView([25.75, -80.4], 9, {animate:false})")
    playwright.expect(overview).to_have_count(4)

    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    playwright.expect(overview).to_have_count(0)
    playwright.expect(page.locator("#fema-legend")).to_be_hidden()
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    playwright.expect(overview).to_have_count(4)
    page.locator('[data-lang="es"]').click()
    playwright.expect(status).to_contain_text("mayores zonas")
    assert_layers_only_load_boards(page)  # Choosing Air loaded its board, nothing else.


@pytest.mark.parametrize(("page", "county", "lon", "lat"), [
    ((1280, "light"), "miami-dade", -80.13, 25.79), ((360, "dark"), "broward", -80.14, 26.12),
], indirect=["page"])
def test_a11_fema_revalidates_visible_zones_and_reports_coverage_states(page, county, lon, lat, monkeypatch, web_clients):
    open_layers(page)  # Stop the initial FEMA request before installing the scripted responses.
    # This case scripts one response per timed refresh. Popup auto-pan can move
    # the viewport on mobile and consume a scripted response on popup close.
    # Keep this view fixed; separate popup tests cover auto-pan and mobile fit.
    page.evaluate("([lat, lon]) => { L.Popup.mergeOptions({autoPan:false}); testMap.setView([lat, lon], 14, {animate:false}); }", [lat, lon])
    page.clock.install()
    # Both counties are asked each time; both follow the same script, so the view's state is clear.
    script = [("partial", "AE"), ("ok", "VE"), ("empty", None), ("unavailable", None)]
    responses = {name: iter(script) for name in app.CITIES}
    requests = []

    def zones(selected, bounds):
        requests.append(selected)
        status, zone = next(responses[selected])
        if selected != county:
            zone = None
            status = "empty" if status in ("ok", "partial") else status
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
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    status = page.locator("#fema-status")
    outlines = page.locator(".leaflet-fema-pane path.fema-zone")
    playwright.expect(status).to_contain_text("coverage is incomplete")
    playwright.expect(outlines).to_have_attribute("aria-label", "FEMA zone AE")
    outlines.press("Enter")
    playwright.expect(page.locator(".leaflet-popup-content")).to_contain_text("FEMA returned no panel at this point")
    page.keyboard.press("Escape")
    page.clock.fast_forward(30_000)
    playwright.expect(outlines).to_have_attribute("aria-label", "FEMA zone VE")
    playwright.expect(status).to_contain_text("Effective FEMA flood zones")
    page.clock.fast_forward(30_000)
    playwright.expect(status).to_contain_text("Coverage may be missing")
    playwright.expect(outlines).to_have_count(0)
    page.clock.fast_forward(30_000)
    playwright.expect(status).to_contain_text("FEMA zones are unavailable")
    assert outlines.count() == 0 and sorted(requests) == sorted(list(app.CITIES) * 4)
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_a9_independent_water_layers(page, web_clients, no_live_nws):
    tavily, claude = web_clients
    paths = page.locator(".leaflet-water-pane path")
    result = page.locator("#result")
    assert not tavily.calls and not claude.calls
    assert paths.count() == 0

    # Choosing Water loads its whole board once. Start measuring after the response.
    choose_force(page, "water")
    playwright.expect(result).to_be_visible()
    settle(page)
    assert board_forces(page) == ["water"]
    calls = (len(tavily.calls), len(claude.calls))
    no_live_nws.clear()
    requests = []
    page.on("request", lambda req: requests.append(req.url) if "/api/" in req.url else None)
    # Let the initial flight to Doral finish. Calling Leaflet's stop() during
    # that flight can schedule a zoom snap after the test sets its viewport.
    page.wait_for_function("() => testMap.getZoom() === 12")
    page.evaluate("() => { testMap.setView([25.81, -80.26], 10, {animate: false}); }")
    original = view(page)[:3]
    assert original[0] == "doral"

    update(page, "flood", SAMPLE["flood"])
    update(page, "coastal", SAMPLE["coastal"])
    # The whole Water element shows both layers; each chip shows only its own, from the same board.
    playwright.expect(paths).to_have_count(2)
    for path in paths.all():
        assert path.bounding_box()["width"] > 0
    choose_topic(page, "water", "rain_flooding")
    playwright.expect(paths).to_have_count(1)
    assert page.locator(".water-flood").count() == 1 and layer_on(page, "flood") and not layer_on(page, "coastal")
    choose_topic(page, "water", "coastal_flooding")
    playwright.expect(paths).to_have_count(1)
    assert page.locator(".water-coastal").get_attribute("stroke-dasharray")
    choose_force(page, "water")
    playwright.expect(paths).to_have_count(2)
    assert view(page)[:3] == original and result.is_visible()

    page.locator('[data-lang="es"]').click()
    assert paths.count() == 2 and view(page)[:3] == original
    update(page, "flood", None)
    assert "Datos desactualizados" in page.locator("#flood-status").inner_text()
    assert "Disponible" in page.locator("#coastal-status").inner_text()
    assert paths.count() == 1 and page.locator(".water-coastal").count() == 1
    page.locator('[data-lang="en"]').click()
    assert view(page)[:3] == original and result.is_visible()
    choose_topic(page, "water", "rain_flooding")  # The flood layer has no current data.
    playwright.expect(paths).to_have_count(0)
    choose_force(page, "water")
    playwright.expect(paths).to_have_count(1)
    settle(page)  # Count after any search the clicks started, so a new board would show up here.
    # Chips and language changes never search while the board covers them.
    assert board_forces(page) == ["water"] and (len(tavily.calls), len(claude.calls)) == calls

    choose_force(page, "air")
    assert page.locator("#water-layers").is_hidden() and paths.count() == 0
    update(page, "flood", SAMPLE["flood"])  # Late data while Water is hidden.
    assert paths.count() == 0
    choose_force(page, "water")
    playwright.expect(paths).to_have_count(2)
    assert layer_on(page, "flood") and layer_on(page, "coastal")
    settle(page)
    assert view(page)[:3] == original and result.is_visible()
    # The default flood-risk overview loads at most once per county, when the map first shows a wide view.
    overview = [url for url in requests if "/api/flood-risk-overview?" in url]
    assert len(overview) == len(set(overview)) <= 2
    requests = [url for url in requests if url not in overview]
    # Only the two element boards were fetched: Air, then Water again.
    assert requests == [url for url in requests if "/api/board?" in url] and board_forces(page) == ["water", "air", "water"]
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize(("page", "county"), [
    ((1280, "light"), "miami-dade"), ((360, "dark"), "miami-dade"),
    ((1280, "dark"), "broward"), ((360, "light"), "broward"),
], indirect=["page"])
def test_a12_bilingual_legend_and_warning_overlap(page, county, monkeypatch, web_clients):
    lon, lat = (-80.365, 25.811) if county == "miami-dade" else (-80.141, 26.121)
    page.evaluate("([lat, lon]) => testMap.setView([lat, lon], 14, {animate:false})", [lat, lon])

    def zone(code, x, y):
        box = [[x-.0015, y-.0015], [x+.0015, y-.0015], [x+.0015, y+.0015], [x-.0015, y+.0015], [x-.0015, y-.0015]]
        return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [box]},
                "properties": {"zone": code, "point": [x, y]}}

    known = zone("AE", lon, lat)
    coastal = zone("VE", lon + .0035, lat)
    # Zone types the map does not show are skipped even if they arrive.
    hidden = [zone(code, lon - .0035 * (i + 1), lat - .0035) for i, code in enumerate(["OPEN WATER", "Z9", "X", "AREA NOT INCLUDED"])]
    zones = [known, coastal, *hidden]
    monkeypatch.setattr(app, "flood_zones", lambda selected, bounds: {
        "status": "ok", "features": zones if selected == county else []})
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
    open_layers(page)
    playwright.expect(fema_switch).not_to_be_checked()
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    page.locator("#map-layers-close").click()
    legend = page.locator("#fema-legend")
    known_outline = page.locator(".leaflet-fema-pane .fema-zone-a")
    coastal_outline = page.locator(".leaflet-fema-pane .fema-zone-v")
    flood_outline = page.locator(".leaflet-water-pane .water-flood")
    playwright.expect(legend.locator("summary")).to_have_text("Flood map legend")
    # One merged set of A and V rows, the same blues at every zoom; nothing else.
    playwright.expect(legend.locator("[data-legend=zones] li")).to_have_text(
        ["A family · Special flood hazard", "V family · Coastal high hazard"])
    for gone in ("Open water", "Unmapped", "Unknown", "Moderate", "County view", "Zoomed in"):
        playwright.expect(legend).not_to_contain_text(gone)
    assert legend.locator("[data-legend=warnings] li").count() == 3  # Rain floods, coastal and rip current.
    playwright.expect(known_outline).to_have_attribute("fill", "#6baed6")
    playwright.expect(coastal_outline).to_have_attribute("fill", "#2171b5")
    assert page.locator(".leaflet-fema-pane path.fema-zone").count() == 2
    same_color = known_outline.evaluate("""path => getComputedStyle(path).stroke ===
        getComputedStyle(document.querySelector('#fema-legend .zone-a')).borderTopColor""")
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
    playwright.expect(legend).to_contain_text("Alertas vigentes del NWS")
    playwright.expect(legend).not_to_contain_text("Agua abierta")
    coastal_outline.press("Enter")
    popup = page.locator(".leaflet-popup-content").filter(has_text="Zona FEMA VE")
    playwright.expect(popup).to_contain_text("Familia V · Peligro costero alto")
    playwright.expect(popup).to_contain_text("Fecha de vigencia del panel")
    playwright.expect(popup.locator("time")).to_have_attribute("datetime", effective)
    page.locator(".leaflet-popup").filter(has_text="Zona FEMA VE").locator(".leaflet-popup-close-button").click()
    legend.scroll_into_view_if_needed()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    open_layers(page)  # Opening Layers hides the FEMA zones.
    playwright.expect(page.locator("#fema-enabled")).not_to_be_checked()
    playwright.expect(legend).to_be_hidden()
    playwright.expect(known_outline).to_have_count(0)
    playwright.expect(flood_outline).to_have_count(1)
    choose_topic(page, "water", "coastal_flooding")  # Only the coastal layer stays.
    playwright.expect(flood_outline).to_have_count(0)
    page.evaluate("() => document.querySelector('#fema-enabled').click()")
    playwright.expect(known_outline).to_have_count(1)
    playwright.expect(flood_outline).to_have_count(0)
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_more_panel_lists_each_elements_topics_on_one_line(page):
    page.locator("#map-layers-toggle").click()
    page.locator("#map-layers-more").click()
    expected = {"air": ["Storms", "Smoke"], "fire": ["Heat", "Wildfire", "NASA satellite detections"],
                "land": ["Power outage", "Road closure", "Street flood"]}
    for force, topics in expected.items():
        playwright.expect(page.locator(f'#layer-forces .force-row[data-force="{force}"] .force-topic')).to_have_text(topics)
    lines = page.evaluate("""() => [...document.querySelectorAll('#layer-forces .force-row')].map(row =>
        new Set([...row.querySelectorAll('.force-topic')].map(b => b.offsetTop)).size)""")
    assert lines == [1] * len(lines)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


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
    assert "no map outline" in notice.last.inner_text()
    page.wait_for_function("() => testMap.getZoom() === 12")
    outline = page.locator(".water-flood")
    playwright.expect(outline).to_have_count(1)
    outline.scroll_into_view_if_needed()
    # Click a point that is really on the outline: its box can reach past the map's edge (redesign step 5 map shape).
    point = page.evaluate("""() => {
        const outline = document.querySelector(".water-flood"), r = outline.getBoundingClientRect();
        for (let fy = .9; fy > .1; fy -= .05) for (let fx = .2; fx < .8; fx += .05) {
            const x = r.x + r.width * fx, y = r.y + r.height * fy;
            if (document.elementFromPoint(x, y) === outline) return [x, y];
        }
        return null;
    }""")
    assert point, "the flood outline is not clickable anywhere"
    page.mouse.click(*point)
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
    # Miami-Dade's refresh failed while Broward's succeeded: coverage reads as incomplete.
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("one county could not be refreshed")
    assert notice.count() == 1 and outline.count() == 0
    page.locator('[data-lang="es"]').click()
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("no se pudo actualizar uno de los condados")
    playwright.expect(notice).to_contain_text("Coastal Flood Advisory")
    now += timedelta(seconds=30)
    page.locator("#water-refresh").click()
    playwright.expect(page.locator("#water-feed-status")).to_contain_text("Sin alertas vigentes del NWS")
    assert notice.count() == 0 and len(calls) == 3
    assert all(not client.calls for client in web_clients)


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
def test_phone_layers_give_the_line_to_chips_and_keep_the_chosen_chip_readable(page):
    """At 360 px a tile shows only its symbol, keeps its name for screen readers, and chips stay on one line."""
    open_layers(page)
    water = page.locator('.force-row[data-force="water"]')
    tile, row = water.locator(".force-tile"), water.locator(".force-topics")
    playwright.expect(tile).to_have_accessible_name("Water")
    assert tile.bounding_box()["width"] <= 50 and row.bounding_box()["width"] >= 230
    assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
    assert row.evaluate("el => el.scrollLeft") == 0  # The whole element starts at its first chip.
    playwright.expect(row).to_have_class(re.compile(r"\bmore-right\b"))
    for topic in ("usgs_water", "rain_flooding"):  # The last chip, then one wider than the row.
        choose_topic(page, "water", topic)
        if page.locator("#map-layers-panel").is_hidden():
            open_layers(page)
        assert row.evaluate("""el => {
          const chip = el.querySelector('[aria-pressed="true"]').getBoundingClientRect(), box = el.getBoundingClientRect();
          return chip.left >= box.left - 1 && (chip.right <= box.right + 1 || chip.width > box.width);
        }"""), topic
    # Every row that is off reads only Off, alert layers included.
    playwright.expect(page.locator("#coastal-status")).to_have_text("Off")
    playwright.expect(page.locator("#usgs-status")).to_have_text("Off")

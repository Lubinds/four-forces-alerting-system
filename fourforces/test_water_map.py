"""A9. Run with Google Chrome and uv run --group browser pytest -q fourforces/test_water_map.py."""

import json
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api", reason="A9 uses the optional browser group")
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

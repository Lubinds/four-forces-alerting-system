"""Street report layer in headless Chrome (M6.5.3). Run with uv run --group browser pytest -q fourforces/test_street_map.py."""

import re
from datetime import datetime, timezone

import pytest

import app
from test_water_map import (  # noqa: F401  (shared browser fixtures)
    assert_layers_only_load_boards, chrome, choose_county, choose_force, choose_topic, layer_on, page, playwright,
)

# One map shows both counties: each county's pin is named for its place.
PIN = {"miami-dade": ".street-report-pin[title*='Miami,']", "broward": ".street-report-pin[title*='Pompano Beach']"}


def refetch_street(page):
    """Leave the street layer and choose it again, which loads both counties again."""
    choose_topic(page, "land", "power_outages")
    choose_topic(page, "land", "street_flooding")


@pytest.fixture
def archive(monkeypatch):
    import storm_report_locations as locations
    from fakes import storm_archive

    now = datetime.now(timezone.utc)
    calls = []

    def snapshot():
        calls.append(now)
        return storm_archive.archive_snapshot(now)

    monkeypatch.setattr(locations, "_counties", storm_archive.census_counties)
    monkeypatch.setattr(locations, "_roads", storm_archive.census_roads)
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(snapshot))
    return calls


@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_street_switch_loads_county_reports_without_search_or_other_layers(page, archive, web_clients, no_live_nws):
    tavily, claude = web_clients
    requests = []
    page.on("request", lambda req: requests.append(req.url) if "/api/storm-reports" in req.url else None)
    street = page.locator('[data-layer="street"]')
    pins = page.locator(".leaflet-marker-pane .street-report-pin")
    section = page.locator("#street-reports")

    choose_topic(page, "land", "power_outages")  # A Land chip without the street layer.
    playwright.expect(page.locator("#street-status")).to_have_text("Off")
    assert not requests and section.is_hidden() and pins.count() == 0

    choose_topic(page, "land", "street_flooding")
    playwright.expect(street).to_have_class(re.compile(r"\blayer-on\b"))
    playwright.expect(page.locator("#street-status")).to_contain_text("2 on the map")
    playwright.expect(pins).to_have_count(2)  # One pin in each county.
    playwright.expect(section).to_be_visible()
    items = page.locator("#street-report-list li")
    assert items.count() >= 3
    playwright.expect(page.locator("#street-report-list")).to_contain_text("Reported point is on the county line")
    playwright.expect(page.locator("#street-report-list")).to_contain_text("No map location in the report")
    playwright.expect(page.locator("#street-report-list")).to_contain_text("Interstate 95")  # A Broward report.
    assert sorted(url.split("?")[1] for url in requests) == ["county=broward", "county=miami-dade"]
    notes = page.locator("#street-notes")
    playwright.expect(notes).to_contain_text("most flooded streets are never reported")
    playwright.expect(notes).to_contain_text("4 older reports have left the map.")
    playwright.expect(page.locator("#street-status")).to_contain_text("Last NWS update")
    assert not layer_on(page, "flood") and not layer_on(page, "coastal")
    assert not page.locator(".leaflet-water-pane path").count()
    assert_layers_only_load_boards(page)

    # The pin is a keyboard-reachable marker with a localized name and a text-only popup.
    marker = page.locator(PIN["miami-dade"])
    assert marker.get_attribute("title").startswith("Flood report: Flash flood, Miami,")
    marker.focus()
    page.keyboard.press("Enter")
    popup = page.locator(".leaflet-popup-content .street-report-detail").last  # A closed popup may still be fading out.
    playwright.expect(popup).to_contain_text("NWS event time ·")
    playwright.expect(popup).to_contain_text("Source records · synthetic-current-pin")
    page.keyboard.press("Escape")

    page.get_by_role("button", name="Español").click()
    playwright.expect(page.locator("#street-status")).to_contain_text("2 en el mapa")
    assert pins.first.get_attribute("title").startswith("Reporte de inundación: Inundación repentina")

    # Choosing a county scopes searches only: the layer keeps both counties without reloading.
    choose_county(page, "broward")
    # The area summary (redesign step 4) reads the new county's reports once for its Land line; the layer does not reload.
    playwright.expect(page.locator("#start-view")).to_be_visible()
    assert len(requests) == 3 and requests[2].endswith("county=broward") and layer_on(page, "street")
    playwright.expect(pins).to_have_count(2)

    choose_topic(page, "land", "power_outages")
    playwright.expect(pins).to_have_count(0)
    playwright.expect(section).to_be_hidden()
    playwright.expect(page.locator("#street-status")).to_have_text("Desactivada")
    assert_layers_only_load_boards(page)


@pytest.mark.parametrize("page", [(1280, "light")], indirect=True)
def test_street_layer_hides_outside_land_and_fails_on_its_own(page, monkeypatch, archive, no_live_nws):
    choose_force(page, "land")  # The whole element shows its street layer.
    playwright.expect(page.locator(".street-report-pin")).to_have_count(2)
    choose_force(page, "air")
    playwright.expect(page.locator(".street-report-pin")).to_have_count(0)
    playwright.expect(page.locator("#street-reports")).to_be_hidden()
    choose_force(page, "land")
    playwright.expect(page.locator(".street-report-pin")).to_have_count(2)

    def down():
        raise TimeoutError("NWS report layer down")

    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(down))
    refetch_street(page)
    playwright.expect(page.locator("#street-status")).to_have_text("Reports unavailable · No successful update yet")
    playwright.expect(page.locator(".street-report-pin")).to_have_count(0)
    # The NWS notice feed and the Water layers keep working.
    choose_force(page, "water")
    playwright.expect(page.locator("#water-refresh")).to_be_enabled()
    playwright.expect(page.locator('[data-layer="flood"]')).to_have_class(re.compile(r"\blayer-on\b"))


@pytest.mark.parametrize("page", [(360, "dark")], indirect=True)
def test_street_layer_reports_partial_street_lookup(page, monkeypatch, archive):
    import storm_report_locations as locations

    def roads_down(*args):
        raise TimeoutError("Census roads down")

    monkeypatch.setattr(locations, "_roads", roads_down)
    choose_force(page, "land")
    playwright.expect(page.locator("#street-notes")).to_contain_text("Some street lookups failed")
    playwright.expect(page.locator(".street-report-pin")).to_have_count(0)
    playwright.expect(page.locator("#street-report-list")).to_contain_text("Street lookup unavailable; shown as text")
    assert page.locator("#street-reports").get_attribute("data-state") == "partial"


# M6.5.7: each county in each language, both themes at both widths, by keyboard only.
@pytest.mark.parametrize(("page", "county", "lang", "chip_name", "count", "reason"), [
    ((1280, "dark"), "miami-dade", "es", "Calles inundadas", "2 en el mapa", "límite del condado"),
    ((360, "light"), "miami-dade", "en", "Street flood", "2 on the map", "on the county line"),
    ((1280, "light"), "broward", "en", "Street flood", "2 on the map", "No single street junction named"),
    ((360, "dark"), "broward", "es", "Calles inundadas", "2 en el mapa", "No nombra un solo cruce de calles"),
], indirect=["page"])
def test_street_layer_matrix_by_keyboard(page, archive, web_clients, county, lang, chip_name, count, reason):
    choose_county(page, county)
    if lang == "es":
        page.locator('[data-lang="es"]').click()
    choose_force(page, "land")
    page.locator("#map-layers-close").click()
    trigger = page.locator("#map-layers-toggle")
    trigger.focus()
    page.keyboard.press("Enter")
    page.locator("#map-layers-more").focus()
    page.keyboard.press("Enter")
    street = page.locator("#layer-forces").get_by_role("button", name=chip_name, exact=True)
    for _ in range(30):
        if street.evaluate("el => el === document.activeElement"):
            break
        page.keyboard.press("Tab")
    playwright.expect(street).to_be_focused()
    page.keyboard.press("Enter")
    playwright.expect(street).to_have_attribute("aria-pressed", "true")
    playwright.expect(page.locator("#street-status")).to_contain_text(count)
    playwright.expect(page.locator("#street-report-list")).to_contain_text(reason)

    # Escape closes the panel and returns focus; the layer stays on.
    page.keyboard.press("Escape")
    playwright.expect(page.locator("#map-layers-panel")).to_be_hidden()
    playwright.expect(trigger).to_be_focused()
    pins = page.locator(PIN[county])
    assert pins.count() == 1

    # The pin is drawn in the theme's colors and reachable by Tab. It may sit outside the
    # selected area's view (Doral at phone width), so position is not checked.
    colors = pins.first.evaluate("""el => {
      const s = getComputedStyle(el.querySelector('span'));
      return [s.backgroundColor, s.borderTopColor, el.getBoundingClientRect().width > 0];
    }""")
    assert colors[0] == "rgb(184, 67, 11)" and colors[2]
    assert colors[1] == ("rgb(25, 25, 25)" if page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches") else "rgb(255, 255, 255)")
    assert pins.first.get_attribute("tabindex") == "0"
    pins.first.focus()
    page.keyboard.press("Enter")
    playwright.expect(page.locator(".leaflet-popup-content .street-report-detail")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert_layers_only_load_boards(page)


# M6.6.5: the closure line in popups and the list, links-only by default and matched with fixtures.
@pytest.mark.parametrize("page", [(1280, "light"), (360, "dark")], indirect=True)
def test_closure_line_links_only_then_matched_then_down(page, monkeypatch, archive):
    from fakes.closure_notices import closure_notices

    choose_force(page, "land")
    playwright.expect(page.locator("#street-report-list")).to_contain_text("Closure status unknown")
    list_links = page.locator("#street-report-list a.street-closure-link[href='https://www.fl511.com/']")
    assert list_links.count() >= 1
    page.locator(PIN["miami-dade"]).focus()
    page.keyboard.press("Enter")
    popup = page.locator(".leaflet-popup-content .street-report-detail").last  # A closed popup may still be fading out.
    playwright.expect(popup).to_contain_text("Closure status unknown")
    playwright.expect(popup.locator("a[href='https://www.miamidade.gov/global/transportation/road-closures.page']")).to_have_count(1)
    page.keyboard.press("Escape")

    # With an approved source (fixtures), the pinned report shows each official notice, attributed.
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(app, "ROAD_CLOSURES", app.RoadClosureFeed(lambda: closure_notices(now)))
    refetch_street(page)
    page.wait_for_function("() => !document.querySelector('#street-report-list').textContent.match(/Checking official/)")
    page.keyboard.press("Escape")
    playwright.expect(page.locator(".leaflet-popup")).to_have_count(0)
    page.locator(PIN["miami-dade"]).focus()
    page.keyboard.press("Enter")
    playwright.expect(popup).to_contain_text("Test transportation agency reports Biscayne Blvd closed in both directions")
    playwright.expect(popup).to_contain_text("2 of 3 lanes on Biscayne Blvd closed southbound")
    playwright.expect(popup).to_contain_text("separate from the NWS report above")
    playwright.expect(popup).not_to_contain_text("Closure status unknown")
    assert popup.locator("a[href^='https://example.test']").count() == 0
    page.keyboard.press("Escape")

    # A closure outage changes only the closure line; the reports stay.
    def down():
        raise TimeoutError("closure source down")

    monkeypatch.setattr(app, "ROAD_CLOSURES", app.RoadClosureFeed(down))
    refetch_street(page)
    playwright.expect(page.locator("#street-report-list")).to_contain_text("Official closure check unavailable")
    playwright.expect(page.locator("#street-status")).to_contain_text("on the map")
    playwright.expect(page.locator(".street-report-pin")).to_have_count(2)


# M6.6.6: each county in each language, matched by keyboard, then a closure-source outage.
@pytest.mark.parametrize(("page", "county", "lang", "road", "full", "partial", "down"), [
    ((1280, "dark"), "broward", "es", "Dixie Hwy",
     "Test transportation agency informa Dixie Hwy cerrada en ambos sentidos",
     "2 de 3 carriles cerrados en Dixie Hwy en sentido sur",
     "La consulta oficial de cierres no está disponible"),
    ((360, "light"), "broward", "en", "Dixie Hwy",
     "Test transportation agency reports Dixie Hwy closed in both directions",
     "2 of 3 lanes on Dixie Hwy closed southbound", "Official closure check unavailable"),
    ((1280, "light"), "miami-dade", "es", "Biscayne Blvd",
     "Test transportation agency informa Biscayne Blvd cerrada en ambos sentidos",
     "2 de 3 carriles cerrados en Biscayne Blvd en sentido sur",
     "La consulta oficial de cierres no está disponible"),
], indirect=["page"])
def test_closure_line_by_county_and_language(page, monkeypatch, archive, web_clients, county, lang, road, full, partial, down):
    from fakes.closure_notices import closure_notices

    now = datetime.now(timezone.utc)
    monkeypatch.setattr(app, "ROAD_CLOSURES", app.RoadClosureFeed(lambda: closure_notices(now)))
    if lang == "es":
        page.locator('[data-lang="es"]').click()
    choose_force(page, "land")
    pin = page.locator(PIN[county])
    pin.wait_for()
    page.wait_for_function("() => !document.querySelector('#street-report-list').textContent.match(/Checking official|Consultando cierres/)")
    page.keyboard.press("Escape")
    pin.focus()
    page.keyboard.press("Enter")
    popup = page.locator(".leaflet-popup-content .street-report-detail").last  # A closed popup may still be fading out.
    playwright.expect(popup).to_contain_text(full)
    playwright.expect(popup).to_contain_text(partial)
    # Expired, undated and other-county notices never appear, and no notice reads as "open".
    assert popup.inner_text().count("Test transportation agency") == 3  # Both directions, northbound, southbound lanes.
    assert "open" not in popup.inner_text().lower().replace("opener", "")
    page.keyboard.press("Escape")
    playwright.expect(page.locator(".leaflet-popup")).to_have_count(0)
    playwright.expect(pin).to_be_focused()

    def failing():
        raise TimeoutError("closure source down")

    monkeypatch.setattr(app, "ROAD_CLOSURES", app.RoadClosureFeed(failing))
    refetch_street(page)
    playwright.expect(page.locator("#street-report-list")).to_contain_text(down)
    playwright.expect(page.locator(".street-report-pin")).to_have_count(2)
    page.keyboard.press("Escape")
    pin.focus()
    page.keyboard.press("Enter")
    playwright.expect(popup).to_contain_text(down)
    playwright.expect(popup).not_to_contain_text(road + " closed")
    assert_layers_only_load_boards(page)

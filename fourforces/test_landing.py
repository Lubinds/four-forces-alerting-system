"""Redesign step 4: area-first landing. Start lists places; one tap shows one line per element from free feeds."""

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

import app
from test_ui_baseline import MEASURE, chrome  # noqa: F401 (chrome is a fixture)

playwright = pytest.importorskip("playwright.sync_api", reason="Landing tests use the optional browser group")
expect = playwright.expect
FOLD = 812  # A 360 × 812 phone's first screen.


def alerts(monkeypatch, *events):
    """Serve active NWS alerts for both counties, as the free feed would."""
    from brief import flood_snapshot
    now = datetime.now(timezone.utc)

    def alert(number, event):
        url = f"https://api.weather.gov/alerts/urn:oid:landing.{number}"
        return {"type": "Feature", "id": url, "geometry": None, "properties": {
            "@id": url, "id": f"urn:oid:landing.{number}", "status": "Actual", "messageType": "Alert",
            "event": event, "areaDesc": "Miami-Dade", "headline": event,
            "sent": now.isoformat(), "expires": (now + timedelta(hours=3)).isoformat()}}

    feed = app.FloodWarningFeed(lambda: flood_snapshot([alert(n, e) for n, e in enumerate(events)], app.CITY["topics"], now=now))
    monkeypatch.setattr(app, "FLOOD_WARNINGS", feed)
    monkeypatch.setattr(app, "BROWARD_WARNINGS", feed)


@pytest.fixture
def phone(chrome, server):
    """A fresh 360 × 812 phone (its own storage), with every outside request blocked."""
    context = chrome.new_context(viewport={"width": 360, "height": FOLD}, color_scheme="dark")
    tab = context.new_page()
    tab.set_default_timeout(8000)
    errors, searches = [], []
    tab.on("pageerror", lambda error: errors.append(str(error)))
    tab.on("request", lambda req: searches.append(req.url) if "/api/brief?" in req.url or "/api/board?" in req.url else None)
    tab.route("**/*", lambda route: route.continue_() if route.request.url.startswith(server + "/") else route.abort())
    tab.searches = searches
    yield tab
    context.close()
    assert not errors


def open_page(tab, server, query="?lang=es"):
    tab.goto(server + "/" + query)
    tab.wait_for_function("() => !document.querySelector('#force').disabled")


def test_one_tap_shows_all_four_elements_on_the_first_phone_screen(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch, "Tropical Storm Warning", "Flood Watch")
    tavily, claude = web_clients
    open_page(phone, server)
    start = phone.locator("#start-view")
    expect(start).to_be_visible()
    expect(phone.locator("#official-alerts")).to_contain_text("Tropical Storm Warning · Miami-Dade · hasta")
    assert phone.locator("#area-view").is_hidden()

    phone.locator('#place-list button[data-area="doral"]').click()  # The only tap.
    lines = phone.locator("#element-lines .element-line")
    expect(lines).to_have_count(4)
    expect(phone.locator("#area-name")).to_have_text("Doral · Miami-Dade")
    assert [lines.nth(i).get_attribute("data-state") for i in range(4)] == ["reported", "reported", "none", "unchecked"]
    expect(lines.nth(0)).to_contain_text("Tropical Storm Warning · hasta")
    expect(lines.nth(1)).to_contain_text("Flood Watch")
    expect(lines.nth(2)).to_contain_text("no prueba que no haya riesgo")
    expect(lines.nth(3)).to_contain_text("sin fuente automática")
    # Every line is in words, not color alone, and the whole summary is on the first screen.
    for i in range(4):
        expect(lines.nth(i).locator(".head .sr-only")).not_to_be_empty()
    expect(lines.nth(1).locator("button")).to_have_accessible_name("Buscar en agencias y noticias: Agua")
    assert lines.nth(3).bounding_box()["y"] + lines.nth(3).bounding_box()["height"] <= FOLD
    measured = phone.evaluate(MEASURE)
    assert not measured["sideways"] and measured["lowContrastItems"] == []
    # Free feeds only: no brief, no board, no Tavily or Claude call.
    assert phone.searches == [] and not tavily.calls and not claude.calls
    assert phone.evaluate("location.search").startswith("?county=miami-dade&area=doral")


def test_the_area_is_remembered_and_change_forgets_it(phone, server):
    open_page(phone, server)
    phone.locator("#place-search").fill("fort l")
    expect(phone.locator("#place-list button[data-area]")).to_have_count(1)
    phone.locator("#place-list button[data-area]").click()
    expect(phone.locator("#area-name")).to_have_text("Fort Lauderdale · Broward")
    expect(phone.locator("#map-scope")).to_contain_text("Broward")

    open_page(phone, server)  # A plain return visit: zero taps.
    expect(phone.locator("#area-view[data-loaded='broward']")).to_be_visible()
    expect(phone.locator("#area-name")).to_have_text("Fort Lauderdale · Broward")

    open_page(phone, server, "?lang=en&area=doral&county=miami-dade")  # A shared link wins over the memory.
    expect(phone.locator("#area-name")).to_have_text("Doral · Miami-Dade")

    phone.locator("#change-area").click()
    expect(phone.locator("#start-view")).to_be_visible()
    expect(phone.locator("#place-search")).to_be_focused()
    open_page(phone, server, "?lang=en")
    expect(phone.locator("#start-view")).to_be_visible()


def test_no_place_matches_says_so(phone, server):
    open_page(phone, server, "?lang=en")
    phone.locator("#place-search").fill("Atlantis")
    expect(phone.locator("#place-list")).to_have_text("No place matches “Atlantis”.")


def test_search_button_runs_only_that_elements_board(phone, server, web_clients):
    tavily, _ = web_clients
    open_page(phone, server, "?lang=en&area=doral&county=miami-dade")
    phone.locator("#area-view[data-loaded]").wait_for()
    phone.locator('#element-lines button[data-force="water"]').click()
    phone.wait_for_function("() => document.querySelector('#result').textContent.trim().length > 0")
    boards = [parse_qs(urlsplit(url).query) for url in phone.searches]
    assert [(q["force"][0], q["area"][0]) for q in boards] == [("water", "doral")]
    assert all("/api/board?" in url for url in phone.searches) and tavily.calls


def test_a_failed_feed_reads_as_failed_never_as_nothing(phone, server, monkeypatch):
    class Down:
        def get(self):
            raise RuntimeError("NWS down")

    monkeypatch.setattr(app, "FLOOD_WARNINGS", Down())
    open_page(phone, server, "?lang=en&area=doral&county=miami-dade")
    lines = phone.locator("#element-lines .element-line")
    expect(lines).to_have_count(4)
    expect(lines.first).to_have_attribute("data-state", "failed")
    expect(lines.first).to_contain_text(re.compile("status unknown"))


def test_a_late_feed_from_the_other_county_keeps_the_search_buttons(phone, server, web_clients, monkeypatch):
    """Broward's alerts arriving after Doral's lines must not replace the buttons under a tap (a CI flake, a real lost tap)."""
    from threading import Event
    alerts(monkeypatch)
    release, broward = Event(), app.BROWARD_WARNINGS

    class Late:
        def get(self, *args, **kwargs):
            release.wait(10)
            return broward.get(*args, **kwargs)

    monkeypatch.setattr(app, "BROWARD_WARNINGS", Late())
    try:
        open_page(phone, server, "?lang=en")  # Start asks for both counties' alerts.
        phone.locator('#place-list button[data-area="doral"]').click()
        phone.locator('#element-lines button[data-force="water"]').wait_for()
        phone.evaluate("""() => { window.waterButton = document.querySelector('#element-lines button[data-force="water"]'); }""")
        with phone.expect_response(lambda response: "/api/flood-warnings?county=broward" in response.url):
            release.set()
        phone.wait_for_timeout(300)  # Let the page render what arrived.
        assert phone.evaluate("() => window.waterButton.isConnected")
    finally:
        release.set()


@pytest.mark.parametrize(("slow", "ready", "waiting"), [
    ("STORM_REPORTS", ["air", "water", "fire"], ["land"]),
    ("FLOOD_WARNINGS", ["land"], ["air", "water", "fire"]),
])
def test_a_slow_feed_holds_back_only_its_own_lines(phone, server, monkeypatch, slow, ready, waiting):
    from threading import Event
    alerts(monkeypatch, "Tropical Storm Warning")
    release, feed = Event(), getattr(app, slow)

    class Slow:
        def get(self):
            release.wait(20)
            return feed.get()

    monkeypatch.setattr(app, slow, Slow())
    line = lambda force: phone.locator(f'#element-lines li[data-force="{force}"]')
    try:
        open_page(phone, server, "?lang=en&area=doral&county=miami-dade")
        for force in ready:
            expect(line(force)).not_to_have_attribute("data-state", "loading")
        for force in waiting:
            expect(line(force)).to_have_attribute("data-state", "loading")
            expect(line(force)).to_contain_text("Checking official feeds…")
            expect(line(force).locator("button")).to_be_enabled()  # A search need not wait for the free feed.
        button = line(waiting[0]).locator("button")
        button.focus()
        handle = button.element_handle()
        release.set()
        phone.locator("#area-view[data-loaded]").wait_for()
        for force in waiting:
            expect(line(force)).not_to_have_attribute("data-state", "loading")
        # The line filled in around its button: same element, and keyboard focus stayed on it.
        assert handle.evaluate("el => el.isConnected && el === document.activeElement")
    finally:
        release.set()


def test_a_high_tide_near_the_place_raises_water_on_one_phone_screen(phone, server, monkeypatch, no_live_tide_gauges):
    alerts(monkeypatch)
    no_live_tide_gauges["HLIF1"] = "minor"
    open_page(phone, server, "?lang=es&area=bal_harbour&county=miami-dade")
    phone.locator("#area-view[data-loaded]").wait_for()
    water = phone.locator('#element-lines li[data-force="water"]')
    expect(water).to_have_attribute("data-state", "reported")
    expect(water).to_contain_text("Marea en nivel de inundación menor · Haulover, a 1 km")
    expect(phone.locator('#element-lines li[data-force="fire"]')).to_have_attribute("data-state", "none")
    last = phone.locator("#element-lines .element-line").last.bounding_box()
    assert last["y"] + last["height"] <= FOLD
    measured = phone.evaluate(MEASURE)
    assert not measured["sideways"] and measured["lowContrastItems"] == []


def test_a_low_tide_fits_one_phone_screen_and_far_places_do_not_mention_it(phone, server, monkeypatch):
    alerts(monkeypatch)
    open_page(phone, server, "?lang=es&area=bal_harbour&county=miami-dade")
    phone.locator("#area-view[data-loaded]").wait_for()
    water = phone.locator('#element-lines li[data-force="water"]')
    expect(water).to_contain_text("marea por debajo del nivel de inundación en Haulover, a 1 km")
    expect(water).to_contain_text("no prueba que no haya riesgo")
    last = phone.locator("#element-lines .element-line").last.bounding_box()
    assert last["y"] + last["height"] <= FOLD
    open_page(phone, server, "?lang=es&area=doral&county=miami-dade")
    phone.locator("#area-view[data-loaded]").wait_for()
    expect(water).not_to_contain_text("marea")


def test_satellite_heat_from_across_the_county_line_raises_fire(phone, server, monkeypatch):
    """Golden Beach is in Miami-Dade; the detection 2 km north is in Broward."""
    from fakes.firms import boundaries, csv_text, rows
    alerts(monkeypatch)

    def fetch(product, key):
        [row, _] = rows(product, datetime.now(timezone.utc))
        return csv_text([{**row, "latitude": "25.985", "longitude": "-80.122"}])

    monkeypatch.setattr(app, "FIRMS", app.FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "test-only-key"))
    open_page(phone, server, "?lang=en&area=golden_beach&county=miami-dade")
    phone.locator("#area-view[data-loaded]").wait_for()
    fire = phone.locator('#element-lines li[data-force="fire"]')
    expect(fire).to_have_attribute("data-state", "reported")
    expect(fire).to_contain_text("Satellite heat detection 2 km away")
    expect(fire).to_contain_text("not a confirmed fire")


def test_slow_readings_do_not_hold_back_the_alerts(phone, server, monkeypatch):
    from threading import Event
    alerts(monkeypatch, "Flood Watch")
    release, tides = Event(), app.TIDE_GAUGES

    class Slow:
        def get(self):
            release.wait(20)
            return tides.get()

    monkeypatch.setattr(app, "TIDE_GAUGES", Slow())
    try:
        open_page(phone, server, "?lang=en&area=bal_harbour&county=miami-dade")
        expect(phone.locator('#element-lines li[data-force="water"]')).to_contain_text("Flood Watch")
        assert phone.locator("#area-view[data-loaded]").count() == 0
    finally:
        release.set()
    phone.locator("#area-view[data-loaded]").wait_for()

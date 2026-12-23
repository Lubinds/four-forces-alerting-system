"""Redesign step 5: the Topic view. The answer comes first, under a bar naming the place and element."""

from threading import Event

import pytest

import app
from test_landing import alerts, open_page, phone  # noqa: F401 (phone is a fixture)
from test_ui_baseline import chrome  # noqa: F401 (chrome is a fixture)

playwright = pytest.importorskip("playwright.sync_api", reason="Topic view tests use the optional browser group")
expect = playwright.expect


def search_water(tab):
    tab.locator('#place-list button[data-area="doral"]').click()
    tab.locator('#element-lines button[data-force="water"]').click()


def test_topic_bar_names_the_place_and_chips_narrow_without_a_new_search(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    tavily, claude = web_clients
    open_page(phone, server, "?lang=en")
    expect(phone.locator("#go")).to_be_hidden()  # D5: no Get brief outside the demo.
    search_water(phone)
    expect(phone.locator("#result .card").first).to_be_visible()
    expect(phone.locator("#topic-title")).to_have_text("Doral · Water")
    chips = phone.locator("#topic-chips button")
    expect(chips.first).to_have_text("All Water")
    expect(chips.first).to_have_attribute("aria-pressed", "true")
    searches = (len(tavily.calls), len(claude.calls), len(phone.searches))

    flooding = phone.locator('#topic-chips button[data-topic="rain_flooding"]')
    flooding.click()
    expect(flooding).to_have_attribute("aria-pressed", "true")
    expect(chips.first).to_have_attribute("aria-pressed", "false")
    # One topic shows its full section, without the summary cards above it.
    expect(phone.locator("#result section.topic:not([hidden])")).to_have_count(1)
    expect(phone.locator("#result .grid")).to_be_hidden()
    finding = phone.locator("#result section.topic:not([hidden]) .finding").first
    expect(finding).to_be_in_viewport()
    assert (len(tavily.calls), len(claude.calls), len(phone.searches)) == searches  # Narrowed locally.

    chips.first.click()  # Back to the whole element, still with no new search.
    expect(phone.locator("#result .grid")).to_be_visible()
    assert (len(tavily.calls), len(claude.calls), len(phone.searches)) == searches


def test_search_steps_fold_into_how_we_searched(phone, server, web_clients, monkeypatch):
    """A shared one-topic brief shows its steps while it runs, then folds them under the answer's heading."""
    alerts(monkeypatch)
    open_page(phone, server, "?lang=es&county=miami-dade&area=doral&force=water&topic=rain_flooding&run=brief")
    expect(phone.locator("#result .finding").first).to_be_visible()
    expect(phone.locator("#topic-title")).to_have_text("Doral · Agua")
    toggle = phone.locator("#progress-toggle")
    expect(toggle).to_have_text("Cómo buscamos")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(phone.locator("#progress-detail")).to_be_hidden()
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    expect(phone.locator("#progress-detail")).to_be_visible()


def test_placeholder_holds_the_answer_place_while_searching(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    blocked, release = Event(), Event()
    run_board = app.Handler.run_board

    def slow(handler, query, emit):
        blocked.set()
        assert release.wait(10)
        return run_board(handler, query, emit)

    monkeypatch.setattr(app.Handler, "run_board", slow)
    open_page(phone, server, "?lang=en")
    try:
        # Click directly: search_water waits for a result, and this one is held back on purpose.
        phone.locator('#place-list button[data-area="doral"]').click()
        phone.locator('#element-lines button[data-force="water"]').click()
        assert blocked.wait(15)
        expect(phone.locator("#result .placeholder")).to_be_visible()
        expect(phone.locator("#result .placeholder")).to_have_attribute("aria-hidden", "true")
        expect(phone.locator("#progress-detail")).to_be_visible()  # Steps show while the search runs.
        map_top = phone.locator(".map-panel").evaluate("el => el.getBoundingClientRect().top + scrollY")
        release.set()
        expect(phone.locator("#result .card").first).to_be_visible()
        expect(phone.locator("#result .placeholder")).to_have_count(0)
        # The answer replaced the placeholder; the map below moved down, never up past the answer.
        assert phone.locator(".map-panel").evaluate("el => el.getBoundingClientRect().top + scrollY") >= map_top
    finally:
        release.set()


@pytest.mark.parametrize(("setup", "status"), [
    (lambda tavily: setattr(tavily, "results", []), "No matching notice"),
    (lambda tavily: setattr(tavily, "error", RuntimeError("Search outage")), "Search unavailable"),
])
def test_no_match_and_failed_search_say_status_unknown(phone, server, web_clients, monkeypatch, setup, status):
    alerts(monkeypatch)
    setup(web_clients[0])
    open_page(phone, server, "?lang=en")
    search_water(phone)
    expect(phone.locator("#result .card").first).to_contain_text(status)
    expect(phone.locator("#result")).to_contain_text("status is unknown")  # Never read as "all clear".
    expect(phone.locator("#topic-title")).to_have_text("Doral · Water")


def test_desktop_keeps_the_map_beside_the_answer(chrome, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    context = chrome.new_context(viewport={"width": 1280, "height": 850})
    tab = context.new_page()
    tab.set_default_timeout(8000)
    tab.route("**/*", lambda route: route.continue_() if route.request.url.startswith(server + "/") else route.abort())
    try:
        open_page(tab, server, "?lang=en")
        search_water(tab)
        expect(tab.locator("#result .card").first).to_be_visible()
        answer = tab.locator("#result").bounding_box()
        map_box = tab.locator(".map-panel .map").bounding_box()
        assert map_box["x"] >= answer["x"] + answer["width"]  # Side by side, not stacked.
        tab.mouse.wheel(0, 1500)
        tab.wait_for_timeout(500)
        assert 0 <= tab.locator(".map-panel .map").bounding_box()["y"] < 850  # Sticky: still in view.
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
        # The legend and lists under the map scroll on their own; pressing on the map never moves it mid-click.
        tab.locator(".map-extras").evaluate("el => { el.querySelector('#fema-legend').hidden = false; el.scrollTop = 400; }")
        before = tab.locator(".map-panel .map").bounding_box()
        tab.mouse.move(before["x"] + before["width"] / 2, before["y"] + before["height"] / 2)
        tab.mouse.down()
        tab.wait_for_timeout(100)
        assert tab.locator(".map-panel .map").bounding_box()["y"] == before["y"]
        tab.mouse.up()
    finally:
        context.close()

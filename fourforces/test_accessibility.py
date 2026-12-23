"""Redesign step 7: keyboard and screen-reader use of the area summary and Topic view."""

import pytest

from test_landing import alerts, open_page, phone  # noqa: F401 (phone is a fixture)
from test_ui_baseline import MEASURE, chrome, search_water  # noqa: F401 (chrome is a fixture)

playwright = pytest.importorskip("playwright.sync_api", reason="Accessibility tests use the optional browser group")
expect = playwright.expect


def focused(tab):
    return tab.evaluate("() => { const e = document.activeElement; return e.id || e.dataset.force || e.dataset.topic || e.tagName; }")


def test_keyboard_only_place_search_and_answer(phone, server, web_clients, monkeypatch):
    """Type a place, press Enter, tab to Water's search, press Enter: focus lands on the answer's heading."""
    alerts(monkeypatch)
    open_page(phone, server, "?lang=en")
    expect(phone.get_by_role("heading", level=1)).to_have_text("💨💧🔥⛰️ FourForces Watch")
    search = phone.locator("#place-search")
    search.focus()
    phone.keyboard.type("dor")
    expect(phone.locator("#place-count")).to_have_text("1 place(s). Enter opens the first.")
    phone.keyboard.press("Enter")
    expect(phone.locator("#area-name")).to_be_focused()
    expect(phone.locator("#area-view")).to_have_attribute("data-loaded", "miami-dade")

    for _ in range(6):  # Change, then Air, Water… each line's Search sources button.
        phone.keyboard.press("Tab")
        if focused(phone) == "water":
            break
    assert focused(phone) == "water"
    phone.keyboard.press("Enter")
    title = phone.locator("#topic-title")
    expect(title).to_be_focused()
    expect(title).to_have_text("Doral · Water")
    expect(phone.locator("#search-status")).to_have_text("Doral · Water: results ready.")
    assert phone.locator("#result").get_attribute("aria-live") is None  # The answer is never read out whole.

    phone.keyboard.press("Tab")  # The chips come next; pressing one keeps focus on it.
    phone.keyboard.press("Tab")
    chip = phone.evaluate("document.activeElement.dataset.topic")
    phone.keyboard.press("Enter")
    expect(phone.locator(f'#topic-chips button[data-topic="{chip}"]')).to_be_focused()
    expect(phone.locator(f'#topic-chips button[data-topic="{chip}"]')).to_have_attribute("aria-pressed", "true")


def test_no_match_is_announced(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    open_page(phone, server, "?lang=es")
    phone.locator("#place-search").fill("zzz")
    expect(phone.locator("#place-count")).to_have_text("Ningún lugar coincide con «zzz».")
    phone.locator("#place-search").press("Enter")
    expect(phone.locator("#start-view")).to_be_visible()  # Enter with no match does nothing.


def test_failed_search_is_announced(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    import app

    def broken(handler, query, emit):
        raise RuntimeError("Board test outage")

    monkeypatch.setattr(app.Handler, "run_board", broken)
    open_page(phone, server, "?lang=en")
    phone.locator('#place-list button[data-area="doral"]').click()
    phone.locator('#element-lines button[data-force="water"]').click()
    expect(phone.locator("#search-status")).to_contain_text("Board test outage")


def test_map_dots_show_focus(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    open_page(phone, server, "?lang=en")
    dot = phone.locator('.leaflet-overlay-pane [aria-label="Doral"]')
    dot.focus()
    phone.keyboard.press("Shift+Tab")
    phone.keyboard.press("Tab")  # Keyboard focus, so :focus-visible applies.
    # Map dots already drew a 4 px ring in the link color when focused; this keeps it that way.
    assert phone.evaluate("() => parseFloat(getComputedStyle(document.activeElement).strokeWidth)") >= 4


def test_answer_links_are_at_least_24px(phone, server, web_clients, monkeypatch):
    alerts(monkeypatch)
    open_page(phone, server, "?lang=en")
    search_water(phone)
    expect(phone.locator("#result .card").first).to_be_visible()
    small = phone.evaluate("""() => [...document.querySelectorAll('#result a[href]')]
        .filter((a) => a.offsetParent && !a.closest('p, .meta, blockquote, .quote'))
        .map((a) => [a.textContent.trim().slice(0, 30), Math.round(a.getBoundingClientRect().height)])
        .filter(([, h]) => h < 24)""")
    assert small == []


def test_reflows_at_320px_without_sideways_scrolling(chrome, server, web_clients, monkeypatch):
    """400% zoom on a 1280 px screen is a 320 px wide page (WCAG 1.4.10)."""
    alerts(monkeypatch, "Flood Watch")
    context = chrome.new_context(viewport={"width": 320, "height": 640})
    tab = context.new_page()
    tab.set_default_timeout(8000)
    tab.route("**/*", lambda route: route.continue_() if route.request.url.startswith(server + "/") else route.abort())
    try:
        open_page(tab, server, "?lang=es")
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
        tab.locator('#place-list button[data-area="doral"]').click()
        tab.locator('#element-lines button[data-force="water"]').click()
        expect(tab.locator("#result .card").first).to_be_visible()
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
    finally:
        context.close()

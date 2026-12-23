"""Front-end baseline for the redesign: screenshots and measurements of the current interface.

Skipped unless FF_BASELINE_DIR is set. Everything stays offline, using the browser tests' fakes:
  FF_BASELINE_DIR=docs/redesign/baseline uv run --locked --group browser pytest -q fourforces/test_ui_baseline.py
Run again after the redesign, pointing FF_BASELINE_DIR at another folder to compare.
"""

import json
import os
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api", reason="Baseline uses the optional browser group")
OUT = os.environ.get("FF_BASELINE_DIR")
pytestmark = pytest.mark.skipif(not OUT, reason="Set FF_BASELINE_DIR to capture the UI baseline")

SIZES = {360: 812, 768: 1024, 1280: 850}
VIEWS = [(w, lang, scheme) for w in SIZES for lang in ("en", "es") for scheme in ("light", "dark")]

# Visible text against its first opaque background, WCAG ratio; tap targets with their size.
MEASURE = r"""() => {
  const visible = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== "hidden" && s.display !== "none" && !el.closest("[hidden]"); };
  const rgba = (c) => { const m = (c.match(/[\d.]+/g) || [0, 0, 0, 0]).map(Number); const v = m.concat(m.length < 4 ? [1] : []).slice(0, 4);
    return c.startsWith("color(srgb") ? [v[0] * 255, v[1] * 255, v[2] * 255, v[3]] : v; };  // color-mix() computes to color(srgb 0-1)
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const background = (el) => { for (let n = el; n; n = n.parentElement) { const c = rgba(getComputedStyle(n).backgroundColor);
      if (c[3] > 0.5) return c; } return [255, 255, 255, 1]; };
  const name = (el) => (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.trim().split(/\s+/)[0] : ""));
  let low = []; let worst = null;
  for (const el of document.querySelectorAll("body *")) {
    if (el.closest(".leaflet-tile-pane") || !visible(el)) continue;
    const own = [...el.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join(" ").trim();
    if (!own) continue;
    const s = getComputedStyle(el); const fg = rgba(s.color); const bg = background(el);
    const mix = fg.slice(0, 3).map((v, i) => v * fg[3] + bg[i] * (1 - fg[3]));
    const [a, b] = [lum(mix), lum(bg)].sort((x, y) => y - x); const ratio = (a + 0.05) / (b + 0.05);
    const size = parseFloat(s.fontSize); const large = size >= 24 || (size >= 18.66 && Number(s.fontWeight) >= 700);
    const item = { el: name(el), text: own.slice(0, 40), ratio: Math.round(ratio * 100) / 100, size };
    if (ratio < (large ? 3 : 4.5)) low.push(item);
    if (!worst || ratio < worst.ratio) worst = item;
  }
  const targets = [...document.querySelectorAll("button, a[href], input:not([type=hidden]), select, summary, [role=button], .leaflet-marker-icon, path.leaflet-interactive")]
    .filter(visible).map((el) => { const r = el.getBoundingClientRect();
      return { el: name(el), text: (el.getAttribute("aria-label") || el.textContent || "").trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) }; });
  const small = (n) => targets.filter((t) => Math.min(t.w, t.h) < n);
  const smallest = targets.slice().sort((x, y) => Math.min(x.w, x.h) - Math.min(y.w, y.h))[0] || null;
  return { sideways: document.documentElement.scrollWidth > innerWidth, pageWidth: document.documentElement.scrollWidth,
    pageHeight: document.documentElement.scrollHeight, worstContrast: worst, lowContrast: low.length, lowContrastItems: low.slice(0, 12),
    targets: targets.length, under24: small(24).length, under44: small(44).length, smallestTarget: smallest,
    under44Items: small(44).slice(0, 15) };
}"""


@pytest.fixture(scope="module")
def chrome():
    with playwright.sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome")
        yield browser
        browser.close()


def open_tab(chrome, server, width, scheme, query):
    tab = chrome.new_page(viewport={"width": width, "height": SIZES[width]}, color_scheme=scheme)
    tab.set_default_timeout(8000)
    tab.route("**/*", lambda route: route.continue_() if route.request.url.startswith(server + "/") else route.abort())
    tab.goto(f"{server}/{query}")
    tab.wait_for_function("() => !document.querySelector('#force').disabled")
    return tab


def settle(tab):
    tab.wait_for_function("() => !document.querySelector('#force').disabled")
    tab.wait_for_timeout(300)


@pytest.mark.parametrize(("width", "lang", "scheme"), VIEWS)
def test_capture_view(chrome, server, width, lang, scheme):
    """First open, then the brief for one area: screenshot and measure both."""
    out = Path(OUT)
    out.mkdir(parents=True, exist_ok=True)
    tab = open_tab(chrome, server, width, scheme, f"?lang={lang}")
    stem = f"{width}-{lang}-{scheme}"
    try:
        first = tab.evaluate(MEASURE)
        tab.screenshot(path=out / f"{stem}-open.png", full_page=True)
        tab.locator('.leaflet-overlay-pane [aria-label="Doral"]').press("Enter")
        tab.locator("#go").click()
        tab.locator("#result :is(article, .card, section, li)").first.wait_for()
        settle(tab)
        brief = tab.evaluate(MEASURE)
        tab.screenshot(path=out / f"{stem}-brief.png", full_page=True)
    finally:
        tab.close()
    (out / f"{stem}.json").write_text(json.dumps({"open": first, "brief": brief}, indent=1, ensure_ascii=False))


def tap(path, locator, label):
    """Tap like a resident and note it; len(path) is the tap count."""
    locator.click()
    path.append(label)


def tap_area(path, tab, name="Doral"):
    """Tap an area's map dot; where a neighbour covers it, zoom in first, as a resident must."""
    dot = tab.locator(f'.leaflet-overlay-pane [aria-label="{name}"]')
    for _ in range(6):
        try:
            dot.click(trial=True, timeout=800)
            break
        except playwright.Error:
            tap(path, tab.locator(".leaflet-control-zoom-in"), "Zoom in")
            tab.wait_for_timeout(400)
    tap(path, dot, f"{name} dot")


@pytest.mark.parametrize("width", [360, 1280])
def test_count_taps_for_top_tasks(chrome, server, width):
    """Taps for the three top tasks, the way a resident in Doral would do them today."""
    out = Path(OUT)
    out.mkdir(parents=True, exist_ok=True)
    tasks = {}

    # 1. "Is anything happening near me?": every element's board for my area.
    tab = open_tab(chrome, server, width, "light", "?lang=es")
    taps = []
    tap_area(taps, tab)
    for index, force in enumerate(["air", "water", "fire", "land"]):
        if tab.locator("#map-layers-panel").is_hidden():
            if tab.locator("#map-layers-preview").is_hidden():
                tap(taps, tab.locator("#map-layers-toggle"), "Layers")
            tap(taps, tab.locator("#map-layers-more"), "More")
        tap(taps, tab.locator("#layer-forces .force-tile").nth(index), f"{force} tile")
        tab.wait_for_function("() => !document.querySelector('#force').disabled")
    tab.locator("#result *").first.wait_for()
    tasks["near_me_all_four"] = {"taps": len(taps), "path": taps,
                                 "note": "One element's board at a time; no single summary of all four."}
    tab.close()

    # 1b. The quickest answer of any kind: one brief for my area.
    tab = open_tab(chrome, server, width, "light", "?lang=es")
    taps = []
    tap_area(taps, tab)
    tap(taps, tab.locator("#go"), "Go")
    tab.locator("#result a[href^='http']").first.wait_for()
    tasks["near_me_first_brief"] = {"taps": len(taps), "path": taps,
                                    "topic": tab.locator("#topic").input_value()}

    # 3. "Where do I check live?": the first source link in that brief.
    link = tab.locator("#result a[href^='http']").first
    box = link.bounding_box()
    tasks["check_live"] = {"taps": len(taps) + 1, "path": taps + ["first source link"],
                           "linkTop": round(box["y"]), "viewport": SIZES[width],
                           "belowFold": box["y"] > SIZES[width]}
    tab.close()

    # 2. "What about flooding?": one topic for my area.
    tab = open_tab(chrome, server, width, "light", "?lang=es")
    taps = []
    tap_area(taps, tab)
    if tab.locator("#map-layers-preview").is_hidden():
        tap(taps, tab.locator("#map-layers-toggle"), "Layers")
    tap(taps, tab.locator("#map-layers-more"), "More")
    tap(taps, tab.locator('#layer-forces .force-row[data-force="water"] [data-topic="rain_flooding"]'), "Flooding chip")
    tab.wait_for_function("() => !document.querySelector('#force').disabled")
    tab.locator("#result *").first.wait_for()
    tasks["what_about_flooding"] = {"taps": len(taps), "path": taps}
    tab.close()

    (out / f"taps-{width}.json").write_text(json.dumps(tasks, indent=1, ensure_ascii=False))

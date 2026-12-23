"""Redesign step 3 guard: no text below WCAG AA contrast, in either theme, before or after a brief."""

import pytest

from test_ui_baseline import MEASURE, chrome, open_tab, settle  # noqa: F401 (chrome is a fixture)

playwright = pytest.importorskip("playwright.sync_api", reason="Contrast checks use the optional browser group")


@pytest.mark.parametrize(("width", "lang", "scheme"), [(360, "es", "dark"), (1280, "en", "light")])
def test_text_contrast_is_at_least_aa(chrome, server, width, lang, scheme):
    tab = open_tab(chrome, server, width, scheme, f"?lang={lang}")
    try:
        assert tab.evaluate(MEASURE)["lowContrastItems"] == []
        tab.locator('.leaflet-overlay-pane [aria-label="Doral"]').press("Enter")
        tab.locator("#go").click()
        tab.locator("#result a[href^='http']").first.wait_for()
        settle(tab)
        found = tab.evaluate(MEASURE)
        assert found["lowContrastItems"] == []
        assert found["worstContrast"]["ratio"] >= 4.5
    finally:
        tab.close()

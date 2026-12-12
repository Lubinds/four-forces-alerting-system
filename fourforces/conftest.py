"""Shared test setup: no test ever calls api.weather.gov. Tests that need alerts pass `nws_client=`."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import brief  # noqa: E402

REAL_FETCH_NWS = brief.fetch_nws_alerts


@pytest.fixture
def real_fetch_nws():
    """The real api.weather.gov fetcher (with urlopen patched by the test, so still offline)."""
    return REAL_FETCH_NWS


@pytest.fixture(autouse=True)
def no_live_nws(monkeypatch):
    calls = []

    def fake(scope, county):
        calls.append((scope.get("id"), county))
        return []

    monkeypatch.setattr(brief, "fetch_nws_alerts", fake)
    return calls

"""Shared test setup: no test ever calls a live feed. Tests that need alerts pass `nws_client=`."""

import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import app  # noqa: E402
import brief  # noqa: E402
from fakes import FakeClaude, FakeTavily  # noqa: E402
from fakes.fixtures import CASES, claude_output, tavily_results  # noqa: E402
from network_guard import NetworkGuard  # noqa: E402

REAL_FETCH_NWS = brief.fetch_nws_alerts
GUARD = NetworkGuard()
GUARD.install()


@pytest.fixture(autouse=True)
def no_live_network():
    """Fail any test that tries to leave this machine. First here, so it checks after every other fixture ends."""
    yield GUARD
    if attempts := GUARD.take():
        pytest.fail("Live network call blocked; add a fake in conftest.py:\n" + "\n".join(attempts), pytrace=False)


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
    monkeypatch.setattr(brief, "fetch_county_nws_features", lambda county: [])
    return calls


@pytest.fixture(autouse=True)
def no_live_storm_reports(monkeypatch):
    """The area summary reads street reports on every page; a slow live feed would hold all its lines back."""
    monkeypatch.setattr(app, "STORM_REPORTS", app.StormReportFeed(lambda: {"reports": [], "rejectedCount": 0}))


@pytest.fixture(autouse=True)
def no_live_fema_or_census(monkeypatch):
    """Flood zone, panel and county boundary lookups fail at once; tests that need them patch in their own."""
    from urllib.error import URLError
    import fema_zones
    import storm_report_locations

    def offline(*args, **kwargs):
        raise URLError("Tests never call live feeds")

    monkeypatch.setattr(fema_zones, "urlopen", offline)
    monkeypatch.setattr(storm_report_locations, "urlopen", offline)


@pytest.fixture(autouse=True)
def no_live_fema_overview(monkeypatch):
    """The default flood-risk overview is built from synthetic pages, synchronously and in memory."""
    from fakes.flood_risk import flood_risk_page

    overview = app.FloodRiskOverview(flood_risk_page, path=None, background=False)
    monkeypatch.setattr(app, "FLOOD_RISK", overview)
    return overview


@pytest.fixture(autouse=True)
def no_live_beach_sites(monkeypatch):
    """No test reads the Department of Health layer: every test gets the same two synthetic sites."""
    from fakes.beach_sites import beach_rows

    feed = app.BeachSiteFeed(beach_rows)
    monkeypatch.setattr(app, "BEACH_SITES", feed)
    return feed


@pytest.fixture
def web_clients():
    """Per-test providers with call counts shared by every request to the local server."""
    case = CASES["A1_storm_geography"]
    return FakeTavily(tavily_results(case)), FakeClaude(claude_output(case))


@pytest.fixture(autouse=True)
def no_live_noaa_water(monkeypatch):
    """Never fetch NOAA in CI; current timestamps keep synthetic readings deterministic."""
    from datetime import datetime, timezone
    from fakes.noaa_water import observation_response

    calls = []

    def fetch(station):
        calls.append(station)
        return observation_response(station, datetime.now(timezone.utc))

    feed = app.NoaaWaterFeed(fetch)
    monkeypatch.setattr(app, "NOAA_WATER", feed)
    return calls


@pytest.fixture(autouse=True)
def no_live_tide_gauges(monkeypatch):
    """Every gauge reads below flood stage, a few minutes ago; tests set others through the returned dict."""
    from datetime import datetime, timezone
    from fakes.tide_gauges import gauge_response

    levels = {}
    monkeypatch.setattr(app, "TIDE_GAUGES", app.TideGaugeFeed(lambda: gauge_response(datetime.now(timezone.utc), levels)))
    return levels


@pytest.fixture(autouse=True)
def no_live_noaa_tides(monkeypatch):
    from fakes.noaa_water import prediction_response

    calls = []

    def fetch(station, start, end):
        calls.append(station)
        return prediction_response(station, start, end)

    monkeypatch.setattr(app, "NOAA_TIDES", app.NoaaPredictionFeed(fetch))
    return calls


@pytest.fixture(autouse=True)
def no_live_usgs_water(monkeypatch):
    """No CI test reaches USGS; both county snapshots are synthetic."""
    from fakes.usgs_water import snapshot

    calls = []

    def fetch(county, now, metadata):
        calls.append(county)
        return snapshot(county, now, metadata)

    monkeypatch.setattr(app, "USGS_WATER", app.UsgsWaterFeed(fetch, authenticated=lambda: False))
    return calls


@pytest.fixture
def server(monkeypatch, web_clients):
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test-secret-value")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-secret-value")
    tavily, claude = web_clients
    real_brief = brief.brief

    def fake_brief(*args, **kwargs):
        kwargs.setdefault("tavily_client", tavily)
        kwargs.setdefault("claude_client", claude)
        return real_brief(*args, **kwargs)

    monkeypatch.setattr(app.ff, "brief", fake_brief)
    monkeypatch.setattr(app, "CACHE", None)
    monkeypatch.setattr(app, "FLOOD_WARNINGS", app.FloodWarningFeed(lambda: app.ff.fetch_county_flood_alerts(app.CITY)))
    monkeypatch.setattr(app, "BROWARD_WARNINGS", app.FloodWarningFeed(
        lambda: app.ff.fetch_county_flood_alerts(app.CITIES["broward"]),
    ))
    with ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_address[1]}"
        finally:
            httpd.shutdown()
            thread.join()


@pytest.fixture(autouse=True)
def no_live_firms(monkeypatch):
    """FIRMS and Census never leave CI; synthetic satellites cover both counties."""
    from datetime import datetime, timezone
    from fakes.firms import boundaries, response

    calls = []

    def fetch(product, key):
        calls.append(product)
        return response(product, datetime.now(timezone.utc))

    monkeypatch.setattr(app, "FIRMS", app.FirmsFeed(fetch, boundaries=boundaries, credential=lambda: "test-only-key"))
    return calls

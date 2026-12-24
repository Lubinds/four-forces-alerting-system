"""The guard behind "no test ever calls a live feed": outside addresses are refused and reported."""

import socket
from urllib.request import urlopen

import pytest

from network_guard import CHROME_ARGS


@pytest.mark.parametrize("url", ["https://api.weather.gov/alerts", "http://192.0.2.1/by-address"])
def test_outside_requests_are_refused_and_recorded(url, no_live_network):
    with pytest.raises(OSError, match="Tests must not reach"):
        urlopen(url, timeout=1)
    [attempt] = no_live_network.take()  # Taken here, or this test would fail for it.
    assert attempt.startswith(url.split("/")[2]) and "test_outside_requests" in attempt


def test_this_machine_stays_reachable(server, no_live_network):
    assert urlopen(f"{server}/api/config", timeout=5).status == 200
    with socket.socket() as sock:
        sock.connect((server.split("//")[1].split(":")[0], int(server.rsplit(":", 1)[1])))
    assert no_live_network.take() == []


def test_chrome_resolves_only_the_test_server(server):
    playwright = pytest.importorskip("playwright.sync_api", reason="Uses the optional browser group")
    with playwright.sync_playwright() as driver:
        browser = driver.chromium.launch(channel="chrome", args=CHROME_ARGS)
        tab = browser.new_page()
        assert tab.goto(f"{server}/api/config").status == 200
        with pytest.raises(playwright.Error, match="ERR_NAME_NOT_RESOLVED"):
            tab.goto("https://api.weather.gov/")
        browser.close()

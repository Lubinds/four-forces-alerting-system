"""Test support: keep the test process, and the Chrome it drives, on this machine."""

import ipaddress
import os
import socket

# Chrome is its own process, so it gets its own rule: only the test server's address resolves.
CHROME_ARGS = ["--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1 , EXCLUDE localhost"]


class NetworkGuard:
    """Refuse outside connections and remember them: the app turns a refusal into "unavailable",
    so without the record a test could reach for a live feed and still pass."""

    def __init__(self):
        self.attempts = []

    @staticmethod
    def is_local(host) -> bool:
        host = host.decode() if isinstance(host, bytes) else host
        if host in (None, "", "localhost"):
            return True
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return False
        return address.is_loopback or address.is_unspecified

    def check(self, host) -> None:
        if self.is_local(host):
            return
        host = host.decode() if isinstance(host, bytes) else host
        self.attempts.append((host, os.environ.get("PYTEST_CURRENT_TEST", "between tests")))
        raise socket.gaierror(f"Tests must not reach {host}: use a fake (see conftest.py)")

    def install(self) -> None:
        lookup, connect, connect_ex = socket.getaddrinfo, socket.socket.connect, socket.socket.connect_ex

        def guarded_lookup(host, *args, **kwargs):
            self.check(host)
            return lookup(host, *args, **kwargs)

        def guarded(real):
            def call(sock, address):
                if sock.family in (socket.AF_INET, socket.AF_INET6):
                    self.check(address[0])
                return real(sock, address)
            return call

        socket.getaddrinfo = guarded_lookup
        socket.socket.connect = guarded(connect)
        socket.socket.connect_ex = guarded(connect_ex)

    def take(self) -> list[str]:
        """The attempts since the last call, one readable line per host and test."""
        found, self.attempts = self.attempts, []
        return [f"{host}, from {test}" for host, test in dict.fromkeys(found)]

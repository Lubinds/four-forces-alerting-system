"""Server-side provider configuration. Load .env only at application startup."""

import os
from pathlib import Path

from dotenv import load_dotenv


def load() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def tavily() -> str | None:
    return os.getenv("TAVILY_API_KEY") or None


def anthropic() -> str | None:
    return os.getenv("ANTHROPIC_API_KEY") or None


def usgs() -> str | None:
    """Optional USGS/api.data.gov key; only sent in a server-side header."""
    return os.getenv("USGS_API_KEY") or None


def firms() -> str | None:
    """NASA key stays server-side, including its credential-bearing request URL."""
    return os.getenv("FIRMS_MAP_KEY") or None


def status() -> dict[str, bool]:
    """The only credential information sent to the browser."""
    return {"tavily": bool(tavily()), "anthropic": bool(anthropic())}

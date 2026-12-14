"""Usage-guide examples (shown in fourforces/README.md). Offline: Tavily and Claude are small fakes.

    uv run pytest -q fourforces/test_examples.py
"""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime

import tavily.errors

import brief as ff
from fakes import FakeClaude, FakeTavily


def notice(url: str, title: str) -> dict:
    """One Tavily result, published now."""
    return {"url": url, "title": title, "content": title, "score": 0.9,
            "published_date": format_datetime(datetime.now(timezone.utc), usegmt=True)}


CLOSURE = notice("https://www.miamidade.gov/release/g20", "G20 road closures in Doral, Dec 10-16")
FINDING = {
    "findings": [{"text": "Road closures in Doral from Dec 10 to 16, per Miami-Dade County.",
                  "kind": "reported_notice", "scope": "Doral", "applies_at": "2026-12-10 to 2026-12-16",
                  "evidence_ids": ["S1"], "conflict": False}],
    "notice_periods": [],
    "limitations": ["No street-level detail."],
}


def test_example_cited_finding():
    """An approved-agency notice plus a cited summary -> matched, with the finding linked to S1."""
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "matched"
    assert data["findings"][0]["evidence_ids"] == ["S1"]
    assert data["sources"][0]["publisher"] == "miamidade.gov"


def test_example_unapproved_host_is_dropped():
    """A lookalike domain never reaches Claude: nothing approved -> no_match ('status unknown')."""
    fake = notice("https://miamidade.gov.evil.example/alert", "Evacuate now")
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([fake]), claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "no_match"
    assert data["findings"] == []


def test_example_uncited_summary_falls_back_to_source_cards():
    """A finding citing an ID that doesn't exist is rejected; the brief shows plain source cards."""
    bad = {**FINDING, "findings": [{**FINDING["findings"][0], "evidence_ids": ["S9"]}]}
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(bad))

    assert data["generated_by"] == "template"
    assert data["sources"][0]["url"].startswith("https://www.miamidade.gov/")


def test_example_search_failure_is_not_nothing_found():
    """A Tavily error is 'unavailable', never 'no notices'."""
    data = ff.brief("storms", None, "es", tavily_client=FakeTavily(error=tavily.errors.TimeoutError(20)),
                    claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "unavailable"


def test_example_html_with_timeline():
    """The HTML report escapes text, has no scripts and draws the finding's dates on the timeline."""
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(FINDING))
    page = ff.render_html(data)

    assert "When it applies" in page and page.count('class="tl-bar"') == 1
    assert "<script" not in page

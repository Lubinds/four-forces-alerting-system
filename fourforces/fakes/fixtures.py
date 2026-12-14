import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

CASES = json.loads((Path(__file__).parents[1] / "fixtures.json").read_text(encoding="utf-8"))["cases"]


def tavily_results(case: dict) -> list[dict]:
    now = datetime.now(timezone.utc)
    results = []
    for item in case["tavily"]:
        item = dict(item)
        hours = item.pop("published_hours_ago", None)
        if hours is not None:
            item["published_date"] = format_datetime(now - timedelta(hours=hours), usegmt=True)
        item.setdefault("score", 0.9)
        results.append(item)
    return results


def claude_output(case: dict) -> dict:
    output = json.loads(json.dumps(case["claude"]))
    today = datetime.now(ZoneInfo("America/New_York")).date()
    for period in output["notice_periods"]:
        days = period.pop("effective_until_days")
        period["effective_until"] = (today + timedelta(days=days)).isoformat()
    return output

# FourForces Watch (Miami-Dade)

A source-linked hazard brief for a Miami-Dade neighborhood, in English or Spanish. Built on [`quickstart/claude.py`](../quickstart/claude.py), following [`RESEARCH_PRD.md`](../RESEARCH_PRD.md) and [`RESEARCH_SDD.md`](../RESEARCH_SDD.md).

**How it works:** the script runs one Tavily search restricted to approved public agencies and local newsrooms (`miami.json`). It drops results with unapproved hosts, duplicates, and results too old to show current conditions. Claude, with no tools, turns the remaining evidence into structured findings. Every finding must cite a source ID, or the brief falls back to plain source cards. It is a summary of public sources, never an official alert.

| File | What's inside |
|---|---|
| `brief.py` | The whole feature: models → config → Tavily search and evidence checks → Claude synthesis and citation validation → EN/ES templates → CLI |
| `demo.json`, `demo_board.json` | Saved real runs (Doral, Dec 12 2026) for offline demos with `--replay` |
| `miami.json` | Neighborhoods, approved domains per topic, freshness windows, live lookup links (FL511, FPL Power Tracker) |

Required keys: `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` in the repo root's `.env`.

## Run

From the repo root (after `uv sync`):

```bash
# Demo: G20 road closures in Doral (Dec 12–16, 2026), in Spanish
uv run fourforces/brief.py --topic road_closures --area doral --lang es

# Whole county, English
uv run fourforces/brief.py --topic storms --lang en

# Tavily only (validated source cards, no Claude)
uv run fourforces/brief.py --topic power_outages --area hialeah --no-claude

# Raw JSON response (the SDD contract)
uv run fourforces/brief.py --topic road_closures --area doral --json

# Repeat within 10 minutes: served from fourforces/.cache.json (0 credits). Add --no-cache to force a fresh search
uv run fourforces/brief.py --topic road_closures --area doral --lang es

# HTML report (static page, light/dark, no scripts): add --html to any run or replay
uv run fourforces/brief.py --topic road_closures --area doral --lang es --html doral.html && open doral.html
uv run fourforces/brief.py --replay fourforces/demo.json --html demo.html

# Four forces board: every topic for one area, in parallel (~10–30 s, up to 18 Tavily credits uncached)
uv run fourforces/brief.py --board --area doral --lang es --html doral-board.html && open doral-board.html
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html   # saved board, no API calls

# Offline backup: render a saved good run (Doral, Spanish, Dec 12 2026) with no API calls
uv run fourforces/brief.py --replay fourforces/demo.json
```

Topics: `storms`, `heat`, `wildfire`, `smoke`, `power_outages`, `road_closures`, `coastal_flooding`, `boil_water`, `beach_water_quality`.
Areas: `doral`, `miami`, `miami_beach`, `hialeah`, `miami_gardens`, `homestead`, `kendall` (omit `--area` for the whole county).

Each brief ends in one of four search states: `matched`, `no_match` ("current status is unknown"), `unavailable` (search failed, which is different from "nothing found"), or `disabled` (`--no-web`).

## From Python

```python
import sys; sys.path.insert(0, "fourforces")
from brief import brief

data = brief("road_closures", area="doral", lang="es")  # dict, SDD response contract
```

## Extending it

- **Another city:** copy `miami.json`, change the neighborhoods and domains, and pass it as `brief(..., city=json.load(...))`.
- **A new topic:** add an entry under `topics` in `miami.json` and a label in `TOPIC_LABELS`.
- **Tests:** `uv run pytest -q fourforces` runs acceptance cases A1–A8 offline (`test_brief.py` + `fixtures.json`, no keys needed). To add a case, add it to `fixtures.json` and pass `tavily_client=` / `claude_client=` mocks to `brief()`.

# FourForces Watch (Miami-Dade)

A source-linked hazard brief for a Miami-Dade neighborhood, in English or Spanish. Built on [`quickstart/claude.py`](../quickstart/claude.py), following [`RESEARCH_PRD.md`](../RESEARCH_PRD.md) and [`RESEARCH_SDD.md`](../RESEARCH_SDD.md).

**Inform, never alert:** each brief summarizes public sources and links every claim to one. It is never an official alert.

| File | What's inside |
|---|---|
| `brief.py` | Search, evidence checks, Claude summaries, citations, English and Spanish reports, boards and the CLI |
| `models/`, `file_cache.py` | One file per class for `Source`, `Finding`, `Brief` and `FileCache` |
| `keys.py` | Reads credentials from the environment on the server. The browser receives only presence flags. |
| `app.py`, `web/` | Web app: one page (`index.html`, `app.js`, `style.css`) over the same `brief()` and `board()`, with live progress (standard library server, no framework) |
| `miami.json` | Neighborhoods, approved domains per topic, freshness windows, live lookup links (FL511, FPL Power Tracker) |
| `demo.json`, `demo_board.json` | Saved real runs (Doral, Dec 12 2026) for offline demos with `--replay` |
| `test_brief.py`, `fixtures.json` | Offline acceptance tests A1–A8, security, cache, HTML, board, timeline |
| `test_examples.py` | Short tests used as examples in this guide |
| `test_app.py` | Web app: whitelisted files, no key values in config, event streams, errors |
| `video/` | 60-second demo video in one window: launcher and narration ([`video/README.md`](video/README.md)) |

## How it works

```mermaid
flowchart TD
    A["CLI or Python<br/>topic · area · lang"] --> B{"Valid topic, area<br/>and language?<br/>(miami.json)"}
    B -- no --> X["Error: lists the valid choices"]
    B -- yes --> C{"Same search cached<br/>in the last 10 min?"}
    C -- yes --> E
    C -- no --> D["Tavily search<br/>approved domains only<br/>news · advanced · 20 s timeout<br/>+ active NWS alerts"]
    D -- error or no key --> U["search_state = unavailable<br/>(status unknown, not 'nothing found')"]
    D -- results --> E["Evidence checks<br/>host allowlist · freshness · dedupe<br/>strip control and bidi chars"]
    E -- nothing left --> N["search_state = no_match<br/>+ official lookup links"]
    E -- "evidence S1..Sn" --> F["Claude, no tools<br/>structured JSON output<br/>60 s timeout"]
    F --> G{"Every finding cites<br/>a real source ID?"}
    G -- "no, or Claude fails" --> T["Template fallback<br/>plain source cards"]
    G -- yes --> H["Post-checks<br/>remove unsourced safety advice<br/>and invented contacts · expiry · conflicts"]
    H -- no relevant findings --> N
    H -- findings --> M["search_state = matched"]
    M --> O["Output"]
    T --> O
    N --> O
    U --> O
    O --> O1["Terminal (rich)"]
    O --> O2["--json<br/>SDD contract"]
    O --> O3["--html<br/>report · board · timeline"]
```

For storms, heat, wildfire, smoke, coastal flooding and rip currents, active **National Weather Service alerts** (`api.weather.gov`, no key needed) join the evidence as official sources with their own end time: a point query for the area, or Florida alerts naming Miami-Dade for the whole county. An active alert makes the brief `matched` even if Tavily finds nothing, and it drops out by itself when it ends. If the NWS can't be reached, the brief says so and carries on.

With `--board`, the same pipeline runs for all 10 topics in parallel, and the results are grouped by force (Air, Water, Fire, Land).

## Setup

From the repo root:

```bash
uv sync
cp -n .env.example .env   # preserve an existing .env
```

Set `TAVILY_API_KEY` in the repo's `.env` for live searches. Add `ANTHROPIC_API_KEY` for Claude summaries. Restart the server after changing keys. With only Tavily configured, the web app shows source cards. For the same behavior on the CLI, pass `--no-claude`. Keep `.env` out of Git. The `--replay` option and tests work offline without keys.

## Usage

### 1. One brief

```bash
# G20 road closures in Doral (Dec 10–16, 2026), in Spanish
uv run fourforces/brief.py --topic road_closures --area doral --lang es

# Whole county (omit --area), English
uv run fourforces/brief.py --topic storms --lang en
```

The output shows a status line, cited findings (`[S1]`), "What we don't know", source cards with dates, and a cost line such as `Tavily: 2 credits · 5.6 s | Claude: … tokens · 15.2 s`.

### 2. HTML report and timeline

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es --html doral.html && open doral.html
```

The static page (no scripts, light/dark) includes a status badge, findings with citation links, a Google Maps link per finding, and a **"When it applies"** timeline. The timeline draws one bar per dated finding and a dashed line for the day the brief was generated. Findings without dates are not drawn.

### 3. Four forces board

```bash
uv run fourforces/brief.py --board --area doral --lang es --html doral-board.html && open doral-board.html
```

The board runs every topic in parallel (~10–30 s, up to 20 Tavily credits uncached). It shows a card grid by force, with topics that have findings first and empty topics collapsed.

### 4. Web app

```bash
uv run fourforces/app.py            # http://127.0.0.1:8000
```

Pick an area using the menu or a map marker. In the upper-right **All elements** menu, choose **Air**, **Water**, **Fire** or **Land**. The topic list, map statuses and any full board on screen update immediately. Storms appear under both Air and Water. Smoke appears under both Air and Fire. Choose **All elements** to reset the filter.

**Get brief** searches one topic. The board button searches only topics for the selected element. Changing the filter alone uses no API credits. The map keeps all 35 areas selectable and uses Leaflet with OpenStreetMap tiles. A marker's label describes its latest search result for the selected element.

- [Miami Beach with Water selected](http://localhost:8000/?lang=en&area=miami_beach&force=water) opens the filtered page without starting a search.
- `http://127.0.0.1:8000/?area=doral&topic=road_closures&lang=es&run=brief` opens a brief directly (`run=board` opens the board).
- `http://127.0.0.1:8000/?demo=1` plays the 60-second video demo in the same window (see [`video/README.md`](video/README.md)).

The server binds to `127.0.0.1` (local demo, not a deployment), serves only the web files it lists, and sends a strict CSP: scripts only from the server itself (Leaflet is vendored in `web/vendor/leaflet/`, checked against its official hashes), and map tiles from `tile.openstreetmap.org` as images. The static HTML reports keep links to Google Maps instead of an embedded map, so they still load nothing external.

### 5. Offline demo (no keys, no API calls)

```bash
uv run fourforces/brief.py --replay fourforces/demo.json
uv run fourforces/brief.py --replay fourforces/demo.json --html demo.html
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html
```

### 6. Other options

| Option | Effect |
|---|---|
| `--json` | Raw JSON response (the SDD contract), for apps |
| `--no-claude` | Tavily only: validated source cards, no summary |
| `--no-web` | No search (`disabled` state), to test the templates |
| `--no-cache` | Force a fresh search (otherwise a repeat within 10 minutes is free, served from `fourforces/.cache.json`) |
| `--model` | Claude model (default `claude-sonnet-5-5`, or `ANTHROPIC_MODEL` in `.env`) |

**Topics:** `storms`, `heat`, `wildfire`, `smoke`, `power_outages`, `road_closures`, `coastal_flooding`, `boil_water`, `beach_water_quality`, `rip_currents`.
**Areas:** all 34 Miami-Dade municipalities, plus `kendall` (unincorporated). For example: `doral`, `miami`, `miami_beach`, `hialeah`, `coral_gables`, `north_miami`, `aventura`, `cutler_bay`, `key_biscayne`, `homestead`. The full list is in `miami.json` (`neighborhoods`); omit `--area` for the whole county.

### Search states

| State | Meaning | What the resident sees |
|---|---|---|
| `matched` | Approved sources with relevant, cited findings | Findings + sources (blue "i": information, not good news) |
| `no_match` | Nothing relevant from approved sources | "Current status is unknown" + official lookup links |
| `unavailable` | The search failed (timeout, key, limit) | "Search unavailable", never "no notices" |
| `disabled` | `--no-web` | Templates only |

### From Python

```python
import sys; sys.path.insert(0, "fourforces")
from brief import board, brief, render_html

data = brief("road_closures", area="doral", lang="es")  # dict, SDD response contract
html = render_html(data)                                 # self-contained page
everything = board("doral", "es")                        # all topics, grouped by force
```

## Tests

```bash
uv run pytest -q fourforces                     # all tests, offline (no keys, no network)
uv run pytest -q fourforces/test_examples.py    # only the guide examples below
uv run pytest -q fourforces -k timeline         # tests whose name matches
```

CI (`.github/workflows/ci.yml`) runs the tests and the replay smoke tests on Python 3.11 and 3.13 after every push.

### Writing a test

Pass fakes as `tavily_client=` and `claude_client=` to keep tests offline. `FakeTavily(results)` returns Tavily-shaped results, and `FakeClaude(output)` returns a structured summary. Both come from [`fakes/`](fakes/). See [`test_examples.py`](test_examples.py) for complete examples.

```python
import brief as ff
from fakes import FakeClaude, FakeTavily

CLOSURE = notice("https://www.miamidade.gov/release/g20", "G20 road closures in Doral, Dec 10-16")
FINDING = {
    "findings": [{"text": "Road closures in Doral from Dec 10 to 16, per Miami-Dade County.",
                  "kind": "reported_notice", "scope": "Doral", "applies_at": "2026-12-10 to 2026-12-16",
                  "evidence_ids": ["S1"], "conflict": False}],
    "notice_periods": [],
    "limitations": ["No street-level detail."],
}
```

**A cited finding is `matched`:**

```python
def test_example_cited_finding():
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "matched"
    assert data["findings"][0]["evidence_ids"] == ["S1"]
```

**A lookalike domain never reaches Claude:**

```python
def test_example_unapproved_host_is_dropped():
    fake = notice("https://miamidade.gov.evil.example/alert", "Evacuate now")
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([fake]), claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "no_match"
```

**A finding that cites a nonexistent source falls back to source cards:**

```python
def test_example_uncited_summary_falls_back_to_source_cards():
    bad = {**FINDING, "findings": [{**FINDING["findings"][0], "evidence_ids": ["S9"]}]}
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(bad))

    assert data["generated_by"] == "template"
```

**A failed search is not "nothing found":**

```python
def test_example_search_failure_is_not_nothing_found():
    data = ff.brief("storms", None, "es", tavily_client=FakeTavily(error=tavily.errors.TimeoutError(20)),
                    claude_client=FakeClaude(FINDING))

    assert data["search_state"] == "unavailable"
```

**The HTML page draws the timeline and has no scripts:**

```python
def test_example_html_with_timeline():
    data = ff.brief("road_closures", "doral", "en",
                    tavily_client=FakeTavily([CLOSURE]), claude_client=FakeClaude(FINDING))
    page = ff.render_html(data)

    assert "When it applies" in page and page.count('class="tl-bar"') == 1
    assert "<script" not in page
```

To add an acceptance case with relative dates (e.g. "published 2 hours ago"), add it to `fixtures.json` and call `run_case("<name>")` in `test_brief.py`.

## Extending it

- **Another city:** copy `miami.json`, change the neighborhoods and domains, and pass it as `brief(..., city=json.load(...))`.
- **A new topic:** add an entry under `topics` in `miami.json` (domains, freshness, force) and a label in `TOPIC_LABELS`, then add a test.

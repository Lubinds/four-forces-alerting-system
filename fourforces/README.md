# FourForces Watch (Miami-Dade and Broward)

Use the [single-page app](#4-web-app) or [CLI](#usage) to check public reports for Miami-Dade or Broward. English and Spanish briefs link findings to their sources. FourForces Watch is informational and never issues official alerts.

[Run locally](#run-locally) · [Setup](#setup) · [Flood layers](#checking-flood-notices-today) · [Map roadmap](../TODO.md#flood-map-roadmap) · [Requirements](../RESEARCH_PRD.md) · [Specification](../RESEARCH_SDD.md)

## Run locally

From the repo root, after [setup](#setup):

```bash
uv run fourforces/app.py              # http://127.0.0.1:8000, stop with Ctrl+C
uv run fourforces/app.py --port 8001  # if port 8000 is busy
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The server listens only on this machine. The map, flood layers and street reports need no keys. Searches need `TAVILY_API_KEY` in `.env`. See [Web app](#4-web-app) for links that open a brief directly.

## Checking flood notices today

1. Start the [local server](#4-web-app) and open [Miami Beach](http://localhost:8000/?lang=en&area=miami_beach). The **Water** line of the area summary shows active NWS flood, coastal and rip current alerts, with no paid search.
2. Choose **Search sources** on the Water line to search agencies and news. Then pick **Coastal flooding & storm surge** or **Rain & flash floods** in the topic chips above the answer; a chip narrows the answer with no new search.
3. Open the cited notice to check its scope and dates. A colored dot shows the latest search outcome for an area. It cannot determine conditions on a particular street.
4. For road closures, choose **Search sources** on the Land line, then the **Road closure** chip. Look for a current official notice covering the relevant segment and direction.

### The page, step by step

- **Start.** With no place chosen, the page lists active NWS alerts for both counties and asks **Where are you?** Type in the search field (case and accents are ignored; **Enter** opens the first match) or pick from the list, grouped by county. A map dot works too.
- **Your area.** One line each for Air, Water, Fire and Land, from free feeds: NWS alerts for the first three, NWS street-flood reports for Land. Each feed fills its own lines when it arrives; until then a line says "Checking official feeds…" and its **Search sources** button already works. Two readings can raise a line, and neither can lower one: the tide at an NWS gauge within 8 km (Water, at action stage or above) and a NASA satellite heat detection within 5 km in the past 24 hours (Fire, not a confirmed fire; needs `FIRMS_MAP_KEY`). A tide below flood stage is mentioned but is not proof of safety. [Rules and limits](../docs/redesign/9-readings-proposal.md). Each line says in words whether something is reported, nothing is active (not proof of safety), or the check failed, with its source and time. The place is remembered on this device; **Change** forgets it, and a shared link wins over the memory.
- **Search sources.** Runs that element's searched board (Tavily and Claude credits). The **Topic bar** above the answer names the place and element ("Doral · Water") and offers chips, starting with "All Water"; a chip shows that topic's full section. While a search runs, grey lines hold the answer's place. A one-topic answer folds its steps into **How we searched**.
- **Desktop (1024 px and wider).** The answer is on the left and the map stays in view on the right.
- **Keyboard and screen readers.** After a search, focus moves to the answer's heading and a short status line says the results are ready or why the search failed.

FEMA flood zones are visible on initial load for both counties. Click **Layers** in the bottom-left to open a single row of **Air**, **Water**, **Fire** and **Land** icons; opening it hides FEMA. Selecting an element activates all its topics and shows its board. The **⋯** button opens **Map details**, where topic names appear one per line with their sub-items on the same line. Selecting one sub-item filters the board and map to that topic; selecting the parent element restores all its topics. The details panel is also available on small screens and can be dismissed with **Escape** or **Close**. The map layers cover both counties and are driven by the selected topic; topic selection is under **⋯**, not a separate drop-down. **Rain & flash floods** shows the NWS flood and flash flood outlines, and **Coastal flooding & storm surge** shows the coastal outlines. **Rip current** shows NWS rip current, high surf and beach hazard notice areas as dotted lines. In **Layers**, every row is named exactly like its chip and listed in chip order. Choosing an element shows all of its layers; a chip shows only its own, and every other row stays listed as **Off**. **Power outage** has a row that says it is text only. **Beach water quality** pins the Florida Department of Health's active Healthy Beaches sampling sites (about 18 in Miami-Dade and 15 in Broward). The source layer has no test results, so each pin links to that site's results page on floridahealth.gov instead of showing a color; the text brief still reports any results it finds. **Boil water** pins are approximate: they mark the cities and neighborhoods that boil-water findings name, not the affected blocks, and appear once the Water results load. Under Air, **Storms** shows NWS hurricane, tropical storm, tornado, thunderstorm and wind notice areas in purple, and **Smoke** shows air quality and dense smoke notice areas in dashed gray. Under Fire, **Heat** shows NWS heat notice areas in orange and **Wildfire** shows fire-weather notice areas (Red Flag Warnings and Fire Weather Watches) in dashed red. Under Land, **Street flood** shows recent NWS flood reports; **Road closure** provides attributed official lookup links and never infers that a road is open or closed. A status row under map details says whether each topic is on and when it last updated. Use **Tab** to reach a control and **Enter** to choose it. Choosing an element fetches its board: one search for each topic in the selected municipality, or separate boards for Miami-Dade and Broward when no municipality is selected. A topic from that board can then be selected without another search; choosing a different element fetches its board first. Leaving Water hides its outlines; leaving Street flood clears its reports, which load again when selected.

Water checks NWS for both counties when opened and refreshes about once a minute while selected. Enable a layer and click an outline to see its area, end time and official link. The alert list includes current alerts without a drawable boundary and provides the same details by keyboard. **Check alerts** checks the local feed again and may use a recent cached result. The map distinguishes an empty response from an unavailable source or a stale result. On a failed refresh, stale text is labeled and its boundaries are hidden. If only one county refreshes, the list says coverage is incomplete. NWS checks use no Tavily or Claude credits.

### Planned map features

| Available today | Planned addition |
|---|---|
| Water includes live NWS warning boundaries and FEMA flood-risk zones. Its bilingual legend shows the zone colors and patterns. A14 and the full local Python 3.11/3.13 regression pass; remote CI awaits publication. | — |
| **Street flood reports** pins recent NWS reports at named junctions and lists the rest with a reason. Each report links to official closure sources. | Live road closures need an approved source, such as an FDOT data agreement ([sources](../RESEARCH_STREET_FLOOD_SOURCES.md)). |
| **Power outage** is text-only: its brief links to FPL Power Tracker, with no map layer. | A map layer needs an approved outage feed. FPL publishes no public data API; ODIN (DOE) has a free county-level API, but FPL participation is unconfirmed. |
| **Boil water** pins are approximate: each city or neighborhood named in a boil-water finding gets a dashed ring at its marker point, and the popup quotes the findings. Broward's brief also links the county boil water alerts page. | Exact affected blocks need boil-water notices as map data. Miami-Dade Water and Sewer and Broward publish them only as press releases and PDF maps. |

One map shows both counties. Select a marker to narrow a search to that area and its county, or use **Show whole county** to return to searches covering both counties. Broward has 31 municipality markers based on Census representative points. An area search includes the municipality's publisher when available, along with county and regional sources. FEMA high-risk flood areas appear on initial load, shaded light blue for A zones and dark blue for coastal V zones. Only zones of about 1 km² or more are shown in this overview, merged into one smoothed shape per family and not clickable. That keeps 95% of Miami-Dade's and 66% of Broward's high-risk area, since Broward's zones are smaller. The server builds this overview from FEMA's map service when it starts, saves it to `fourforces/.flood_risk_overview.json` and rebuilds it weekly; the first build takes about 15 seconds. Zoom in for the exact zones. The map shows only high-risk A and V zones; moderate, minimal, undetermined, unmapped and unrecognized zones are left out. Click a polygon to see its zone code and the FIRM panel ID and effective date at that point, with a link to the FEMA Map Service Center. Use **Tab** and **Enter** on a polygon to look up its panel at a point inside the shape. The overlay reports empty, partial, or unavailable coverage.

The **Flood map legend** appears with the FEMA overlay. It pairs colors and patterns with bilingual labels for the A and V families, and the same classification appears in each zone popup. Solid and dashed NWS lines identify active notices. Opening **Layers** hides the initial FEMA overlay; choosing the Water element lets you turn NWS topic overlays on and off through **⋯ Map details**.

Mapped risk, active warnings, observed flooding and road closures answer [different questions](../RESEARCH_PRD.md#resident-problem). A missing report leaves current conditions unknown.

## Project files

| File | What's inside |
|---|---|
| `brief.py` | Search, evidence checks, Claude summaries, citations, English and Spanish reports, boards and the CLI |
| `flood_alerts.py`, `flood_warning_feed.py`, `test_county_alerts.py` | County notice selection, polygon validation, text fallback and refresh cache for `/api/flood-warnings`. |
| `storm_reports.py`, `storm_report_feed.py`, `test_storm_reports.py` | NOAA Miami-office flood observations and the shared refresh and retry cache for `/api/storm-reports`. |
| `storm_report_locations.py`, `test_storm_report_locations.py` | Census county and junction resolution and repeat merging for `/api/storm-reports?county=`. |
| `storm_report_replay.py`, `storm_report_archive.json` | Replays the June 2024 NWS Miami archive through the resolver against live Census data. |
| `models/`, `file_cache.py` | One file per class for `Source`, `Finding`, `Brief` and `FileCache` |
| `keys.py` | Reads credentials from the environment on the server. The browser receives only presence flags. |
| `app.py`, `web/` | Web app: one page (`index.html`, `app.js`, `style.css`) over the same `brief()` and `board()`, with live progress (standard library server, no framework) |
| `web/county-layers.mjs`, `test_county_layers.mjs` | Loads each map layer for both counties and merges the answers, deduplicating shared alerts and reports and marking partial coverage. |
| `web/fema-map.mjs`, `web/fema-legend.mjs`, `test_fema_legend.mjs` | FEMA zone overlay, panel lookup and the bilingual legend. |
| `flood_risk_overview.py`, `test_flood_risk_overview.py` | The default overview: a weekly snapshot of each county's largest FEMA A and V zones, merged by family. |
| `web/water-layer.mjs`, `test_water_layer.mjs` | Water layer state, localized status and time, and offline tests. Synthetic shapes in `fakes/water_layers.json` are available only to tests. |
| `web/street-reports.mjs`, `test_street_reports.mjs` | Street report pins, popups, the text list with a reason for each unpinned report, and removal at `expiresAt`. The **Street flood** topic in **Layers** (Land) loads them from `/api/storm-reports`; `test_street_map.py` checks it in headless Chrome. `fakes/storm_archive.py` replays the June 2024 archive for tests. |
| `closure_match.py`, `road_closure_feed.py`, `test_closure_match.py` | Official closure matching rules and `/api/road-closures?county=`. With no approved closure source it answers `links-only`: FL511 and the county's closure page, never a closure or an opening. `fakes/closure_notices.py` holds synthetic test notices. |
| [test_water_map.py](test_water_map.py), `conftest.py` | A9–A13 browser checks with the local app, real Leaflet and mock providers. `choose_county` and `choose_force` drive the map as a user would. `conftest.py` starts the test server and blocks live NWS calls. |
| `miami.json`, `broward.json`, `counties.py` | County and area registry, municipal publishers, topic policies and official lookup links |
| `demo.json`, `demo_board.json` | Saved real runs (Doral, Dec 12 2026) for offline demos with `--replay` |
| `test_brief.py`, `fixtures.json` | Offline acceptance tests A1–A8, security, cache, HTML, board, timeline |
| `test_examples.py` | Short tests used as examples in this guide |
| `test_app.py` | Web app: whitelisted files, no key values in config, event streams, errors |
| `video/` | 60-second demo video in one window: launcher and narration ([`video/README.md`](video/README.md)) |

## How it works

The diagram follows one live topic after the app validates the request. Each topic in a board follows the same steps. The [technical specification](../RESEARCH_SDD.md#4-processing-and-evidence-requirements) describes provider failures, expiry and citations.

```mermaid
flowchart TD
    A["Validated county, area, topic and language"] --> B{"Search cached?"}
    B -- Yes --> C["Reuse evidence and original search time"]
    B -- No --> D["Tavily search and evidence checks"]
    C --> E["Include eligible active NWS alerts"]
    D --> E
    E --> F{"Usable evidence?"}
    F -- No --> G{"Did the search fail?"}
    G -- Yes --> H["Search unavailable"]
    G -- No --> I["No match · status unknown"]
    F -- Yes --> J{"Claude enabled?"}
    J -- No --> K["Source cards"]
    J -- Yes --> L["Generate or reuse a cited summary"]
    L -- "Failure or invalid citations" --> K
    L -- "No relevant findings" --> I
    L -- "Validated findings" --> M["Findings and sources"]
```

The app checks National Weather Service (NWS) alerts for storms, heat, wildfire, smoke, coastal flooding and rip currents. For a selected area it checks one point. For a whole-county request it matches Florida alerts by the selected county's SAME code, zone codes or area name. It preserves the stated regional scope, excludes expired alerts on read and discloses failed NWS checks.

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

# Whole Miami-Dade County (the default), English
uv run fourforces/brief.py --topic storms --lang en

# Fort Lauderdale in Broward, English
uv run fourforces/brief.py --county broward --area fort_lauderdale --topic coastal_flooding --lang en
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
uv run fourforces/brief.py --board --county broward --lang es
```

The board runs every topic in parallel (~10–30 s, up to 20 Tavily credits uncached). It shows a card grid by force, with topics that have findings first and empty topics collapsed.

### 4. Web app

```bash
uv run fourforces/app.py            # http://127.0.0.1:8000
```

The map shows Miami-Dade and Broward together. Select a marker to search that area. Its county becomes the selected county, shown under the map. **Show whole county** returns to the combined county scope. FEMA A/V zones are visible on first load. Open **Layers** for the **Air**, **Water**, **Fire** and **Land** icon row; this hides the initial FEMA overlay. Choose an element to activate its topics and board. Open **⋯** for **Map details**, where each element appears on its own line with its sub-items beside it. Choose one topic there to filter the map and board. Storms (wind only) and Smoke appear under Air. Coastal flooding & storm surge and Rain & flash floods appear under Water. Street flood appears under Land. Choose another element to change the filter. The NASA satellite topic is under Fire and remains off unless selected in Map details.

During a search, markers in the same county wait for it to finish. A marker in the other county cancels the search. The page closes the previous result stream and lets you search the new county immediately. A server request that already started may finish and populate its own county cache.

**Search sources**, the topic chips and the element tiles in **Layers** run searches; there is no separate one-topic button (Get brief shows only in the `?demo=1` video). A shared `run=brief` link still searches one topic. Without a selected municipality, a search covers Miami-Dade and Broward separately and displays a result for each county. Choosing a different element may start board searches and use API credits. Area markers in both counties stay selectable.

The City of Miami 311 dataset remains a possible City-only corroboration source, pending field and reuse checks. Broward crowdsourced reports are out of scope. See the [OSINT source review](../RESEARCH_OSINT_SOURCES.md).

NOAA Q1–Q3 are implemented: choose **Water → NOAA tides & water levels** to see Virginia Key (Miami-Dade) and South Port Everglades (Broward). Open a station pin for its observed level in metres relative to MLLW, observation and retrieval times, preliminary/verified quality and NOAA flags. NOAA shows with the whole Water element, like every other Water layer, and alone with its own chip. Its dedicated sub-item shows both stations regardless of municipality selection. This item reads the direct feeds and does not start a searched brief; It needs no search. These are point measurements, not street flood depths. Readings over 30 minutes old or retained after a refresh failure are labeled stale; values older than two hours are withheld. Missing data keeps the station pin with an unavailable status. Q4 also shows upcoming high/low tide predictions, their predicted heights and local times, coverage end and retrieval time in each station popup. Predictions load separately from observed levels, refresh hourly and disclose missing or stale data; passed events disappear and failed-refresh data is withheld after six hours. These are astronomical tides; weather and storm surge can alter actual levels. Mobile popups scroll and remain inside the map. See the [NOAA implementation and actual-time record](../NOAA_IMPLEMENTATION_PLAN.md). USGS gauge observations are now available through their separate sub-item below. NASA satellite thermal detections are now available through a separate Fire sub-item below.

Choose **Water → USGS water levels & flow** for surface-water gauges in both counties. It shows with the whole Water element, like every other Water layer, and alone with its own chip. Open a purple **G** pin for gage height in feet relative to that station's gage zero, or discharge in cubic feet per second. Each series retains its own upstream/downstream label, observation time, provisional/approved quality, qualifiers and source link. These readings are not street flood depths; they are not converted into NOAA's coastal datum. The dated live verification found 61 Miami-Dade and 18 Broward locations; coverage changes, and much of Broward's sample is in western canals/wetlands. Selecting a municipality does not narrow the USGS layer.

USGS refreshes hourly without a key, or every 15 minutes with optional `USGS_API_KEY` in `.env` (restart the app after changing it). Recent means up to two hours; older retained readings are labeled stale and values older than 24 hours are withheld. The app explicitly distinguishes missing, incomplete and unavailable county data. This direct-data item uses no Tavily or Claude credits. Switching to NOAA or another topic hides its pins. [USGS plan, contract and actual-time log](../USGS_IMPLEMENTATION_PLAN.md)

- [See how to check flood notices](#checking-flood-notices-today) using the map's **Layers** button.
- `http://127.0.0.1:8000/?area=doral&topic=road_closures&lang=es&run=brief` opens a brief directly (`run=board` opens the board).
- `http://127.0.0.1:8000/?county=broward&area=fort_lauderdale&force=water&lang=en` opens Fort Lauderdale with Water selected.
- `http://127.0.0.1:8000/?demo=1` plays the 60-second video demo in the same window (see [`video/README.md`](video/README.md)).

The server binds to `127.0.0.1` (local demo, not a deployment), serves only the web files it lists, and sends a strict CSP: scripts only from the server itself (Leaflet is vendored in `web/vendor/leaflet/`, checked against its official hashes), and map tiles from `tile.openstreetmap.org` as images. The page mutes the tiles to soft grays with a CSS filter and keeps the map light in dark mode too, so flood layers and pins stand out without a keyed map provider. The static HTML reports keep links to Google Maps instead of an embedded map, so they still load nothing external.

### 5. Offline demo (no keys, no API calls)

```bash
uv run fourforces/brief.py --replay fourforces/demo.json
uv run fourforces/brief.py --replay fourforces/demo.json --html demo.html
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html
```

### 6. Other options

| Option | Effect |
|---|---|
| `--county miami-dade` or `--county broward` | Choose the county for a brief or board. The default is Miami-Dade. |
| `--json` | Raw JSON response (the SDD contract), for apps |
| `--no-claude` | Tavily only: validated source cards, no summary |
| `--no-web` | No search (`disabled` state), to test the templates |
| `--no-cache` | Force a fresh search (otherwise a repeat within 10 minutes is free, served from `fourforces/.cache.json`) |
| `--model` | Claude model (default `claude-sonnet-5-5`, or `ANTHROPIC_MODEL` in `.env`) |

**Topics:** `storms`, `heat`, `wildfire`, `smoke`, `power_outages`, `road_closures`, `street_flooding`, `coastal_flooding`, `rain_flooding`, `boil_water`, `beach_water_quality`, `rip_currents`.
**Areas** include all 34 Miami-Dade municipalities, unincorporated Kendall, and all 31 Broward municipalities. Use an area ID from the selected county, such as `doral` or `fort_lauderdale`. Omit `--area` to search the whole county. [Miami-Dade area IDs](miami.json) · [Broward area IDs](broward.json)

### Search states

| State | Meaning | What the resident sees |
|---|---|---|
| `matched` | Available evidence | Cited findings or **Sources found** when only source cards are available. Blue indicates information. |
| `no_match` | Nothing relevant from approved sources | "Current status is unknown" + official lookup links |
| `unavailable` | The search failed (timeout, key, limit) | "Search unavailable", never "no notices" |
| `disabled` | `--no-web` | Templates only |

### From Python

```python
from fourforces import keys
from fourforces.brief import board, brief, render_html

keys.load()

data = brief("road_closures", area="doral", lang="es")  # dict, SDD response contract
html = render_html(data)                                 # self-contained page
everything = board("doral", "es")                        # all topics, grouped by force
```

## Tests

```bash
uv run pytest -q fourforces                     # core tests, no external services
uv run --group browser pytest -q fourforces     # include A9–A13 with Google Chrome installed
uv run pytest -q fourforces/test_examples.py    # only the guide examples below
uv run pytest -q fourforces -k timeline         # tests whose name matches
node --test fourforces/test_*.mjs              # browser module tests (layers, legend, street reports), no npm install
```

[CI](../.github/workflows/ci.yml) installs the locked browser group, runs the full Python acceptance suite on Python 3.11 and 3.13, runs the browser module tests and exports both offline demos. On December 22, 2026, the full local run passed 471 tests on each Python version, 40 JavaScript tests and both offline replays; this includes the targeted [A14](../RESEARCH_SDD.md#map-acceptance-tests) county, location, closure and street-map checks. Remote GitHub CI awaits publication. See the dated M6.7 timing record in [TODO](../TODO.md#phase-4).

### Writing a test

Pass fakes as `tavily_client=` and `claude_client=` to keep tests offline. A test that tries to reach a live service [fails and names the host](../DEVOPS.md#no-live-network-calls-in-tests). `FakeTavily(results)` returns Tavily-shaped results, and `FakeClaude(output)` returns a structured summary. Both come from [`fakes/`](fakes/). See [`test_examples.py`](test_examples.py) for complete examples.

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

- **Map layers** follow the [planned data and display rules](../RESEARCH_SDD.md#planned-map-layers). Keep current warnings, mapped risk and observed flooding independent.
- **Another county** needs verified sources, county-specific configuration and browser, CLI and cache checks. [Phase 3](../TODO.md#phase-3) records these checks for Miami-Dade and Broward.
- **A new topic** needs a `topics` entry in `miami.json`, labels in `TOPIC_LABELS` and tests for each element membership.
- **Python modules** follow [AGENTS.md](../AGENTS.md). Keep one class per file and use `import keys` for credentials in the scripts. Browser configuration contains only presence flags.


### NASA satellite detections

Choose **Layers → ⋯ → Fire → NASA satellite detections**. This layer shows NOAA-20 and NOAA-21 VIIRS thermal detections from the preceding 24 hours across Miami-Dade and Broward without selecting a municipality. It shows with the whole Fire element and alone with its own chip. It uses direct structured feeds and spends no Tavily/Claude credits. Switching topics hides its pins; shared links preserve the dedicated selection.

Open a diamond pin or its shaded orange rectangle for acquisition and retrieval times (America/New_York), satellite, confidence, FRP in MW, processing version and scan/track pixel dimensions. Choose **Zoom to pixel footprint** in the popup to inspect the small shaded area; it can be hard to see at county-wide zoom. Opening NASA details closes the Layers panel so it cannot cover popup controls on mobile. A pin is an approximate satellite pixel center, nominally 375 m resolution. It is not a verified incident location, street report, smoke plume or fire boundary. County means the center falls within that county; a pixel can straddle the county line. Clouds and gaps between satellite passes can conceal fires, and no detections does not mean no fire. Smoke remains under Air.

Add the free NASA area-API key as `FIRMS_MAP_KEY` in `.env` and restart the server. The app checks every 15 minutes, retries ordinary failures after five minutes and backs off an hour for HTTP 429/401/403. It labels retained detections stale after failed refreshes and removes them 24 hours after acquisition. A source outage, partial satellite coverage, missing configuration and valid empty data have distinct statuses. County boundary failures leave records unassigned rather than using the overlapping map bounding boxes. [Implementation, sources and actual-time log](../FIRMS_IMPLEMENTATION_PLAN.md)


NASA shading uses the reported scan dimension east/west and track dimension north/south around each centroid. The area CSV provides no pixel rotation, so these are **approximate north-aligned rectangles**, rather than authoritative pixel corners or fire perimeters. Their physical size stays fixed as you zoom. A footprint may cross the county line; the assigned county describes its center. Invalid or missing dimensions leave only a center marker with an explanation. Fresh rectangles have an orange fill; retained stale records have a lighter fill and dashed edge. Expiry and source switching remove both the marker and footprint. [Pixel follow-up and timings](../FIRMS_IMPLEMENTATION_PLAN.md#pixel-footprint-follow-up-fp1fp3)

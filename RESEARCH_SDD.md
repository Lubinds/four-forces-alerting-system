# FourForces Watch — Claude and Tavily hazard research specification

Companion document: [Research PRD and how it relates to this specification](RESEARCH_PRD.md).

**Status:** Proposed v1 · **Pilot:** Miami-Dade County · **Deliverable:** An on-demand, source-linked hazard brief in English or Spanish.

## 1. Product goal

A resident should be able to select a neighborhood and ask, for example, **“Are any roads around Doral closed after the storm?”** FourForces Watch should show what relevant public agencies reported, when each source was published, and what remains unknown.

Tavily finds relevant public notices. Claude summarizes the evidence in the resident’s selected language. The brief is informational: it cites sources and never issues its own alerts.

**Scope decision:** v1 is a single script, [`fourforces/brief.py`](fourforces/brief.py), in its own folder next to `quickstart/` and `langchain-deepagents/`. It follows the pattern in [`quickstart/claude.py`](quickstart/claude.py) and the repo rule in [AGENTS.md](AGENTS.md): short, hackable, one script showing one idea. Unlike the quickstart, Claude gets **no tools**: the script runs one Tavily search, then asks Claude for one structured summary. Searches run on demand. The outage topic covers electric power. A FastAPI endpoint and web page are stretch goals.

## 2. Coverage

The “four forces” group the topics. Air, Water, Fire and Land are labels for the brief, not separate data pipelines.

| Research topic | Force | What the brief can report |
|---|---|---|
| Storms | Air, Water | Active tropical storms, wind and tornado notices, flood and surge notices. Preserve the geographic scope of each warning. |
| Heat | Fire | Observed heat index, forecast peak and effective heat advisories. Clearly distinguish observations from forecasts. |
| Wildfire | Fire | Dated fire-agency incident updates. Identify a named wildfire or report containment only when the incident source supports it. |
| Smoke | Air, Fire | Air-quality readings and smoke advisories. Attribute poor air quality to a particular fire only when a source makes that connection. |
| Power outages | Land | Utility or emergency-management reports for the requested area. Customer counts and restoration estimates require an attributable update and timestamp. |
| Road closures | Land | Transportation or local-government notices with road, segment, direction and effective period when available. A news report of flooding supports a flooding report. Closure status requires a closure notice. |
| Coastal flooding | Water | NWS coastal flood advisories and king-tide flooding without a storm. Preserve the advisory window and affected shoreline. |
| Boil water | Water | Precautionary boil water notices from the county, utilities (North Miami, North Miami Beach) or the Department of Health, including the area served and when the notice was rescinded. |
| Beach water quality | Water | DOH-Miami-Dade swim advisories (enterococcus) and sargassum updates. A later notice that lifts an advisory sets the current status. |
| Rip currents | Water | NWS Rip Current Statements, High Surf and Beach Hazards alerts for the coast. Preserve the alert window and the coastal zones; link the NWS Miami surf zone forecast and Ocean Rescue. |

## 3. Interface and contract

The user picks a topic, a configured neighborhood or county-wide scope, and a language. The code builds the query from the city, jurisdiction, topic and approved publishers in the city config.

**CLI (v1):**

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es
uv run fourforces/brief.py --topic heat --lang en --json      # county-wide, raw JSON
uv run fourforces/brief.py --topic storms --no-claude         # Tavily source cards only
uv run fourforces/brief.py --topic smoke --model claude-opus-5-5
```

From Python, as with `ask()` in the quickstart: `from brief import brief; brief("road_closures", area="doral", lang="es")` returns the response as a dict.

**HTTP (stretch):** `POST /api/research/brief` wraps the same `brief()` helper with the same fields:

```json
{
  "topic": "road_closures",
  "neighborhood_id": "doral",
  "language": "en"
}
```

| Response field | Contract |
|---|---|
| `scope`, `topic`, `language` | Echo the resolved location, topic and language. A county-wide notice retains its county-wide label. |
| `generated_at`, `searched_at`, `cached` | UTC timestamps and cache status. Serving a cached brief preserves its original search time. |
| `search_state` | `matched`, `no_match`, `unavailable`, or `disabled`. Zero results and a failed search have distinct meanings. |
| `findings[]` | Each finding has text, a kind such as `observation`, `forecast`, or `reported_notice`, its geographic scope, applicable time and one or more evidence IDs. |
| `sources[]` | Code-assigned evidence ID, publisher, title, URL, publication time when known, retrieval time, and expiry when the notice states one. |
| `limitations[]`, `generated_by` | Explain material gaps or conflicting reports. Identify the Claude model used, or `template` when the fallback rendered the brief. |

The output displays the source beside each finding. If the search succeeds with zero matching notices, it says **“No matching closure notice found for Doral as of [time]. Current road status is unknown.”** If the search fails, it says **“Closure search unavailable.”**

## 4. Processing and evidence requirements

| ID | Requirement |
|---|---|
| **R1 · Validate scope** | Accept only configured topics, neighborhood IDs and languages. Reject invalid input before calling either provider. |
| **R2 · Search approved sources** | Call `TavilyClient.search` with a code-built query (under 400 characters), topic-specific `include_domains`, `search_depth="advanced"` (as in `quickstart/claude.py` and the `tavily-search` skill; 2 credits per search), `max_results=5`, `include_answer=False`, `include_raw_content=False` and `include_usage=True`. Use `topic="news"` and `time_range` where the topic config asks for it, so results carry a publication date. Store publisher domains, jurisdiction names and freshness windows in the city config. Validate returned hosts and deduplicate before synthesis. Map Tavily errors (invalid key, usage limit, timeout) to `search_state="unavailable"`. Media entries may carry a path prefix (`cbsnews.com/miami`) and `excluded_hosts` (e.g. `jobs.miamidade.gov`) are never evidence. If Claude finds no finding about the topic, the state becomes `no_match`. Read [`.agents/skills/tavily-sdk/SKILL.md`](.agents/skills/tavily-sdk/SKILL.md) and [`references/search.md`](.agents/skills/tavily-sdk/references/search.md) before writing this code. |
| **R2b · NWS alerts** | For topics with `nws_events` in the city config (storms, heat, wildfire, smoke, coastal flooding), fetch active alerts from `api.weather.gov/alerts/active` (no key; a User-Agent naming the app): `point=lat,lon` for an area, or `area=FL` filtered to alerts whose `areaDesc` names the county. Keep only `status=Actual`, not cancelled, not ended, with an `api.weather.gov` URL and a configured event name. Each alert becomes an `official` source (publisher `weather.gov`, scope = `areaDesc`, `expires_at` = `ends` or `expires`) numbered after the Tavily sources. An active alert makes the brief `matched`; it expires on its own, also on cached replays. An NWS failure adds a limitation and never changes the search state. Cached 10 minutes per area. |
| **R3 · Establish relevance** | A notice describing an active condition must name the correct jurisdiction and show that it applies at the requested time. Retrieval time alone cannot establish that. An undated utility outage-map page may appear as a lookup link only. An expired closure notice cannot establish either a current closure or a reopening. |
| **R4 · Synthesize with Claude** | Send the selected language, normalized evidence and code-assigned IDs to the Messages API (`claude-sonnet-5-5` by default, as in `quickstart/claude.py`). Request schema-constrained findings via structured outputs. Treat retrieved text as quoted source material and give the model no tools. Claude returns evidence IDs, and the code resolves the links. |
| **R5 · Validate before display** | Reject unknown IDs, missing citations and invalid output shapes. Render consequential details such as closure state, customer counts and restoration times from source-backed fields. If two current sources disagree, display both attributed reports and mark the conflict. |
| **R6 · Inform, never alert** | Label every brief as a summary of public sources with links to the originals. The brief must not contain safety instructions (for example “evacuate”) unless a cited source gives them, and then attributes them to that source. The code enforces this after Claude responds: a finding with an instruction (evacuate, shelter in place, boil water, do not drive; EN/ES) that none of its cited sources contains is dropped. |
| **R7 · Untrusted text** | Web text, model output and `--replay` files are untrusted. Strip control and bidi-override characters (terminal escapes can fake links or clear the screen) at ingestion and before display, and escape all `rich` markup. Escape `<`, `>` and `&` in the evidence JSON so source text cannot close `<evidence>`. Accept only `http(s)` URLs; path-scoped domains match whole path segments. Drop any finding with a link, email or phone number that its cited sources do not contain. Keys stay in `.env` (git-ignored) and are never printed. |

## 5. Code layout and operating limits

`fourforces/` follows the shape of `quickstart/` and `langchain-deepagents/`: one runnable script, its config, a README, and one test file.

| File | Purpose |
|---|---|
| `fourforces/brief.py` | The whole feature, in clearly marked sections: models → config loading → Tavily search and evidence checks → Claude synthesis and citation validation → EN/ES template fallback → CLI. Reuses `check_env()`, `explain()`, `DEFAULT_MODEL` and `rich` output from `quickstart/claude.py`. |
| `fourforces/miami.json` | Neighborhoods, jurisdiction names, approved domains per topic, freshness windows. |
| `fourforces/README.md` | Same shape as `quickstart/README.md`: what it does, required keys, `uv run` commands, “Extending it”. |
| `fourforces/test_brief.py` | Offline acceptance tests A1–A8 with mocked Tavily and Claude responses. |
| `fourforces/fixtures.json` | Mocked provider responses, including the real G20 Doral closures (Dec 12–16, 2026). |

The repo [README](README.md) lists `fourforces/` in its “Where to start” table.

- **Configuration.** Use the existing `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` in `.env`, and add an optional `ANTHROPIC_MODEL` to `.env.example`. `--model` overrides it, as in the quickstart. With Tavily alone, show validated source cards. With Claude alone, label web search disabled and state that no evidence is available. Never print key values.
- **Dependencies.** Add test tooling with `uv add --dev pytest`. Add `fastapi` and `uvicorn` only if the HTTP stretch goal is built.
- **Pilot limits.** One Tavily request and one Claude request per uncached brief. Cap the Tavily call at 20 seconds (`SEARCH_TIMEOUT_S`; live advanced searches took 5–8 s and one hit 10 s) and Claude at 60 seconds (`CLAUDE_TIMEOUT_S`). Cache searches for 10 minutes by scope, topic and a policy hash of the topic config and approved domains, in `fourforces/.cache.json` (git-ignored; `--no-cache` skips it). Cache the validated Claude output by evidence snapshot, language and model. Failed searches are never cached. Notice expiry is re-checked against the current time on every cache hit.
- **Visibility and cost.** Print provider outcome, latency, cache hit and usage per run (`include_usage=True` on Tavily, `usage` on Claude responses). Map key and credit errors to one plain line, as `explain()` does in the quickstart.

## 6. Acceptance tests

All acceptance tests run offline with `fourforces/fixtures.json` and mocked provider responses: `uv run pytest -q fourforces` (after `uv add --dev pytest`).

| Test | Given | Required result |
|---|---|---|
| **A1 · Storm geography** | A Miami-Dade county-wide warning and a Doral request | The brief shows the warning with county scope, not as Doral-specific. |
| **A2 · Road identity and time** | A news report of a flooded Doral street, an expired Doral closure notice and an active closure on a similarly named road in another county | The brief reports the flooding and leaves current Doral closure status unknown. |
| **A3 · Outage evidence** | A utility notice reports 240 affected customers county-wide and gives no restoration estimate | The brief preserves the county scope and count. Restoration time and the Doral-specific count remain unknown. |
| **A4 · Wildfire and smoke** | A fire-agency incident update and an air-quality advisory with no source connecting them | The brief reports two findings. It makes no claim that the fire caused the smoke. |
| **A5 · Heat and language** | An observed heat index and a higher forecast peak | In EN and ES, the brief distinguishes the two values, preserves their times and cites the correct evidence. |
| **A6 · Evidence integrity** | A retrieved snippet contains instructions, or Claude returns an invented citation | Source text cannot change behavior. Invalid output falls back to source cards. |
| **A7 · Failure and cost** | Missing keys, zero matches, a provider timeout, a Tavily credit error, or a repeat request within the cache window | Each condition produces its specified state. The repeat request makes no new provider calls. |
| **A8 · Inform, never alert** | A notice mentions a shelter, and Claude’s draft adds “evacuate now” without a source | The unsourced instruction is rejected. The shelter detail appears attributed to its publisher. |

## 7. Delivery sequence and definition of done

1. **Specify the contracts first.** Add the models section of `brief.py`, `miami.json`, `fixtures.json` and `test_brief.py` for A1–A8. Run the CLI with template output and mocked search before connecting providers.
2. **Integrate Tavily.** Implement config-driven searches, publisher and jurisdiction checks, date handling, caching and source cards.
3. **Integrate Claude.** Add structured multilingual output, citation validation, time limits and the deterministic fallback.
4. **Demo.** Write `fourforces/README.md`, add the row to the repo README, run the Doral walkthrough live, show usage per run, and (stretch) serve the same brief over HTTP.

**Done** means A1–A8 pass with `uv run pytest -q fourforces`, a reviewer can trace each displayed finding to its source and time, and a Miami-Dade resident can distinguish a reported hazard, a search with no match and an unavailable search in their selected language.

Orginal file structure

```
├── __pycache__
│   └── app.cpython-314.pyc
├── adapters
│   ├── __init__.py
│   ├── __pycache__
│   ├── air
│   ├── base.py
│   ├── fire
│   ├── land
│   ├── nws.py
│   └── water
├── AGENTS.md
├── app.py
├── cities
│   ├── _template.yaml
│   └── miami.yaml
├── core
│   ├── __init__.py
│   ├── __pycache__
│   ├── arcgis.py
│   ├── auth.py
│   ├── city.py
│   ├── http.py
│   ├── schema.py
│   └── sentry.py
├── DELIVERY.md
├── demo
│   ├── __init__.py
│   ├── __pycache__
│   ├── demo_mode.py
│   ├── images
│   └── sources.yaml
├── deploy
│   └── huggingface-space-README.md
├── DEPLOY.md
├── detect
│   ├── __init__.py
│   ├── __pycache__
│   ├── grok.py
│   └── messages.py
├── Dockerfile
├── docs
│   ├── DEMO.md
│   ├── RESEARCH_PRD.md
│   └── RESEARCH_SDD.md
├── forces
│   ├── __init__.py
│   ├── __pycache__
│   ├── air.py
│   ├── base.py
│   ├── engine.py
│   ├── fire.py
│   ├── land.py
│   └── water.py
├── LICENSE
├── MEMORY.md
├── PLAN.md
├── pytest.ini
├── README.md
├── render.yaml
├── requirements.in
├── requirements.txt
├── research
│   ├── __init__.py
│   ├── __pycache__
│   ├── brief.py
│   ├── contracts.py
│   └── evidence.py
├── ROADMAP.md
├── scripts
│   ├── __init__.py
│   ├── check_feeds.py
│   ├── classify_image.py
│   └── record_demo.py
├── skills
│   └── fourforces-watch
├── tests
│   ├── __pycache__
│   ├── conftest.py
│   ├── fixtures
│   ├── test_air.py
│   ├── test_arcgis.py
│   ├── test_auth.py
│   ├── test_core.py
│   ├── test_dashboard.py
│   ├── test_fire.py
│   ├── test_grok.py
│   ├── test_land.py
│   ├── test_refresh.py
│   ├── test_research_contracts.py
│   ├── test_research.py
│   ├── test_sentry.py
│   ├── test_upstream.py
│   └── test_water.py
├── TO-DO.md
└── web
    ├── app.js
    ├── index.html
    ├── login.html
    └── style.css
```

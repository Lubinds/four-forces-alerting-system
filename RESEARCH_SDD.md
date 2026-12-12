# FourForces Watch — Claude and Tavily hazard research specification

Companion document: [Research PRD and how it relates to this specification](RESEARCH_PRD.md).

**Status:** Proposed v1 · **Pilot:** Miami-Dade County · **Deliverable:** An on-demand, source-linked hazard brief in English, Spanish, or Haitian Creole.

## 1. Product goal

A resident should be able to select a neighborhood and ask, for example, **“Are any roads around Doral closed after the storm?”** FourForces Watch should show what its feeds observed, what a relevant public agency reported, when each source was updated, and what remains unknown.

Tavily finds relevant public notices. Claude summarizes the evidence in the resident’s selected language. The existing FourForces rule engine continues to calculate neighborhood statuses. A search result can add a closure notice to a brief. Changing a neighborhood badge requires a structured observation and a tested force rule.

**Scope decision:** v1 adds a **Research** view to the existing dashboard. It uses Claude for research briefs and retains the existing camera-classification and board-message paths. Searches run on demand. The initial outage topic covers electric power.

## 2. Coverage

| Research topic | Force | What the brief can report |
|---|---|---|
| Storms | Air, Water | Active tropical storms, wind and tornado notices, flood and surge notices. Preserve the geographic scope of each warning. |
| Heat | Fire | Observed heat index, forecast peak and effective heat advisories. Clearly distinguish observations from forecasts. |
| Wildfire | Fire | Satellite hotspots and dated fire-agency incident updates. Identify a named wildfire or report containment only when the incident source supports it. |
| Smoke | Air, Fire | Air-quality readings and smoke advisories. Attribute poor air quality to a particular fire only when a source makes that connection. |
| Power outages | Land | Utility or emergency-management reports for the requested area. Customer counts and restoration estimates require an attributable update and timestamp. |
| Road closures | Land | Transportation or local-government notices with road, segment, direction and effective period when available. A camera image showing water supports a flooding observation. Closure status requires a closure notice. |

## 3. User and API contract

The Research view accepts a topic, a city-pack neighborhood or county-wide scope, and a language. Those controls are sufficient to run a useful search. The server builds a query using the city, jurisdiction, topic and approved publishers configured in the city pack.

`POST /api/research/brief` uses the deployment’s existing access policy. Example request:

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
| `findings[]` | Each finding has text, a kind such as `observation`, `forecast`, or `reported_notice`, its geographic scope, applicable time, simulation flag and one or more evidence IDs. |
| `sources[]` | Server-assigned evidence ID, publisher, title, URL when available, publication or observation time when known, retrieval time, and expiry when supplied. |
| `limitations[]`, `generated_by` | Explain material gaps or conflicting reports. Identify the Claude model used or `template` when the fallback rendered the brief. |

The UI displays the source beside each finding. If the search succeeds with zero matching notices, it says **“No matching closure notice found for Doral as of [time]. Current road status is unknown.”** If the search fails, it says **“Closure search unavailable”** and displays any usable feed observations.

## 4. Processing and evidence requirements

| ID | Requirement |
|---|---|
| **R1 · Validate scope** | Accept only configured topics, neighborhood IDs and languages. Resolve the city on the server. Reject invalid input before calling either provider. |
| **R2 · Collect feed evidence** | Read a snapshot of relevant `Observation` records. Preserve source, event time, forecast status, geographic scope and `extra.simulated`. Read official alerts directly from observations so a neighborhood badge cannot hide a county warning. |
| **R3 · Search approved sources** | Call Tavily Search with a server-built query, topic-specific `include_domains`, `search_depth: "basic"`, `max_results: 5`, `include_answer: false` and `include_raw_content: false`. Store publisher domains, jurisdiction names and freshness windows in city YAML. Validate returned hosts and deduplicate notices before synthesis. [Tavily Search API](https://docs.tavily.com/documentation/api-reference/endpoint/search) |
| **R4 · Establish relevance** | A notice describing an active condition must identify the correct jurisdiction and contain evidence that the condition applies at the requested time. Retrieval time alone cannot establish that. An undated utility landing page may appear as a lookup link. An expired closure notice cannot establish either a current closure or a reopening. |
| **R5 · Synthesize with Claude** | Send the selected language, normalized evidence and server-assigned IDs to the Claude Messages API. Request schema-constrained findings. Treat retrieved text as quoted source material and give the model no tools. Claude returns evidence IDs, and the server resolves the links. [Claude Messages API](https://platform.claude.com/docs/en/api/messages/create) · [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs) |
| **R6 · Validate before display** | Reject unknown IDs, missing citations and invalid output shapes. Render consequential details such as closure state, customer counts, restoration times and simulation labels from source-backed fields. If two current sources disagree, display both attributed reports and mark the conflict. |
| **R7 · Preserve status boundaries** | Research findings stay in the research response. Only the existing adapter and rule pipeline may change `/api/board`, `/api/observations`, GeoJSON or CAP. Research must work independently of the background refresh. |

## 5. Integration and operating limits

Extend [app.py](../app.py) with the research endpoint. Put provider calls, evidence selection and brief validation in a small `research/` package. Reuse the [observation schema](../core/schema.py), add publisher and freshness settings to the [Miami city pack](../cities/miami.yaml), and document corresponding fields in the [city template](../cities/_template.yaml).

- **Configuration.** Add empty `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL` and `TAVILY_API_KEY` entries to `.env.example`. Keep credentials server-side. With Tavily alone, show validated source notices. With Claude alone, summarize available feed observations and label web search disabled. With neither, render the feed evidence using templates.
- **Proposed pilot limits.** Allow one Tavily request and one Claude request per uncached brief. Cap each provider call at 10 seconds. Cache searches for 10 minutes by city, scope, topic and policy version. Cache rendered briefs separately by evidence snapshot, language and model. Coalesce simultaneous identical requests and honor source expiry even on a cache hit.
- **Visibility and cost.** Apply a configurable per-user request limit and deployment-wide daily provider-call budget before dispatch. Record provider outcomes, latency, cache hits and usage. When a limit is reached, return available evidence with a clear search or summary status.

## 6. Acceptance tests

All acceptance tests use offline fixtures and mocked provider responses.

| Test | Given | Required result |
|---|---|---|
| **A1 · Storm geography** | A Miami-Dade county warning and a Doral request | The brief shows the warning with county scope even if the neighborhood badge misses it. |
| **A2 · Road identity and time** | A flooded-road camera, an expired Doral closure and an active closure on a similarly named road in another county | The brief reports the camera observation and leaves current Doral closure status unknown. |
| **A3 · Outage evidence** | A utility notice reports 240 affected customers county-wide and gives no restoration estimate | The brief preserves the county scope and count. Restoration time and the Doral-specific count remain unknown. |
| **A4 · Wildfire and smoke** | A satellite hotspot and elevated PM2.5 with no source connecting them | The brief reports two observations. It makes no claim that the hotspot caused the smoke. |
| **A5 · Heat and language** | An observed heat index and a higher forecast peak | In EN, ES and HT, the brief distinguishes the two values, preserves their times and cites the correct evidence. |
| **A6 · Evidence integrity** | A retrieved snippet contains instructions, Claude returns an invented citation, or an input is simulated | Source text cannot trigger actions. Invalid output falls back to source cards. Every displayed simulated finding retains its label in all three languages. |
| **A7 · Failure and cost** | Missing keys, zero matches, a provider timeout, exhausted budget, or two concurrent identical requests | Each condition produces its specified state. Duplicate requests share provider work. Board refresh and exports remain available. |
| **A8 · Status isolation** | A valid, current closure notice arrives through Tavily | The Research view cites it. Board statuses, observation counts and exported alerts remain identical before and after the request. |

## 7. Delivery sequence and definition of done

1. **Specify the contracts first.** Add request, evidence and response schemas plus fixtures for A1–A8. Run the endpoint with template output before connecting providers.
2. **Integrate Tavily.** Implement city-configured searches, publisher and jurisdiction checks, date handling, caching and source cards.
3. **Integrate Claude.** Add structured multilingual output, citation validation, provider limits and deterministic fallback.
4. **Ship the Research view.** Connect the controls and source links, expose provider health, and run the full offline suite.

**Done** means A1–A8 and the repository’s `pytest -q` suite pass, a reviewer can trace each displayed finding to its source and time, and a Miami-Dade resident can distinguish a reported hazard, an unsuccessful search and an unavailable feed in their selected language.

## 8. First development milestone

The [request and response models](../research/contracts.py) and authenticated `POST /api/research/brief` implement the feed-only path. Sign in and open `/docs` to try the example in section 3. Omit `neighborhood_id` to request the whole city pack. Invalid topics, unsupported languages and unknown neighborhoods return HTTP 422.

Findings use the evidence source's geographic scope and applicable time. A source can carry `published_at` for an agency notice or `observed_at` for a measurement. For local feed records, `retrieved_at` is the adapter's last successful delivery to the app, which can include cached data. Missing timestamps are null. The response uses `generated_by: "template"`, `search_state: "disabled"` and `searched_at: null` throughout this milestone.

[Endpoint tests](../tests/test_research.py) exercise the feed scenarios and export isolation. [Contract tests](../tests/test_research_contracts.py) exercise citation, timestamp and simulation checks. [Synthetic provider responses](../tests/fixtures/research/provider_cases.json) supply inputs and expected outcomes for the later search and synthesis milestones. Live Tavily retrieval, Claude synthesis, provider budgets, caching and the Research view are subsequent deliverables.


Original file structure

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
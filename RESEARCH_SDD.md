# FourForces Watch technical specification

[Product requirements](RESEARCH_PRD.md) · [Delivery plan](TODO.md) · [Local setup](fourforces/README.md#setup)

Sections 1–6 describe the Miami-Dade pilot. [Section 7](#7-flood-map-design) covers live NWS warnings, the Water controls and the [map acceptance tests](#map-acceptance-tests).

## 1. Product goal

A resident can request a source-linked hazard brief or board for a Miami-Dade area in English or Spanish. The application searches on demand, validates the evidence and can ask Claude for a structured summary. The model receives no tools. Code resolves every citation to a known source. The interface preserves uncertainty and states that the product is a summary of public sources.

## 2. Coverage

The element filter groups topics by the `forces` array in [miami.json](fourforces/miami.json). A full board lists each topic once under its first element. A filtered board includes every topic carrying the selected element, including secondary memberships.

| Research topic | Force | What the brief can report |
|---|---|---|
| Storms | Air | Active tropical storms, wind, thunderstorm and tornado notices. Surge and flood notices belong to the Water topics. Preserve the geographic scope of each warning. |
| Heat | Fire | Observed heat index, forecast peak and effective heat advisories. Clearly distinguish observations from forecasts. |
| Wildfire | Fire | Dated fire-agency incident updates. Identify a named wildfire or report containment only when the incident source supports it. |
| Smoke | Air | Air-quality readings and smoke advisories. Attribute poor air quality to a particular fire only when a source makes that connection. |
| Power outages | Land | Utility or emergency-management reports for the requested area. Customer counts and restoration estimates require an attributable update and timestamp. |
| Road closures | Land | Transportation or local-government notices with road, segment, direction and effective period when available. A news report of flooding supports a flooding report. Closure status requires a closure notice. |
| Coastal flooding & storm surge | Water | NWS coastal flood statements, advisories, watches and warnings, storm surge watches and warnings, and reports of king-tide flooding. Preserve the notice type, time window and affected shoreline. |
| Rain & flash floods | Water | NWS flood and flash flood advisories, statements, watches and warnings. Preserve the notice type, time window and affected area. |
| Street flood | Land | Reports of flooded streets from NWS storm reports and the news. No NWS warnings: those belong to the Water topics. |
| Boil water | Water | Precautionary boil water notices from the county, utilities (North Miami, North Miami Beach) or the Department of Health, including the area served and when the notice was rescinded. |
| Beach water quality | Water | DOH-Miami-Dade swim advisories (enterococcus) and sargassum updates. A later notice that lifts an advisory sets the current status. |
| Rip currents | Water | NWS Rip Current Statements, High Surf and Beach Hazards alerts for the coast. Preserve the alert window and the coastal zones. Link the NWS Miami surf zone forecast and Ocean Rescue. |

## 3. Interface and contract

### Web app

Run `uv run fourforces/app.py` from the repo root. The standard-library HTTP server binds to `127.0.0.1:8000` by default. The [single page](fourforces/web/index.html) loads [app.js](fourforces/web/app.js), vendored Leaflet and OpenStreetMap tiles.

| Request | Behavior |
|---|---|
| `GET /api/config` | County name, areas with point coordinates, topic memberships, labels, symbols and provider presence flags. |
| `GET /api/flood-warnings` | County NWS notices, drawable inland and coastal features, and feed status. |
| `GET /api/flood-zones?county=broward&bbox=west,south,east,north` | Bounded FEMA NFHL GeoJSON for the chosen county and viewport. |
| `GET /api/flood-panels?county=broward&point=-80.141,26.121` | Effective FEMA FIRM panels intersecting the selected point in the chosen county. |
| `GET /api/brief?topic=storms&area=doral&lang=en` | One brief. The server streams `step` events followed by `result` or `error`. The demo can bypass the cache with `fresh=1`. |
| `GET /api/board?area=doral&lang=es&force=water` | Search only the selected element's topics. Stream `topic` progress with a filtered total, then `result` or `error`. Omit `force` for all topics. |

The page opens on the area landing ([redesign](docs/redesign/8-summary.md)): choosing a place reads only `/api/flood-warnings`, `/api/storm-reports`, `/api/tide-gauges` and `/api/firms` to fill one line per element, with no Tavily or Claude call. `/api/tide-gauges` serves the ten NWS gauges that have an official flood stage, with the NWS's own category, from one cached request; `web/area-readings.mjs` decides which gauge or detection is near enough ([rules](docs/redesign/9-readings-proposal.md)). The feeds load independently: a slow or failed one affects only its own lines, and lines update in place so their buttons and keyboard focus are kept. **Search sources** on a line calls `/api/board` for that element; topic chips then filter the loaded board in the browser. `/api/brief` is reached from shared `run=brief` links and the demo. The last place is kept in `localStorage` as a known `county:area` pair.

The web API uses Server-Sent Events for brief and board requests. A successful result contains structured `data` and escaped `html`. A board contains its scope, area, language, generation time, topic memberships and a `briefs` dictionary keyed by topic. A failed topic can be marked unavailable while the other topics complete.

Page links accept `county`, `area`, `topic`, `lang` and `force`. The default county is `miami-dade`. Omit the area in a brief or board call for the whole selected county. Miami-Dade area links still work and map markers select the local scope. An enabled FEMA layer makes a separate query as the viewport changes. Selecting Water checks the NWS feed.

### CLI and Python

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es
uv run fourforces/brief.py --topic heat --lang en --json
uv run fourforces/brief.py --topic storms --no-claude
uv run fourforces/brief.py --board --area doral --lang es --html board.html
```

From the repo root, import `brief` and `board` from `fourforces.brief`. The CLI board runs all topics. The web app applies the requested element before calling `board()`.

### Brief response

| Response field | Contract |
|---|---|
| `scope`, `topic`, `language` | Echo the resolved location, topic and language. A county-wide notice retains its county-wide label. |
| `generated_at`, `searched_at`, `cached` | UTC timestamps and cache status. Serving a cached brief preserves its original search time. |
| `search_state` | `matched`, `no_match`, `unavailable`, or `disabled`. Zero results and a failed search have distinct meanings. |
| `findings[]` | Each finding has text, a kind such as `observation`, `forecast`, or `reported_notice`, its geographic scope, applicable time and one or more evidence IDs. |
| `sources[]` | Code-assigned evidence ID, publisher, title, URL, publication time when known, retrieval time, and expiry when the notice states one. |
| `limitations[]`, `generated_by` | Explain material gaps or conflicting reports. Identify the Claude model used, or `template` when the fallback rendered the brief. |
| `usage` | Provider-specific latency, credits, token counts, cache hits or error information when available. |

`matched` can represent available sources without a generated summary. The UI labels those results **Sources found**. A successful search with no relevant evidence yields `no_match`. A failed search yields `unavailable` unless eligible NWS evidence supports the brief. Both leave current conditions uncertain. The CLI uses `disabled` for `--no-web`.

## 4. Processing and evidence requirements

| ID | Requirement |
|---|---|
| R1 · Validate scope | Accept only configured topic, area, language and board element values. Validate before provider calls. Keep county-wide evidence labeled at county scope. |
| R2 · Search approved sources | Build a query under 400 characters. Use `TavilyClient.search` with topic-specific `include_domains`, `search_depth="advanced"`, `max_results=5`, `include_answer=False`, `include_raw_content=False` and `include_usage=True`. Apply configured `topic` and `time_range`. Verify returned hosts, excluded hosts, path prefixes, timestamps and duplicates before synthesis. Invalid keys, exhausted credits and timeouts are failures. |
| R2b · NWS alerts | For storms, heat, wildfire, smoke, coastal flooding and rip currents, briefs request active alerts for the selected point or filter Florida alerts by county name. Briefs keep alert properties and cap the resulting NWS sources at five. The county flood fetcher keeps the full matching GeoJSON features. |
| R3 · Relevance | Check jurisdiction and the effective time of each notice. Retrieval time alone cannot establish a current condition. Undated sources are lookup links only. An expired closure establishes neither closure nor reopening. A report of flooding cannot establish road closure. |
| R4 · Synthesis | Supply language, normalized evidence and code-assigned IDs to Claude. Request structured output and treat retrieved text as quoted evidence. Claude has no tools. The app resolves citation links. |
| R5 · Validate output | Reject unknown IDs, missing citations or invalid output shapes. Fall back to source cards when synthesis fails. Preserve conflicting reports with attribution. A completed summary with no relevant findings yields `no_match`. |
| R6 · Inform, never alert | Keep the public-source disclaimer. Drop unsupported safety instructions in English and Spanish. Attribute instructions to the source that issued them. |
| R7 · Untrusted input | Strip control and bidirectional override characters, escape markup and delimit evidence JSON safely. Match allowed paths by whole segment, permit only HTTP(S) links and reject invented contact details. Treat saved replays as untrusted. Keep credentials server-side. |

Follow the [Tavily SDK skill](.agents/skills/tavily-sdk/SKILL.md) and its [search reference](.agents/skills/tavily-sdk/references/search.md) before changing provider code.

## 5. Code layout and operating limits

Follow [AGENTS.md](AGENTS.md). Keep one Python class per file. Import the shared `keys` module for credential access.

| Location | Responsibility |
|---|---|
| [app.py](fourforces/app.py) and [web/](fourforces/web/) | Local server, static file allowlist, event streams, controls, map markers and result views |
| [brief.py](fourforces/brief.py) | Scope, provider calls, validation, synthesis, rendering, concurrent boards and CLI |
| [models/](fourforces/models/) | Separate `Brief`, `Finding` and `Source` dataclasses |
| [miami.json](fourforces/miami.json), [broward.json](fourforces/broward.json), [counties.py](fourforces/counties.py) | County registry, areas, publishers, freshness windows, NWS events, topics and links |
| [keys.py](fourforces/keys.py) and [file_cache.py](fourforces/file_cache.py) | Startup configuration and the thread-safe local file cache |
| [fakes/](fourforces/fakes/), [fixtures.json](fourforces/fixtures.json) and [conftest.py](fourforces/conftest.py) | Offline provider doubles, dated evidence and NWS isolation |
| [test_brief.py](fourforces/test_brief.py), [test_app.py](fourforces/test_app.py) and [test_examples.py](fourforces/test_examples.py) | Evidence rules, reports, streams, element filtering and documented examples |

- **Credentials.** `keys.load()` reads the repo's ignored `.env`. The web app requires `TAVILY_API_KEY` for live searches and uses `ANTHROPIC_API_KEY` when available. The CLI accepts `--no-claude` for source cards. Its `--model` flag overrides `ANTHROPIC_MODEL` and the default `claude-sonnet-5-5`. Never print credentials.
- **Calls.** An uncached topic makes one advanced Tavily search and, when configured and supported by evidence, one Claude synthesis request. The timeouts are 20 and 60 seconds respectively. Eligible topics also check NWS. Report actual usage, latency, cache hits and provider failures.
- **Caching.** [FileCache](fourforces/file_cache.py) uses a 10-minute window in the ignored `fourforces/.cache.json`. Search keys include the county configuration ID, area or whole-county scope, topic and policy hash. Synthesis keys use the evidence snapshot, county, area, topic, prompt, language and model. NWS uses county identifiers and zone metadata, area ID and point. Keep original search times and recheck expiry on cache hits. Failed searches are never cached.
- **Map.** The browser loads scripts from the server and allows OpenStreetMap tile images. A CSS filter mutes the tiles, and the map stays light in both themes. Overlays keep their light-theme colors, and in dark mode the legend samples sit on a light chip that matches the map. Keyed muted basemaps (such as CARTO) were not used, because their keys would appear in browser tile requests. Marker colors describe the last search per area and element. Each label also reports the outcome in words. Static HTML reports keep external map links and load no scripts.

## 6. Acceptance tests

Run `uv sync` once, then `uv run pytest -q fourforces`. The tests use provider doubles and local HTTP servers. [CI](.github/workflows/ci.yml) also replays the saved brief and board on Python 3.11 and 3.13.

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

## 7. Flood map design

**M1 complete.** Each Water switch has a separate [WaterLayer](fourforces/web/water-layer.mjs) and Leaflet GeoJSON group. Both sit below the area markers. Inland notices use solid lines and coastal notices use dashed lines. The page displays update times in Miami time. Leaving Water removes both groups from the map while retaining each switch's preference.

The app applies the county response to both layers. A9 also injects [test polygons](fourforces/fakes/water_layers.json) into the browser and verifies that independent layer failures leave the other overlay intact.

### Planned map layers

The original structured-feed priority and effort baseline was: NOAA Tides & Currents (3–5 h), USGS Water Data (4–6 h), then NASA FIRMS (3–5 h). These estimates assume suitable access and county coverage. See the [source roadmap](RESEARCH_OSINT_SOURCES.md#delivery-priority-and-estimated-completion) and [NOAA steps N1.1–N1.7](NOAA_IMPLEMENTATION_PLAN.md) for proposed contracts, dependencies and acceptance criteria. NOAA Q1–Q4 now provide observed levels through `/api/noaa-water?county=` and upcoming high/low astronomical tides through the independent `/api/noaa-tides?county=` endpoint at both coastal stations. Each source has its own cache and failure state; predictions never delay observations. NOAA appears only when the dedicated Water → NOAA tides & water levels map sub-item is selected, and that choice starts no searched brief. USGS surface-water observations are now delivered through `/api/usgs-water?county=` and the opt-in Water → USGS water levels & flow sub-item; NASA FIRMS is now delivered through `/api/firms?county=` and the opt-in Fire → NASA satellite detections sub-item. See the [USGS contract and data flow](USGS_IMPLEMENTATION_PLAN.md#api-and-data-contract) for identity, unit/reference, time and cache policies. The implemented contract and cache/freshness rules are recorded in the NOAA plan.

```mermaid
flowchart TD
    C["Miami-Dade and Broward<br/>One map, area markers choose the county"] --> W["M1 · On-map Layers panel"]
    W --> N["M2 · NWS notices"]
    W --> F["M3 · FEMA zones"]
    W --> S["M6 · Street reports"]
    N --> V{"Current notice with valid geometry?"}
    V -- Yes --> A["Warning boundary and expiry"]
    V -- "Current but no boundary" --> T["Text with source and scope"]
    V -- "Expired or cancelled" --> X["Remove from active view"]
    F --> R["M4 · Zone code, effective date and legend"]
    S --> P{"Fresh and precisely located?"}
    P -- Yes --> O["Dated observation marker or segment"]
    P -- "Fresh but ambiguous" --> T
    P -- Stale --> X
    A --> M["Separate Leaflet layers on OpenStreetMap"]
    R --> M
    O --> M
```

**M1 · Layer controls.** The map's **Layers** disclosure lists each element's topic chips. Each map layer belongs to one chip: choosing the element shows all its layers, and choosing a chip shows only that chip's layer. Air's Storms and Smoke chips, Water's Rip current chip, and Fire's Heat and Wildfire chips draw their NWS notice areas from the same county alert feed as Water's outlines. Water's Beach water quality chip pins the Department of Health's public Healthy Beaches sampling-site layer (`/api/beach-sites`, refreshed daily); that layer has no results, so pins link to each site's results page. Boil water has no map feed: the server adds `places` to each boil-water brief (the county's areas named in a finding, longest name first, reading order kept), and the page pins them as approximate dashed rings. Closing the panel leaves enabled layers visible. Pressing Escape closes it and returns focus to **Layers**. Keep the area, zoom, language and current brief stable. Hide Water overlays on leaving the element. Loading geographic data must not initiate a Tavily search or Claude summary. Choosing an element fetches that element's whole board once; its topic chips narrow the loaded board locally and never search. Keep layer visibility and fetch status independent of `search_state`. Show the last successful update and distinguish loading, available, empty, missing coverage, stale and unavailable. A failed layer must leave unrelated layers and the brief usable.

**M2.1–M2.3 · County warning data.** `fetch_county_flood_alerts(city)` requests Florida GeoJSON. County matching uses the official SAME code, with configured zone codes and county names as fallbacks when SAME codes are absent. It retains the original event name and regional scope. [County fetcher](fourforces/brief.py) · [NWS geolocation guide](https://www.weather.gov/media/documentation/docs/NWS_Geolocation.pdf)

The selector uses the flood and storm surge events configured for `storms` and `coastal_flooding`. It deduplicates by official alert ID, honors cancellation and update references and removes expired notices. When an alert provides both times, the earliest of `ends` and `expires` controls display eligibility. The stated event end remains available separately.

The result contains two feature collections under `layers` and a `notices` list with an ID, event, layer, area, headline, source link, end time, expiry and `hasGeometry`. Shapely checks polygon topology after coordinate and ring checks. Valid holes and multipart boundaries are preserved. A notice with missing or invalid geometry stays in the text list. [Warning selection and validation](fourforces/flood_alerts.py)

**M2.4–M2.6 · App integration.** `GET /api/flood-warnings` shares a 60-second successful snapshot across tabs, filters expired notices on every read, and retries failed upstream requests after 30 seconds. With a successful snapshot less than ten minutes old, a failed refresh returns `stale` with unexpired notice text and no shapes. Without a recent snapshot, the route returns HTTP 503 and `unavailable`. A successful empty result returns HTTP 200 and `ok`.

Water polls the local endpoint while selected and removes expired notices between refreshes. The switches control inland and coastal shapes separately, and both popups and the text list link to the official NWS notice. The endpoint uses NWS independently of the Tavily and Claude search routes.

**M3 · Risk zones.** The map queries FEMA's effective NFHL hazard layer 28 by county FIPS and viewport. It validates geometry and keeps the zone code, flood area ID, and study identifier. A visible FEMA overlay refreshes when the five-minute viewport cache expires. The 350-feature and 8 MiB limits can produce a partial result or a zoom prompt. Simplified shapes are for map display. [FEMA hazard layer](https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28)

Opening a zone popup queries the FIRM panel layer at the clicked point. Keyboard selection uses a point inside the polygon. The popup displays the published `FIRM_PAN` and `EFF_DATE` for each matching panel. Dates are rendered without a time-zone shift. Empty, unknown and unavailable panel data have distinct messages. [FEMA FIRM panel layer](https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/3) · [FIRM database reference](https://www.fema.gov/sites/default/files/documents/fema_rm-firm-database-technical-reference-nov-2024.pdf#page=51)

**M4 · Zone colors and legend.** Both counties use the same bilingual labels and theme-specific colors. The map, legend and popups share one zone classification. (Before M4.5 it also labeled shaded, unshaded and other Zone X, D, unmapped and unrecognized zones; those are no longer shown.) FEMA polygons are patterned below the independently controlled NWS warning outlines. **Default overview (M4.3):** FEMA draws layer 28 only at street scale, so the county view shows a server-built snapshot of the high-risk zones (`SFHA_TF = 'T'`, families A and V). Zones are simplified to about 150 m and repaired where simplification crossed edges. Drawing all 2,367 zones looked crowded, so the overview keeps zones of about 1 km² or more and merges each family into one smoothed blue shape (M4.4). On December 19 that was 151 of 982 Miami-Dade zones and 65 of 1,385 Broward zones, keeping 95% and 66% of the high-risk area in 64 KB and 33 KB. A Climate Central–style shading by city was also prototyped and set aside. The snapshot is saved to disk and rebuilt weekly. Zooming in switches to detailed A and V zones; moderate, minimal, undetermined, unmapped and unrecognized zones are filtered out of the FEMA query and legend. Open-water symbology from the initial M4.5 implementation was later removed at the user's request; the current map and legend show only A and V families. Polygons that FEMA's simplification makes self-intersecting are repaired rather than reported as partial coverage. [FEMA zone definitions](https://www.fema.gov/about/glossary/flood-zones)

**M5 · County selection.** One map shows both counties. Choosing an area marker selects its county, and the CLI's `--county` option uses the same server-side registry. Existing links and CLI commands default to Miami-Dade. The selected county scopes searches, briefs and publisher policy. The map layers (NWS notices, FEMA zones, street reports and closures) load both counties at once and say when only one county could be refreshed. The element filter sits in the Layers panel as a row of buttons. Area searches add the selected municipality's domains. Regional search hits that name only the other configured county are excluded, and NWS alerts retain the areas named by the publisher. Choosing a marker in the other county during a search cancels it, closes the previous browser stream and clears its result and marker state. In-flight server work may finish in its original county cache.

**M6 · Street observations.** Verify each county's data access, timestamps, update cadence, reuse terms and geographic precision. Require a source and observation time. Map only fresh, verifiable points or segments within the stated jurisdiction. Deduplicate repeated observations, keep ambiguous locations in text and remove expired reports from the current layer. Keep conflicting evidence attributed and evaluate closures separately under R3. The first source check found street names in NWS report remarks and coarse raw coordinates in both counties. Validate the road or intersection before drawing a pin. [Street flood source verification](RESEARCH_STREET_FLOOD_SOURCES.md)

**M6.3 · Ingestion.** The keyless `GET /api/storm-reports` endpoint reads Flood, Flash Flood and Coastal Flood point reports from the NOAA 72-hour layer for the NWS Miami office in Florida. Each record carries the publisher, ArcGIS source ID, layer link, event time, GIS file and ingest times when supplied, raw point, locality and remarks. The response's `retrievedAt` records the last successful fetch. ArcGIS source IDs identify provider rows. M6.4 resolves counties and streets and establishes observation identity across repeated products. [NOAA layer schema](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2)

The app shares one on-demand snapshot across requests. It checks again after five minutes and retries failures after one minute. A failed refresh can return the previous snapshot as `stale` for up to 30 minutes from its last successful retrieval. A cold or prolonged outage returns HTTP 503. A successful empty query returns HTTP 200 with `status: "ok"` and an empty report list. NOAA service errors and truncated responses trigger the outage path. The cache intervals govern fetches and fallback snapshots. Observation display age is handled separately from cache age.

**M6.4 · County view.** `GET /api/storm-reports?county=miami-dade|broward` adds `county`, `reports`, `unassigned` and `locationStatus` to the office-wide response. The office-wide response without `county` is unchanged. Each county record carries `sourceIds`, `mappedPoint` and its own `locationStatus`:

| Record status | Meaning |
|---|---|
| `located` | Census confirms one junction inside the county. `mappedPoint` holds the derived pin; the raw NWS point stays in `geometry`. |
| `text` | The county is known but the report names no unique junction. |
| `unavailable` | The Census road lookup failed for a report that names one junction. |
| `uncertain` | The rounded point spans the county line. The record is unassigned. |
| `conflict` | The named junction lies outside the county the source point allows. The record is unassigned. |
| `missing` | No usable source point. The record is unassigned. |

The response's `locationStatus` is `ok`, `partial` when any road lookup failed, or `unavailable` when Census county boundaries could not be loaded. In that case every report is returned unassigned as text, including reports outside both counties. After the first failed road lookup in a request, later reports skip the lookup rather than wait on further timeouts. Repeat products and NWS corrections of one observation appear once, with every source ID and any differing text in `alternateRemarks`.

**M6.5 · Freshness and time.** The county view returns current reports only. A Flood or Flash Flood report leaves the current layer 6 hours after its NWS event time (`observedAt`); a Coastal Flood report leaves after 12 hours. Six hours matches the upper end of a typical flash flood warning, and 12 hours covers two tide cycles. These are product rules, not NWS durations: NWS gives no end time for a report. Retrieval, GIS file and ingest times never extend a report. Each county record carries `expiresAt`, and the map removes it at that time even when no refresh arrives. The response adds `checkedAt`, `agedCount` and `futureCount`. Both counts cover only the records in that county view, after county assignment and merging, so a merged repeat counts once. `futureCount` covers reports dated more than 10 minutes ahead or without a time zone. Browser and API tests replay the June 2024 archive offline through [`fakes/storm_archive.py`](fourforces/fakes/storm_archive.py), relative to the test clock. The office-wide response keeps every report the NOAA layer returns.

Popups and the text list show the NWS event time in Eastern time, labeled as the NWS event time. Remarks are shown verbatim, so a time the source states itself, such as Weston's "5:30PM", stays visible and is never parsed into a second timestamp.

**M6.5 · Street layer states.** The **Street reports** switch status and the list heading share one state. Every state except off and loading also shows the last NWS update (`retrievedAt`, never the check time) and the coverage note: NWS reports are preliminary and sparse, and road closures are checked separately.

| State | When | Wording |
|---|---|---|
| Off | Switch off | Off |
| Loading | First request for the county | Loading… |
| Available | Current reports | Pin and list counts |
| Empty | No current reports | "No recent NWS reports for {county}. This does not mean there is no flooding." |
| Partial | `locationStatus` partial or unavailable | Counts, plus why some or all reports are text only |
| Stale | Server `stale`, or a failed refresh within 30 minutes of the last good one | "Out of date", the last reports and why they may be incomplete |
| Unavailable | No usable data, including the structured 503 | "Reports unavailable", plus that flooding may be occurring unreported |

Notes also count reports that aged out and reports left out for an unusable time.

### Data shared by the layers

| Field group | Proposed behavior |
|---|---|
| Identity and scope | Stable source ID, layer type, selected county and original geographic scope. Keep separate identifiers for overlapping notices, zones and observations. |
| Evidence and time | Publisher, official or approved source link and retrieval time. Preserve the notice end time, dataset effective date or observation time according to layer type. Never substitute retrieval time for these fields. |
| Geometry | Validate geometry type, coordinate order and bounds before drawing. Retain polygon holes and multipart shapes. Omit unverifiable geometry and disclose the limitation. |
| Display and failure | Escape popup text and validate links under R7. Use an English and Spanish text equivalent for each visual cue. Scope failures to the affected layer and surface stale or incomplete coverage. |

Keep provider credentials behind the existing server boundary. Use only approved geographic sources. Verify data delivery against the current same-origin connection policy and tile allowlist before enabling any new source.

### Map acceptance tests

[A9–A13](fourforces/test_water_map.py) have headless Chrome cases at desktop and mobile widths. The same suite checks keyboard access to **Layers**, the Water shortcut, and dismissal in both counties. A11 has [FEMA API fixtures](fourforces/test_fema_zones.py). A12 exercises the legend in both counties, languages and themes. A13 also uses [CLI and evidence fixtures](fourforces/test_brief.py), [API fixtures](fourforces/test_app.py) and [NWS fixtures](fourforces/test_county_alerts.py). The [test instructions](fourforces/README.md#tests) cover the optional browser dependencies. A14 county, location, closure and street-map checks pass locally for both counties. On Dec 22, 2026, the full acceptance suite passed **471 tests on Python 3.11 and 471 on 3.13**; the browser module suite passed **40 tests**, and both offline demo replays passed. This includes A14. The user guide and demo notes now describe the current map controls and street/NASA map walkthrough. Remote GitHub CI awaits publication. See the dated [execution log](TODO.md#phase-4) and [M6.2 source reconciliation](RESEARCH_STREET_FLOOD_SOURCES.md#m62-source-qualification-reconciliation--december-22-2026).

| Case | Fixture or action | Expected result |
|---|---|---|
| A9 · M1 | Toggle a Water layer, change language, simulate one layer failure and leave Water | The view and area persist. A failed layer leaves other layers and briefs usable. Leaving Water hides its overlays. Paid provider call counts stay unchanged. |
| A10 · M2 | Supply an active flood polygon twice, a valid text-only notice, a cancellation, an expired cached event and a failed refresh | One current polygon appears with source and expiry. Text-only evidence stays visible. Cancellation and expiry remove active shapes. Failure is distinguishable from an empty response. |
| A11 · M3 | For both counties, load multipart zones, a hole, malformed coordinates, a later upstream revision, panel dates and missing coverage | Valid shapes and codes survive. Refresh replaces the earlier version. Popups show panel dates from the selected point. Partial coverage, empty results and outages have distinct states. |
| A12 · M4 | Overlap a warning and a mapped zone, include an unknown code and toggle each overlay | The legend, popup and text alternatives identify each layer and its dates. Unknown codes remain explicit. Toggling one layer preserves the other. |
| A13 · M5 | Choose the other county's marker during a request, reuse an area name, open an old link, supply an invalid county and a regional notice | No cross-county results or cache collisions. Old links retain Miami-Dade. Invalid scope stops before retrieval. Regional evidence retains the publisher's scope. |
| A14 · M6 | Submit the same report twice, an ambiguous road, a stale report, an undated report and a separate closure notice | Only the fresh, located report maps once. A closure appears only for the matching official segment, direction and time. |

For each phase, use offline fixtures for provider and geometry cases. Check the single-page controls, source links and legend with a keyboard, in both languages, in light and dark themes and at mobile and desktop widths. Record progress in the [delivery checklist](TODO.md#phase-1).


## NASA FIRMS adapter

`firms_detections.py` handles bounded NASA area CSV queries, UTC acquisition times and validation. `firms_feed.py` contains the single `FirmsFeed` class. `keys.firms()` supplies `FIRMS_MAP_KEY`; its value and NASA's credential-bearing request URL stay server-side. Fixed product IDs are `VIIRS_NOAA20_NRT` and `VIIRS_NOAA21_NRT`. Two UTC calendar days cover a rolling 24-hour window; records expire by acquisition, never by retrieval. S-NPP is excluded following its published coverage end.

The adapter requests one regional box for both counties. It assigns centroids using the existing validated hourly Census polygon cache, without road lookups. Outside-county records are excluded; boundary ambiguity is returned as `unassigned`. A Census failure removes county attribution and pins. Exact observation identity includes product, acquisition time and centroid, so different satellites and overpasses remain distinct. Confidence is low/nominal/high, FRP is MW, and scan/track sizes remain km; no fire perimeter is inferred.

`GET /api/firms?county=miami-dade|broward` returns `county`, `source`, `configured`, `status`, `products`, `locationStatus`, `detections`, `unassigned`, `checkedAt`, `nextCheckAt` and `windowHours`. Product metadata contains status, last successful retrieval time, rate-limit and rejected/aged/duplicate counts. Detection fields include identity, product/satellite/instrument/version, coordinates, acquisition/expiry/retrieval time, confidence, FRP, pixel dimensions, day/night, stale flag and centroid county. Invalid counties return 400; valid requests return 200 with explicit `not_configured`, `empty`, `ok`, `partial`, `stale` or `unavailable` status, so HTTP success alone never implies usable detections.

A shared lock/cache prevents duplicate satellite fetches when both county endpoints load concurrently. Each product retains its own successful data and error state; failed products do not erase other products. Refresh is 15 minutes, ordinary retry five minutes, HTTP 429/401/403 retry one hour. Response size is capped at 4 MiB and 20,000 rows per product; requests time out at 12 seconds each. No errors containing the upstream request URL are serialized. Browser aging removes expired pins independently of upstream retrieval. Mobile popups scroll within the map; marker and popup identities survive ordinary refreshes.

```mermaid
flowchart LR
    A["Fire: NASA satellite detections"] --> B["Both county API views"]
    B --> C["One regional product cache"]
    C --> D["NOAA-20 / NOAA-21 CSV"]
    D --> E["Validate and retain past 24 h"]
    E --> F["Census centroid county assignment"]
    F --> G["County pins / explicit unassigned records"]
    G --> H["Bilingual age and quality display"]
```


### Approximate NASA pixel rendering

`web/firms-fire.mjs::pixelBounds` computes a small local tangent-plane rectangle from the validated centroid, `scanKm` and `trackKm`. With mean Earth radius `R = 6371.0088 km`, latitude half-span is `trackKm / (2R)` radians and longitude half-span is `scanKm / (2R cos(latitude))`. It accepts the same 0.001–10 km dimension bounds as the source adapter. Scan is drawn east/west and track north/south. FIRMS area CSV has no bearing/corners field, so the UI explicitly labels this north-aligned approximation. Geography is not scaled up for visibility or clipped at county lines.

The Leaflet overlay keeps one rectangle and keyboard-accessible centroid marker per observation ID. Rectangle clicks open the same bilingual details as the marker. The popup's zoom button closes the popup, fits the physical bounds at up to zoom 16 and returns focus to the marker. Opening NASA details closes the Layers panel. Valid data refreshes update rectangle bounds, styling and open details in place. Missing dimensions remove only the rectangle and disclose the missing footprint; stale records use lower opacity and a dashed edge. Expiry, removal and topic switching reconcile both representations. Different satellite observations remain separate; overlapping fill does not encode fire severity.

This is a browser rendering change: the county API, credentials, cache and Python production classes are unchanged. It introduces no additional source requests or dependencies.

```mermaid
flowchart LR
    A["County-assigned detection + scan/track km"] --> B{Valid dimensions?}
    B -->|Yes| C["Approximate bounds: shade + center marker"]
    B -->|No| D["Center marker + missing-size explanation"]
    C --> E["Click: bilingual detection details"]
    D --> E
    E --> F["Optional zoom to physical footprint"]
```

# FourForces Watch delivery plan

**Phase 4 local close-out complete** — Street-flood reports for Miami-Dade and Broward are ingested, located by county and junction, and deduplicated (M6.1–M6.4 done) and shown on the map through the **Street flood** topic in **Layers** (M6.5 done). Each report carries an official closure line, unknown with FDOT and county links until a closure source is approved (M6.6 done). A14 and the full local M6.7 regression and guide/demo close-out pass. Remote GitHub CI remains pending publication. Phase 3 passed all 28 A13 checks.

[Product requirements](RESEARCH_PRD.md#flood-map-requirements) · [Technical design](RESEARCH_SDD.md#planned-map-layers) · [Acceptance cases](RESEARCH_SDD.md#map-acceptance-tests) · [Run the current app](fourforces/README.md#4-web-app)

## Public-source data investigation

- [x] Review public-source intelligence candidates for both counties and document existing NWS use and source limitations. [OSINT review](RESEARCH_OSINT_SOURCES.md)
- [ ] Verify City of Miami 311 feed access, City-only coverage, timestamp semantics and reuse terms before proposing an integration. Broward crowdsourced reports are out of scope.
- [ ] If the feeds qualify, design attributed, time-limited observations and offline tests for incomplete coverage, stale data and uncertain locations.
- [x] Document structured formats for NWS, FEMA, NOAA CO-OPS, USGS and NASA FIRMS. [Source formats](RESEARCH_OSINT_SOURCES.md#structured-open-data-formats)
- [x] P1 · NOAA Q1–Q3 implemented: [timing and evidence](NOAA_IMPLEMENTATION_PLAN.md#q1q3-execution-log). Q1: 1 min 11 s vs 45 min target; Q2: 1 min 27 s vs 37.5 min; Q3: 3 min 37 s vs 52.5 min. Subtotal 6 min 15 s vs 135 min. Both coastal stations show dated, attributed observations with units, datum and quality. Focused checks: 22 Python/browser and 31 Node tests pass.
- [x] NOAA final regression/documentation close-out: 15:50:40–15:56:32 UTC, 5 min 52 s versus 60 min target (45–75 min allowance). Total Q1–Q3 release: 12 min 07 s versus 150–240 min estimate. Both Python versions pass 370 tests; 31 Node tests, both replays and live adapter/local endpoint checks pass. One class per new Python file verified.
- [ ] Confirm the new NOAA changes in GitHub CI after publication; current verification is local.
- [x] NOAA Q4 tide predictions complete for both counties: 16:02:14–16:15:55 UTC on December 20, 2026; **13 min 41 s actual vs 45–60 min ETA**, 38 min 49 s under the 52 min 30 s target. Independent prediction API/cache, bilingual high/low tide popups and mobile sizing delivered. Both Python versions pass 391 tests; 33 Node tests and both replays pass. [Execution log](NOAA_IMPLEMENTATION_PLAN.md#q4-execution-log)
- [x] P2 · USGS Water Data complete: [U1–U6 time log](USGS_IMPLEMENTATION_PLAN.md), **31 min 07 s actual vs 4–6 h ETA** (5 h target). U1 4:03; U2 4:27; U3 2:57; U4 5:18; U5 6:41; U6 7:41, including metadata-expiry correction/rechecks. Both Python versions pass 427 tests; 36 Node tests and both replays pass. Live/restarted local endpoints return 61 Miami-Dade and 18 Broward stations. Dedicated Water sub-item off by default, no paid searches, one class per Python file.
- [ ] Verify the new USGS changes in remote GitHub CI after publication; all current verification is local.
- [x] P3 · NASA FIRMS delivered for both counties: [F1–F6 contract/time log](FIRMS_IMPLEMENTATION_PLAN.md), original ETA 3–5 h (4 h target). F4 1:16 vs 40 min; F5 13:27 vs 52.5 min; F6 9 min 08 s vs 25 min (overlaps F5). F1–F3 have only a shared elapsed interval with an uninstrumented handoff/clock gap; no reliable active total. 470 tests pass on each Python version, 38 Node checks and both replays pass. Live endpoints and desktop/mobile views verified. Off-by-default Fire sub-item, both counties without municipality selection, no paid searches, one Python class per file.
- [x] NASA pixel footprints FP1–FP3 complete for both counties: [ETA/actuals](FIRMS_IMPLEMENTATION_PLAN.md#pixel-footprint-follow-up-fp1fp3), **17 min 19 s actual vs 45–70 min ETA** (57.5 min target). FP1 1:41 vs 20 min; FP2 14:15 vs 25 min; FP3 1 min 23 s vs 12.5 min. Shaded approximate scan/track rectangles, bilingual click details and zoom action; stale/expiry states and mobile panel dismissal verified. Both Python versions pass 471 tests; 40 Node tests pass; live desktop/mobile checks pass. Existing FEMA timer-test race stabilized without changing production behavior. One class per Python file preserved.
- [ ] Verify NASA FIRMS changes in remote GitHub CI after publication; current verification is local.

Estimates include a 30–60 minute source check for each integration. NWS alerts and FEMA risk zones are already integrated. [Priority rationale and assumptions](RESEARCH_OSINT_SOURCES.md#delivery-priority-and-estimated-completion)

- [x] Move NOAA into its own Water sub-item, off by default and independent of coastal warnings. Selecting it loads both counties directly without a searched board; shared links preserve the filter. Verified: 62 map browser checks, 13 street-map checks and 33 Node tests pass; final board-cache checks pass on desktop/mobile.

## CI maintenance

- [x] Diagnose the latest failed GitHub run: beach-site retrieval preceded invalid-link validation; retain the browser request-isolation fix.
- [x] Explicitly install Chrome and system dependencies in CI, lock replay dependencies and check both generated HTML titles.
- [x] Document CI reproduction and troubleshooting in [DEVOPS.md](DEVOPS.md).
- [x] Verify the final local matrix: 348 Python tests pass on each of 3.11 and 3.13; 28 Node tests and both replay exports pass.
- [x] Confirm the updated Linux workflow on GitHub: [run 50582792260](https://github.com/Lubinds/four-forces-alerting-system/actions/runs/50582792260) passed both Python jobs, Node tests and replay checks.

## Flood map roadmap

The app and CLI support 35 Miami-Dade areas, 31 Broward municipalities and whole-county searches. One map shows both counties, and a marker selects its county. The element buttons in **Layers** change the topics, board and marker statuses. The same panel governs NWS flood and storm surge notices, FEMA zones and street reports for both counties.

| Phase | Deliverable | Effort | Cumulative | Acceptance |
|---|---|---:|---:|---|
| [1 · Quick wins](#phase-1) | Water layer controls and active warning boundaries | 5–8 h | 5–8 h | A9–A10 |
| [2 · Flood-risk map](#phase-2) | FEMA flood zones and a color-coded legend | 6–11 h | **11–19 h** | A11–A12 |
| [3 · County coverage](#phase-3) | Miami-Dade and Broward in the same app | 8–14 h | 19–33 h | A13 |
| [4 · Street reports](#phase-4) | Dated flood reports at verified street locations | 12–24 h | **31–57 h** | A14 |

Estimates cover one developer building and testing a local MVP. They assume usable data is accessible. Waiting for access, licensing or missing coverage could extend the schedule. Street reports carry the most uncertainty. Check source availability early.

## Quick-win ranking

**Coefficient = impact on a 1–5 scale ÷ midpoint of estimated hours.** Higher scores indicate more benefit per hour. These are planning judgments. Implementation follows dependencies, so the legend comes after the polygons it explains.

| Rank | Work item | Phase | Complexity | ETA | Impact | Coefficient |
|---:|---|---:|---|---:|---:|---:|
| 1 | M4 · Color-coded zones and legend | 2 | Low | 1–2 h | 3 | 2.00 |
| 2 | M1 · Interactive Water layers | 1 | Low | 2–3 h | 4 | 1.60 |
| 3 | M2 · Active flood warning boundaries | 1 | Medium | 3–5 h | 5 | 1.25 |
| 4 | M3 · FEMA flood-risk polygons | 2 | Medium-high | 5–9 h | 5 | 0.71 |
| 5 | M5 · Broward County coverage | 3 | Medium-high | 8–14 h | 5 | 0.45 |
| 6 | M6 · Street-level flood reports | 4 | High | 12–24 h | 5 | 0.28 |

### Dependencies

```mermaid
flowchart TD
    W["M1 · Water layer controls"] --> N["M2 · Active warning boundaries"]
    W --> F["M3 · FEMA polygons"]
    F --> L["M4 · Colors and legend"]
    N --> D["First Miami-Dade flood map"]
    L --> D
    D --> B["M5 · Add Broward and test both counties"]
    B --> S["M6 · Map dated street reports"]
    V["Verify street data and location quality"] --> S
```

## Phase 1

**Original target · 6 h 30 min of work by one developer, with a 5–8 h range.** The estimates include testing and documentation. Each target is the midpoint of its range. The finish column shows the original cumulative targets. See the [time log](#phase-1-time-tracking) for actuals and the revised forecast.

**M1 · Interactive Water layers** · 2–3 h · A9

| Step | Completion check | Range (min) | Target (min) | Finish | Actual (min) |
|---|---|---:|---:|---:|---:|
| M1.1 | **Done** · Define layer visibility, load status and last update separately from area search results. Prepare sample map data for testing. | 20–30 | 25 | 25 min | 1.75 |
| M1.2 | **Done** · Add keyboard-accessible switches under **Water** on the existing page. Show English and Spanish labels, update time, loading, empty, stale and unavailable states. | 30–50 | 40 | 1 h 05 min | 4.17 |
| M1.3 | **Done** · Connect the switches to independent Leaflet layers. Hide overlays when leaving Water. Preserve area, zoom and brief when toggling. | 40–60 | 50 | 1 h 55 min | 2.87 |
| M1.4 | **Done** · Test [A9](RESEARCH_SDD.md#map-acceptance-tests) with sample layers. Change language, fail one layer and verify the others still work. Confirm zero Tavily or Claude calls. | 30–40 | 35 | 2 h 30 min | 5.68 |

- [x] **M1 complete** — The Water controls pass A9 with sample data. Measured **14 min 28 s** against a target of **2 h 30 min**.

**M2 · Active flood warning boundaries** · 3–5 h · A10

The [county fetcher](fourforces/brief.py) retains GeoJSON and original regional scope. The live localhost check returned HTTP 200 with zero qualifying Miami-Dade flood notices. Synthetic fixtures verified active boundaries and text fallback.

| Step | Completion check | Range (min) | Target (min) | Finish | Actual (min) |
|---|---|---:|---:|---:|---:|
| M2.1 | **Done** · Retain National Weather Service (NWS) geometry and properties for Miami-Dade. Keep point queries and the five-alert limit specific to briefs. | 30–50 | 40 | 3 h 10 min | 3.37 |
| M2.2 | **Done** · Select flood and storm surge events from `storms` and `coastal_flooding`. Deduplicate by official ID, preserve event names and remove expired or cancelled notices. | 20–40 | 30 | 3 h 40 min | 2.38 |
| M2.3 | **Done** · Validate polygon coordinates, holes and multipart boundaries. Keep valid notices with missing or malformed geometry in the text list. | 30–60 | 45 | 4 h 25 min | 3.67 |
| M2.4 | **Done** · Serve county warnings through the local app. Recheck expiry on cached reads. Distinguish an empty result from stale data and failed refreshes. | 30–50 | 40 | 5 h 05 min | 1.67 |
| M2.5 | **Done** · Connect Water to the warning feed. Show the event, affected area, end time and official link in the map popup and text list. | 30–50 | 40 | 5 h 45 min | 1.95 |
| M2.6 | **Done** · Pass [A10](RESEARCH_SDD.md#map-acceptance-tests) with duplicate, cancelled, expired and text-only notices and a failed refresh. Finish the [regression, accessibility and documentation checks](#checks-for-every-phase). | 40–50 | 45 | 6 h 30 min | 3.25 |

- [x] **M2 complete** — A resident can toggle an active boundary, verify its source and read a notice without a boundary. Measured **16 min 17 s** against the original **4 h** target.

### Phase 1 time tracking

**10 of 10 steps complete** · **30 min 45 s measured** against the original 6 h 30 min target.

| Step | December 14, 2026 (EST) | Target | Measured | Difference | Evidence |
|---|---|---:|---:|---:|---|
| M1.1 | 15:44:43–15:46:28 | 25 min | 1 min 45 s | 23 min 15 s under | [Layer state](fourforces/web/water-layer.mjs) and [sample polygons](fourforces/fakes/water_layers.json). Three state tests and three server checks passed. |
| M1.2 | 15:46:39–15:50:49 | 40 min | 4 min 10 s | 35 min 50 s under | [Bilingual switches](fourforces/web/index.html) verified in Chrome with Tab and Space, both themes, widths of 320–1280 px and an offline brief. All 118 Python tests, four [Water layer tests](fourforces/test_water_layer.mjs) and both replays passed. |
| M1.3 | 15:57:47–16:00:39 | 50 min | 2 min 52 s | 47 min 08 s under | [Independent Leaflet overlays](fourforces/web/water-layer.mjs) verified in Chrome. Both sample outlines rendered below markers, switched independently and disappeared outside Water. Area, map view and the offline brief stayed intact. |
| M1.4 | 16:01:03–16:06:44 | 35 min | 5 min 41 s | 29 min 19 s under | [A9 in Chrome](fourforces/test_water_map.py) passed on desktop and mobile. A failed layer left the other layer and brief intact. No API calls during map interactions. The full suite passed with 120 Python tests, four JavaScript tests and both saved replays. |
| **M1 total** | | **150 min** | **14 min 28 s** | **135 min 32 s under** | All four M1 steps passed. Live warning data belongs to M2. |
| M2.1 | 16:09:03–16:11:54 and 18:43:34–18:44:05 | 40 min | 3 min 22 s | 36 min 38 s under | [County feed checks](fourforces/test_county_alerts.py) preserved original features, returned eight notices uncapped and verified the five-source limit in briefs. The pause between sessions is excluded. |
| M2.2 | 18:44:21–18:46:44 | 30 min | 2 min 23 s | 27 min 37 s under | [Flood notice selection](fourforces/flood_alerts.py) passed checks for original event names, shared storm surge events, duplicates, cancellations, expiry and superseded messages. |
| M2.3 | 18:47:02–18:50:42 | 45 min | 3 min 40 s | 41 min 20 s under | [Geometry checks](fourforces/test_county_alerts.py) preserved holes and multipart boundaries and retained text for unusable shapes. All 147 Python tests, four JavaScript tests and both replays passed. |
| M2.4 | 18:59:32–19:01:12 | 40 min | 1 min 40 s | 38 min 20 s under | 45 endpoint and county checks passed. Verified expiry on cached reads, retry limits, stale text and a keyless empty response. |
| M2.5 | 19:01:24–19:03:21 | 40 min | 1 min 57 s | 38 min 03 s under | Three Chrome checks passed. Verified the live request path, map popup and text list with a synthetic notice. |
| M2.6 | 19:03:46–19:07:01 | 45 min | 3 min 15 s | 41 min 45 s under | A10 passed in desktop and mobile Chrome. All 152 Python tests, four JavaScript tests and both offline demos passed. The live endpoint returned a successful empty result. |
| **M2 total** | | **240 min** | **16 min 17 s** | **223 min 43 s under** | All six M2 steps passed. |

Times measure each coding step through verification. Gaps between steps are excluded. Decimal minutes above are rounded to two places.

1. Time each step from start to acceptance. Include debugging and tests. Pause for breaks or external waits and record those delays separately.
2. Enter the measured working minutes in **Actual** when the step passes. A dash means unmeasured. Keep the original targets so the difference stays visible.
3. At each checkpoint, add actual minutes for finished steps to the time still needed for open steps. Use the original target for untouched steps. For work in progress, include time already spent and revise the remaining estimate. Compare the new total with **390 min**.

**Measured before implementation · December 14, 2026.** Each local run included the original 118 offline tests followed by both saved HTML replays. All three runs passed in **22.0 s, 19.2 s and 19.1 s** (median **19.2 s**, including `uv` startup). This baseline predates A9.

## Phase 2

**M3 · FEMA flood-risk polygons** · 5–9 h · A11

| Step | Completion check | Range (min) | Target | Actual |
|---|---|---:|---:|---:|
| M3.1 | **Done** · Verify the official NFHL hazard layer, response fields and live coverage in both counties. | 40–60 | 50 min | 1 min 57 s |
| M3.2 | **Done** · Serve bounded, validated flood-zone polygons by county and viewport. Cache requests and distinguish partial, empty and unavailable results. | 90–150 | 120 min | 2 min 05 s |
| M3.3 | **Done** · Show the FIRM panel ID and effective date at the selected point. | 110–190 | 150 min | 7 min 37 s |
| M3.4 | **Done** · Pass A11 for both counties and measure the live and cached localhost responses. | 60–140 | 100 min | 3 min 26 s |

- [x] **M3 complete** — A11 passed at desktop and mobile widths. The selected point shows the published FIRM panel and its effective date when available.

**M4 · Color-coded zones and legend** · 1–2 h · A12

| Step | Completion check | Range (min) | Target | Actual |
|---|---|---:|---:|---:|
| M4.1 | **Done** · Map supported zone codes to bilingual labels and visual patterns, with explicit unknown and unmapped states. | 30–60 | 45 min | 3 min 28 s |
| M4.2 | **Done** · Verify the legend and warning overlays together in both counties, themes and languages. | 30–60 | 45 min | 4 min 36 s |
| M4.3 | **Done · S3** · Show simplified high-risk FEMA zones (A and V) for both counties by default, under every element, and keep detailed zones when zoomed in. | 60–120 | 90 min | 15 min 5 s |
| M4.4 | **Done · S2** · Show only the largest high-risk zones (about 1 km² or more), merged per family and shaded blue, with a legend line for the county view. | 30–60 | 45 min | 5 min 18 s |
| M4.5 | **Done · S2** · Show only A, V and open water when zoomed in: drop moderate, minimal, undetermined, unmapped and unrecognized zones from the FEMA query and the legend. Repair self-intersecting zones instead of reporting partial coverage. | 20–45 | 30 min | 10 min 21 s |
| M4.6 | **Done · S2** · One hazard, one chip, one map layer: Storms is wind only under Air; Water gets **Coastal flooding & storm surge** and the new **Rain & flash floods**, each driving its NWS outline layer; **Street flood** under Land drives the report pins. Chips replace the layer switches. Tests updated, not run locally. | 30–60 | 45 min | 4 min 32 s |
| M4.7 | **Done · S2** · Choosing an element fetches its whole board once; topic chips in More narrow that board locally with no new search, and a chip of another element fetches that element first. Tests updated, not run locally. | 20–45 | 30 min | 2 min 8 s |
| M4.8 | **Done · S2** · Fire map layer: the Heat and Wildfire chips draw active NWS heat and fire-weather notice areas from the county alert feed, and the notice list shows only the chosen element's notices. Tests updated, not run locally. | 30–60 | 45 min | 1 min 57 s |
| M4.9 | **Done · S2** · Air map layers: the Storms and Smoke chips draw active NWS storm and smoke or air quality notice areas from the county alert feed, with Air's notices listed under the map. Tests updated, not run locally. | 20–45 | 30 min | 45 s |
| M4.10 | **Done · S2** · Rip current map layer: the Water chip draws active NWS rip current, high surf and beach hazard notice areas as dotted lines from the county alert feed. Tests updated; alert and layer unit tests run locally, browser suite left to CI. | 15–30 | 20 min | 51 s |
| M4.11 | **Done · S2** · Beach water quality pins: active Florida Healthy Beaches sampling sites from the Department of Health's public layer, each linking to its results page (no results in the source). New feed, route and tests; unit, API and the new browser tests run locally, the rest left to CI. | 45–90 | 60 min | 3 min 44 s |
| M4.12 | **Done · S2** · Approximate Boil water pins: places named in boil-water findings, matched against the county's areas on the server and pinned as dashed rings with the findings quoted. Tests added; unit, API, JS and the new browser tests run locally, the rest left to CI. | 45–90 | 60 min | 3 min 2 s |
| M4.13 | **Done · S2** · Layers consistency: rows named like their chips and listed in chip order; NOAA, USGS and NASA follow the element tile like every other layer; every unselected row says Off; title matches the Layers button; Power outage row; Boil water failure state; full line-style help; rip current in the legend; one-line chip rows fade where more chips hide. Tests updated and the full suite run locally. | 60–120 | 90 min | 14 min 34 s |
| M4.14 | **Done · S6** · Cost check for whole-element layers: 14 element switches with the real board cache made no new Tavily, Claude, NOAA, USGS or NASA calls after the first visit to each element. Guard: [test_layer_cost.py](fourforces/test_layer_cost.py). Timed 23:37:08–23:39:35 EST. | 20–30 | 25 min | 2 min 27 s |
| M4.15 | **Done · S5** · Phone review of Layers at 360 px, EN/ES, light/dark: element tiles show only their symbol on phones (name kept for screen readers and as a tooltip), giving chips 240 px instead of 184; the whole element starts at its first chip; a chosen chip wider than the row shows from its start; off alert rows read only Off. Test added; Layers browser tests pass. Timed 23:44:42–23:50:21 EST. | 20–30 | 25 min | 5 min 39 s |
| M4.16 | **Done · S1** · Redesign step 0, baseline: 24 offline screenshots (360/768/1280 px, EN/ES, light/dark, first open and after a brief) with contrast, tap-target and sideways-scroll measurements, plus taps for the three top tasks. At 360 px a brief for your area takes 4 taps, because the Doral dot is covered until you zoom in twice; all four elements take 9 taps. Dark-mode map controls measure 2.46:1. Report: [docs/redesign/baseline](docs/redesign/baseline/README.md); rerun with [test_ui_baseline.py](fourforces/test_ui_baseline.py), which is skipped unless FF_BASELINE_DIR is set. Timed 10:44:00–10:48:40 EST. | 10–20 | 15 min | 4 min 40 s |
| M4.17 | **Done · S1** · Redesign step 1, users and top tasks: the main user is a resident on a phone, often in Spanish, in a hurry. Three tasks with an answer spec and tap targets: near me (≤2 taps, 0 on a return visit), what about X (1 more), check live (1 more, link above the fold). Measures carried over from the baseline. Open question for step 2: "use my location". Page: [docs/redesign/1-users-and-tasks.md](docs/redesign/1-users-and-tasks.md). Timed 10:58:15–10:58:45 EST. | 10–20 | 15 min | 0 min 30 s |
| M4.18 | **Done · S1** · Redesign step 2, structure and wireframes (approved December 23, 2026, all of D1–D5): three views (Start, Your area, Topic) at 360 and 1280 px. Decisions to approve: D1, the area summary opens from free official feeds with the paid search one tap per element; D2, an area list as well as the map; D3, remember the last area; D4, no "use my location"; D5, Get brief removed. Grayscale HTML and PNGs; no app code changed. Page: [docs/redesign/2-structure.md](docs/redesign/2-structure.md). Timed 10:59:14–11:01:29 EST. | 20–40 | 30 min | 2 min 15 s |
| M4.19 | **Done · S1** · Redesign step 3, visual system: type, spacing, radius, tap-size, accent, status and map tokens at the top of style.css. Text below 4.5:1 went from 2 (light) and 6 (dark) per screen to 0 across all 24 baseline screens (lowest 4.53). Fixes: Get brief 4.13/3.43 → 5.54/4.94; status dots now #1b66c9 and #c62f30, matching across brief.py, app.js and CSS; dark-mode map controls 2.46 → dark ink. Language, zoom, Show whole county and Refresh are 44 px. Guard: [test_ui_contrast.py](fourforces/test_ui_contrast.py). 473 pytest and 40 JS tests pass locally. Page: [docs/redesign/3-visual-system.md](docs/redesign/3-visual-system.md). Timed 11:03:15–11:09:01 EST. | 15–35 | 25 min | 5 min 46 s |
| M4.20 | **Done · S1** · Redesign step 4, area-first landing. Start: active NWS alerts for both counties plus a searchable list of 66 places. Your area: one line per element from free feeds only (NWS alerts for Air, Water and Fire; NWS street reports for Land), each with a symbol and words, its source and time, and a Search sources button that runs that element's board. The last area is remembered on the device. All four elements for Doral now take 1 tap (was 9 on a phone, 7 on desktop), 0 on a return visit, and 0 paid calls; the summary ends at 765 px on a 360 × 812 phone. The open Layers panel now stacks above the sticky area bar. [area-summary.mjs](fourforces/web/area-summary.mjs), [test_area_summary.mjs](fourforces/test_area_summary.mjs), [test_landing.py](fourforces/test_landing.py); three existing map tests adjusted. Full suites pass locally. Page: [docs/redesign/4-landing.md](docs/redesign/4-landing.md). Timed 11:11:11–11:34:01 EST. | 30–60 | 40 min | 22 min 50 s |
| M4.21 | **Done · S1** · Redesign step 5, Topic view. The answer now comes before the map, under a bar naming the place and element with a row of topic chips that narrow the loaded board without a new search; one chosen topic shows its full section. Get brief removed outside the demo (D5). States: grey placeholder lines while loading, steps fold into How we searched, no match and failure keep "status unknown". Desktop: two columns, the map stays in view on the right and only the legend scrolls (fixes a click that missed when the map was partly scrolled away). Flooding: 3 taps at both widths, answer on the first phone screen (was 6 / 4). [test_topic_view.py](fourforces/test_topic_view.py); map tests moved off Get brief. Full suites pass locally. Page: [docs/redesign/5-topic.md](docs/redesign/5-topic.md). Timed 11:38:03–12:04:12 EST. | 25–50 | 35 min | 26 min 9 s |
| M4.22 | **Done · S1** · Redesign step 6, wording EN/ES. One word list: NWS products are "alerts"/"alertas" (Spanish "avisos" also means warning), searches start with "Search sources", no "board" or "marker", nothing active reads "not proof of safety" everywhere, county names drop "County". Topic names kept (used in prompts and links). New [test_wording.mjs](fourforces/test_wording.mjs) and [test_wording.py](fourforces/test_wording.py) keep both languages in step and the word list in force. Full suites pass locally. Page: [docs/redesign/6-wording.md](docs/redesign/6-wording.md). Timed 12:58:42–13:12:03 EST. | 15–35 | 20 min | 13 min 21 s |
| M4.23 | **Done · S1** · Redesign step 7, accessibility (WCAG 2.2 AA, keyboard and accessibility tree). Fixed: focus fell to the page top after Search sources (now moves to the answer's heading); the whole answer was a live region (now one short status line); chips and area buttons lost focus when redrawn; place search had no feedback and Enter did nothing; no level-1 heading; standalone answer links were 15 px tall (now ≥ 24 px). Kept: 12 px map dots, since the place list offers the same choice. Not done: a real screen-reader pass on a phone. [test_accessibility.py](fourforces/test_accessibility.py), 6 tests. Full suites pass locally. Page: [docs/redesign/7-accessibility.md](docs/redesign/7-accessibility.md). Timed 13:13:54–13:21:58 EST. | 20–40 | 25 min | 8 min 4 s |
| M4.24 | **Done · S1** · Redesign step 8, tests, screenshots and docs. README, user guide and specification describe the area landing, Search sources, Topic bar and keyboard focus; Get brief removed from the docs. After-screenshots and taps in `docs/redesign/after/`; before/after in `docs/redesign/8-summary.md`. CI fix: the NOAA and USGS map tests now wait for the chip's board to finish before counting searches (placeholder lines made `#result` visible early), and the Topic view placeholder test clicks directly. 497 pytest + 55 JS pass locally. | 14:58:43–15:05:57 EST | 30 min | 7 min 14 s |
| M4.25 | **Done · S6** · Audit of browser tests for search-timing races. The "no new search" checks now wait for the search to finish. The Topic placeholder and NOAA predictions tests no longer freeze the thread that lets the browser's requests through (`wait_for_event`), which caused the intermittent failures. App fix: the area lines are rebuilt only when their content changes, so a late feed from the other county can't replace **Search sources** under a tap; covered by a new test in `test_landing.py` that fails without the fix. The "checked" time is now when the feed was read. 20 repeat runs of the timing tests, 498 pytest and 55 JS pass locally. | 15:23:26–about 15:46 and 20:07:00–20:13:44 EST | 20 min | about 29 min |
| M4.26 | **Done · S6** · CI failure on Python 3.13 ([run 51480733471](https://github.com/Lubinds/four-forces-alerting-system/actions/runs/51480733471)): page tests called the live NWS street-report feed, and a slow answer held back the area summary (16 failed, 87 errors). `conftest.py` now fakes that feed for every test, and FEMA zone, panel and Census boundary lookups fail at once. Verified on 3.13 with outside lookups blocked and logged: 498 pass, no outside host requested. | 20:27:57–20:32:46 EST | — | 4 min 49 s |
| M4.27 | **Done · S4** · Area summary no longer waits for its slowest feed. Air, Water and Fire show when the NWS alerts arrive and Land when the street reports do; a waiting line says so and can still be searched. Lines update in place, keeping taps and keyboard focus. New tests: either feed slow (`test_landing.py`) and the loading state (`test_area_summary.mjs`). Also made the FEMA panel test (A11) independent of page speed: it checks that the layer loads nothing while off, and closes the popup by keyboard before moving the map. | 21:20:18–about 22:07 and 22:26:10–22:30:00 EST | 20 min | about 51 min |
| M4.28 | **Done · S6** · Tests cannot call live services. `network_guard.py` refuses outside connections from every pytest test and fails the test that tried, naming the host; Chrome resolves only the test server. Checked by removing the fake street-report feed: the guard failed the test. 504 pass on 3.13 with the guard on, plus the 14 screenshot tests. | 23:21:17–23:25 EST | 15 min | about 4 min |
| M4.29 | **Done · S3** · [Proposal](docs/redesign/9-readings-proposal.md) for tide and satellite readings in the area summary: NWS flood stages, distances, wording and five decisions, all approved December 24. | 23:35:36–23:37:29 EST | 30 min | about 2 min |
| M4.30 | **Done · S2** · [Tide and satellite readings](docs/redesign/9-readings-proposal.md) in the Water and Fire lines. Ten NWS gauges with official flood stages (`/api/tide-gauges`), 8 km and 90 min; NASA detections, 5 km and 24 h. A reading can raise a line, never lower it. A 30-day count found one steady heat source in north Broward behind every detection; the Fire line ignores it. 25 new Python cases and 10 JavaScript tests. | 00:11:34–00:21 EST | 1.5–2.5 h | about 9 min |
| M4.31 | **Done · S3** · Identified the steady north Broward heat source: almost certainly the landfill gas flares at Monarch Hill, detected on 70 of 120 days. The ignored circle is now centered on them and cut from 1 km to 0.75 km ([evidence](docs/redesign/9-readings-proposal.md#fire-satellite-detections)). | 00:59:15–01:02:29 EST | 10 min | about 3 min |

- [x] **M4 complete** — A12 passed with overlapping warning and FEMA geometry, unknown and unmapped zones, localized dates and independent switches.

### Phase 2 time tracking

The original Phase 2 estimate is **6–11 h**, with an **8 h 30 min target**. Time county selection under M5 because that work moved forward from Phase 3.

- **M3.1** · 1 min 57 s against 50 min. The [FEMA hazard layer](https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/28) returned a record for each county.
- **M5.1** · 2 min 31 s against 60 min. County-scoped searches, warning isolation and keyboard marker navigation passed offline.
- **M3.2** · 2 min 05 s against 120 min. All 23 endpoint and cache checks passed. Smaller live views returned six polygons near Miami Beach and seven in a partial Fort Lauderdale result.
- **M3.3** · 7 min 37 s against 150 min (142 min 23 s under). Includes 3 min 23 s from the prior session and 4 min 14 s from 19:27:29 to 19:31:43 EST on December 14, 2026. [FEMA panel lookups](https://hazards.fema.gov/arcgis/rest/services/public/NFHL/MapServer/3) returned 12086C0317L effective September 11, 2009, at the Miami-Dade sample and 12011C0557J effective July 31, 2024, at the Broward sample. Desktop and mobile popups passed.
- **M3.4** · 3 min 26 s against 100 min (96 min 34 s under), measured from 19:32:01 to 19:35:27 EST. A11 passed in both counties. All 169 Python tests, four JavaScript tests and both offline replays passed. In one localhost sample per county, viewport responses took 0.457 s in Miami-Dade and 2.285 s in Broward. Panel lookups took 0.451 s and 0.207 s respectively. Immediate repeats took 0.001–0.004 s. The Broward viewport reported partial coverage.
- **M3 total** · **15 min 05 s** against the **7 h** target. County navigation used a separate **2 min 31 s** against M5.
- **M4.1** · 3 min 28 s against 45 min (41 min 32 s under), measured from 21:23:27 to 21:26:55 EST on December 14, 2026. Paired [FEMA zone definitions](https://www.fema.gov/about/glossary/flood-zones) with bilingual labels and matching map and legend patterns. Zone X classifications use the published subtype. Both unit cases and two popup browser checks passed.
- **M4.2** · 4 min 36 s against 45 min (40 min 24 s under), measured from 21:27:24 to 21:32:00 EST. A12 passed in four Chrome cases spanning both counties, sizes, themes and languages. Visually checked the desktop and mobile legend. All 173 Python tests, six JavaScript tests and both replays passed.
- **M4.3** · 15 min 5 s against 90 min (15:13:58–15:29:03 EST, December 19). The overview kept 99.6% of Miami-Dade's and 97.3% of Broward's high-risk area. The first live build took 12 s; a restart reused the saved copy.
- **M4.4** · 5 min 18 s against 45 min (15:46:55–15:52:13 EST, December 19), timed from the choice of option A. Before that, three blue options were prototyped on real data: large zones, a 2 km grid, and a Climate Central–style shading by city. The overview shrank from 1.35 MB to 97 KB and keeps 95% of Miami-Dade's and 66% of Broward's high-risk area.
- **M4.5** · 10 min 21 s against 30 min (15:59:59–16:10:20 EST, December 19). The legend went from 9 zone rows to 3. A live Doral view went from partial (9 of 241 zones lost to crossed edges) to complete.
- **M4 total** · **8 min 04 s** against the **90 min** target. **Phase 2 total** · **23 min 09 s** against **8 h 30 min**, with county navigation accounted for under M5.

**Release check passed** — A resident can identify a mapped risk zone, inspect the FIRM panel date and independently turn off the warning layer. A risk zone alone never implies current flooding.

## Phase 3

**M5 · Broward County coverage** · 8–14 h · A13

| Step | Completion check | Range (min) | Target | Actual |
|---|---|---:|---:|---:|
| M5.1 | **Done** · Scope the map, NWS and county-wide briefs to either county. Completed during Phase 2. | 45–75 | 60 min | 2 min 31 s |
| M5.2 | **Done** · Replace the county dropdown with keyboard-accessible Miami-Dade and Broward buttons. Keep old links and whole-county reset working. | 30–50 | 40 min | 58 s |
| M5.3 | **Done** · Add 31 Broward municipality markers and verify marker selection and local requests. | 75–135 | 105 min | 3 min 35 s recorded |
| M5.4 | **Done** · Verify municipal publishers and county-specific links by topic. Add fixtures for local sources with sparse coverage. | 90–170 | 130 min | 7 min 59 s |
| M5.5 | **Done** · Add CLI county selection and verify county and area cache isolation. Existing commands default to Miami-Dade. | 60–110 | 85 min | 1 min 58 s |
| M5.6 | **Done** · Verify geographic evidence and delayed responses across counties, including similar place names, overlapping notices and provider failures. | 100–180 | 140 min | 9 min 8 s |
| M5.7 | **Done** · Pass A13 and the full regression suite. Verify the localhost app serves both counties. | 80–120 | 100 min | 3 min 45 s |

### Phase 3 time tracking

The original M5 target is **11 h** within an **8–14 h** range. M5.4–M5.7 had a combined target of **7 h 35 min** and recorded **22 min 50 s** across the four steps. Live source checks overlapped implementation and testing. The work elapsed **14 min 11 s** from the start of M5.4 through the final release check.

- **M5.1** · 2 min 31 s against 60 min during Phase 2.
- **M5.2** · 58 s against 40 min (39 min 02 s under), measured from 21:42:19 to 21:43:17 EST on December 14, 2026. Desktop and mobile Chrome verified button selection, keyboard use, and whole-county reset.
- **M5.3** · 3 min 35 s recorded against 105 min. This covers the resumed work from 11:45:53 to 11:49:28 EST on December 15, 2026. Earlier source research lacks a reliable timing record. Matched all 31 entries on the [Broward roster](https://www.broward.org/Planning/Documents/10_8_25_LPA_Agenda_Package_Final.pdf#page=78) to representative points in the [2026 Census Gazetteer](https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2026_Gazetteer/2026_gaz_place_12.txt). Verified a Fort Lauderdale deep link, county-scoped brief requests and keyboard selection. All 176 Python tests, six JavaScript tests and both saved replays passed.
- **M5.4** · 7 min 59 s against 130 min (122 min 1 s under), from 12:26:33 to 12:34:32 EST on December 15. Verified canonical municipal publishers for all 34 Miami-Dade and 31 Broward cities, towns and villages. Replaced a broken beach-monitoring link and verified separate county health, utility and road links. Sparse municipal results remain lookup links when undated. [Miami-Dade municipal roster](https://www.miamidade.gov/global/management/municipalities.page) · [Broward municipal websites](https://www.adrcbroward.org/broward-county-city-links/) · [Broward resident guide](https://www.broward.org/Documents/AtYourServiceResidentGuide2021.pdf#page=66) · [Florida Healthy Beaches](https://www.floridahealth.gov/community-environmental-public-health/environmental-public-health/water-quality/beach-water-quality/)
- **M5.5** · 1 min 58 s against 85 min (83 min 2 s under), from 12:27:54 to 12:29:52 EST on December 15. Eight CLI and cache checks passed. They cover the default county, both CLI modes, invalid scope and identical area IDs across counties. This step overlapped live source verification.
- **M5.6** · 9 min 8 s against 140 min (130 min 52 s under), from 12:29:52 to 12:39:00 EST on December 15. Verified shared NWS notices, county-specific feed outages, and rejection of regional results that name only the other county. Desktop and mobile checks confirmed that late results and errors from the prior county stay out of the current view.
- **M5.7** · 3 min 45 s against 100 min (96 min 15 s under), from 12:36:59 to 12:40:44 EST on December 15. All 28 A13 cases, 204 pytest cases, six JavaScript tests and both saved replays passed. Restarted localhost and verified the API returns both county lists. This check overlapped the end of M5.6.

**Release check passed** — Switching counties keeps results, overlay requests and caches scoped to the selected county. Legacy links still resolve to Miami-Dade.

[Broward publisher and topic configuration](fourforces/broward.json) includes Pembroke Pines, Coral Springs, and the county construction section of FDOT District Four. Municipal sites are searched when their area is selected. Lazy Lake and Sea Ranch Lakes have general municipal sites with sparse hazard coverage. The shared NWS, FPL and regional news sources serve both counties. Sheriff and newspaper domains outside the approved lists require a topic-specific source check before use. [FDOT Broward lane closures](https://d4fdot.com/project-category/broward-county/?project_type=lane-closures)

## Phase 4

**M6 · Street-level flood reports** · 12–24 h · A14

See the [source verification notes](RESEARCH_STREET_FLOOD_SOURCES.md) for checked endpoints, dated examples in both counties and open questions.

| Step | Completion check | Range (min) | Target | Actual |
|---|---|---:|---:|---:|
| M6.1 | **Done** · Identify shared and county-specific data sources and record what each measures. | 60–120 | 90 min | 2 min 30 s |
| M6.2 | **Done · reconciled Dec 22** · Verify sample records, reuse/access, observation/update times, location precision, corrections and expiry. NWS contract plus later M6.4–M6.6 replay resolved first-release rules; City of Miami 311/FloodTracker and Broward RAIN remain scoped follow-up candidates. Broward crowdsourced reports are out of scope. | 60–150 | 105 min | 4 min 25 s original + 42 s reconciliation |
| M6.3 | **Done** · Ingest NWS Local Storm Reports and preserve the publisher, source ID, observation time, retrieval time and source link. Handle refresh and outages. | 150–300 | 225 min | 5 min |
| M6.4 | **Done · S2** · Validate county and street locations, deduplicate reports and retain ambiguous ones in text. [Subtasks](#m64-subtasks) · [Outcomes](RESEARCH_STREET_FLOOD_SOURCES.md#final-county-replay) | 120–240 | 180 min | 17 min 7 s timed, plus untimed earlier sessions |
| M6.5 | **Done · S2** · Add a bilingual street-observation switch to **Layers**. Show when and where flooding was reported, and handle aged data and coverage gaps. [Subtasks](#m65-subtasks) | 150–300 | 225 min | 21 min 58 s |
| M6.6 | **Done · S2** · No automatable source, so closures stay official lookup links · Verify roadway closures independently against current official notices for the same segment, direction and time. Keep conflicting evidence attributed. [Subtasks](#m66-subtasks) | 90–180 | 135 min | 17 min 23 s |
| M6.7 | **Done · A14 + full local regression** in both counties; guide and demo notes updated. Remote CI follows publication. | 90–150 | 120 min | **12 min 56 s actual** from 05:55:07–06:08:03 UTC; includes environment setup and guide/demo close-out |

### M6.4 subtasks

Miami-Dade and Broward share the following execution order. The ETAs allocate the original 180-minute target. Existing resolver code and source checks carry forward. Record active elapsed time and variance against each ETA as the work resumes. Severity and model choices follow [SEVERITY.md](SEVERITY.md).

| Subtask | Completion check | Severity | Codex model / effort | ETA | Actual |
|---|---|---|---|---:|---:|
| M6.4.1 | Replay the archived reports against Census county and road data. Record the expected outcomes for Miami, Weston and the two Hallandale repeat reports, including any location the sources cannot confirm. | S3 | GPT-6.2-Sol / High | 25 min | **Done** · 3 min 46 s (−21 min 14 s) |
| M6.4.2 | Validate source coordinates and county membership. Test both sides of the shared boundary, rounded points spanning it, missing coordinates and an out-of-county report. | S2 | GPT-6.3-Astra / High | 35 min | **Done** · 3 min 6 s (−31 min 54 s) |
| M6.4.3 | Resolve named roads or intersections only when the report and geometry identify a unique location within the county. Keep multiple candidates and locality-only reports in text. | S2 | GPT-6.3-Astra / High | 55 min | **Done** · 2 min 48 s (−52 min 12 s) |
| M6.4.4 | Deduplicate repeated observations while preserving source IDs. Check that the Hallandale repeat appears once and distinct or conflicting observations remain attributable. | S4 | GPT-6.2-Sol / Medium | 25 min | **Done** · 2 min 34 s (−22 min 26 s) |
| M6.4.5 | Verify the county API returns located, text-only and unassigned records consistently, including during a Census outage. Preserve the existing office-wide response. | S4 | GPT-6.2-Sol / Medium | 20 min | **Done** · 3 min 12 s (−16 min 48 s) |
| M6.4.6 | Run regression tests and replay the county examples through the finished resolver. Record outcomes for both counties and reconcile measured time against the estimates. | S6 | GPT-6.2-Sol / Medium | 20 min | **Done** · 1 min 41 s (−18 min 19 s) |
| **Total** | | **S2 overall** | | **180 min** | **17 min 7 s timed** (−162 min 53 s) |

Earlier M6.4 sessions started at 02:12:37 EST on December 17 and resumed at 16:51:21 EST on December 18. Their stop times were unrecorded. The actuals column starts with the next timed work on each subtask.

**Reconciliation.** The six timed subtasks took 17 min 7 s against their 180 min allocation, 9.5% of the estimate. Each finished 52–92% under its ETA: M6.4.1 3 min 46 s of 25, M6.4.2 3 min 6 s of 35, M6.4.3 2 min 48 s of 55, M6.4.4 2 min 34 s of 25, M6.4.5 3 min 12 s of 20 and M6.4.6 1 min 41 s of 20. The largest gap was the S2 resolver work in M6.4.3. The earlier untimed sessions had already produced the resolver, county boundary check and Census queries, so the timed work extended existing code rather than starting from scratch. M6.1–M6.4 now total 29 min 2 s timed against a 600 min target. For M6.5–M6.7, plan on roughly a quarter of the current ETAs and keep browser and live-source checks inside the timed window.

### M6.5 subtasks

Miami-Dade and Broward share the following execution order. The ETAs allocate the original 225-minute target. M6.4 finished at 9.5% of its estimate, so expect roughly 55–75 minutes in practice; this step carries more browser work. Record active elapsed time and variance against each ETA. Severity and model choices follow [SEVERITY.md](SEVERITY.md).

| Subtask | Completion check | Severity | Model / effort (Codex · Claude Code) | ETA | Actual |
|---|---|---|---|---:|---:|
| M6.5.1 | Set the freshness and time rules: the age at which a report leaves the current layer, which time each popup shows when remarks state their own, and expiry while the map stays open. Record them in the [technical specification](RESEARCH_SDD.md#planned-map-layers) and close the age item left open in M6.2. | S3 | GPT-6.2-Sol / High · Opus 5.5 / High | 25 min | **Done** · 2 min 24 s (−22 min 36 s) |
| M6.5.2 | Serve the June 2024 archive as an offline feed for browser tests, with observation times shifted relative to the test clock and Census replaced by fixed county and road data. Cover located, text-only, merged, unassigned and aged records in both counties. | S4 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 20 min | **Done** · 2 min 25 s (−17 min 35 s) |
| M6.5.3 | Add a bilingual **Street reports** switch to **Layers** for the selected county. Fetch and refresh it independently of FEMA, NWS and the brief, and confirm loading it starts no Tavily search or Claude summary. | S4 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 35 min | **Done** · 9 min 10 s (−25 min 50 s) |
| M6.5.4 | Draw a dated marker for each fresh `located` report. Its popup gives the observation time, publisher, NWS source link, escaped remarks and every merged source ID with its alternate text. Markers are distinct from NWS and FEMA overlays in both themes and carry a text equivalent. | S5 | GPT-6.1 Terra / Medium · Opus 5.5 / Medium | 45 min | **Done** · 1 min 30 s (−43 min 30 s) |
| M6.5.5 | List fresh reports without a pin with their stated place, time and a bilingual reason for each status: text, uncertain, conflict, missing and unavailable. Remove aged reports from both the markers and the list while the map is open. | S4 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 30 min | **Done** · 1 min 24 s (−28 min 36 s) |
| M6.5.6 | State coverage limits and failures without implying safety. An empty layer says no recent NWS reports, not no flooding. Distinguish loading, available, empty, partial, stale and unavailable, show the last successful update, and keep other layers working when this one fails. | S2 | GPT-6.3-Astra / High · Fable 5.2 / High | 40 min | **Done** · 2 min 30 s (−37 min 30 s) |
| M6.5.7 | Verify in headless Chrome for both counties, languages and themes at desktop and mobile widths, including keyboard access and Escape. Run regression tests and reconcile measured time against the estimates. | S6 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 30 min | **Done** · 2 min 35 s (−27 min 25 s) |
| **Total** | | **S2 overall** | | **225 min** | **21 min 58 s** (−203 min 2 s) |

**Reconciliation.** The seven subtasks took 21 min 58 s against the 225 min allocation, 9.8% of the estimate, close to M6.4's 9.5%. Each finished 74–97% under its ETA: M6.5.1 2 min 24 s of 25, M6.5.2 2 min 25 s of 20, M6.5.3 9 min 10 s of 35, M6.5.4 1 min 30 s of 45, M6.5.5 1 min 24 s of 30, M6.5.6 2 min 30 s of 40 and M6.5.7 2 min 35 s of 30. M6.5.3 took longest because it was the only step that changed the live page and its existing browser tests. The 45-minute S5 marker step was the most overestimated: the popup and pin logic was pure functions with no page changes. For M6.6 and M6.7, plan at about 10–15% of the original estimates, with more room for steps that change the page or existing tests.

### M6.6 subtasks

Miami-Dade and Broward share the following execution order. The ETAs allocate the original 135-minute target. M6.4 and M6.5 finished at about 10% of their estimates, so expect roughly 15–25 minutes in practice. M6.6.1 found no automatable source, so closures stay attributed lookup links. M6.6.2 now writes the matching rules as the gate for any future source and tests them on fixtures only; M6.6.4 serves the link list instead of a feed; M6.6.5 shows "Closure status unknown" with the official links on every street report. Requesting FDOT's data agreement would restore the full scope. Record active elapsed time and variance against each ETA. Severity and model choices follow [SEVERITY.md](SEVERITY.md).

| Subtask | Completion check | Severity | Model / effort (Codex · Claude Code) | ETA | Actual |
|---|---|---|---|---:|---:|
| M6.6.1 | Qualify the official closure sources for both counties: FDOT FL511, the [Broward roadway update](https://www.broward.org/Closures) and Miami-Dade and municipal notices. Record supported access, reuse terms, update cadence and how each gives the road segment, direction, lanes and effective period. Choose an automated source or keep closures as lookup links, and record the decision in [the source research](RESEARCH_STREET_FLOOD_SOURCES.md). | S3 | GPT-6.2-Sol / High · Opus 5.5 / High | 25 min | **Done** · 1 min 8 s (−23 min 52 s) |
| M6.6.2 | Match a closure to a street report only for the same official road segment, direction and current effective period. Keep partial-lane closures partial. An expired closure establishes neither closure nor reopening, a similarly named road in another county never matches, and an undated notice stays a lookup link. A flood report never establishes a closure. | S2 | GPT-6.3-Astra / High · Fable 5.2 / High | 35 min | **Done** · 3 min 28 s (−31 min 32 s) |
| M6.6.3 | Add offline closure fixtures for both counties: an active matching closure, an expired one, the opposite direction, a partial-lane closure, a similarly named road in the other county and an undated notice. | S4 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 15 min | **Done** · 2 min 16 s (−12 min 44 s) |
| M6.6.4 | Serve closures for the selected county separately from street reports, with their own source, retrieval time and ok, stale or unavailable status. A closure-source failure must not change the street report layer. | S4 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 20 min | **Done** · 2 min 33 s (−17 min 27 s) |
| M6.6.5 | Show a matched closure separately from the flood report in both languages, with agency, segment, direction, lanes and effective period. When a report and an official notice disagree, show both and attribute each, never merging them. Without a matching current closure, say that closure status is unknown. | S3 | GPT-6.2-Sol / High · Opus 5.5 / High | 25 min | **Done** · 3 min 20 s (−21 min 40 s) |
| M6.6.6 | Verify both counties offline and in headless Chrome, including a closure-source outage. Run regression tests and reconcile measured time against the estimates. | S6 | GPT-6.2-Sol / Medium · Opus 5.5 / Medium | 15 min | **Done** · 4 min 38 s (−10 min 22 s) |
| **Total** | | **S2 overall** | | **135 min** | **17 min 23 s** (−117 min 37 s) |

**Reconciliation.** The six subtasks took 17 min 23 s against the 135 min allocation, 12.9% of the estimate, within the 10–15% planning range set after M6.5. Each finished 69–95% under its ETA: M6.6.1 1 min 8 s of 25, M6.6.2 3 min 28 s of 35, M6.6.3 2 min 16 s of 15, M6.6.4 2 min 33 s of 20, M6.6.5 3 min 20 s of 25 and M6.6.6 4 min 38 s of 15. The M6.6.1 finding (no automatable source) narrowed the later steps, which is why the research step was the most overestimated. The verification step was the least overestimated because browser checks found two keyboard defects that needed fixes. M6.6 delivers the closure rules, fixtures, endpoint and display; live closures still need an approved source such as FDOT's data agreement.

### Phase 4 time tracking

Original M6 estimate **12–24 h**, with an **18 h** target. Record elapsed time and evidence at each substep.

- **M6.1** · 2 min 30 s against 90 min, from 14:20:46 to 14:23:16 EST on December 15, 2026. Identified NOAA Local Storm Reports as a shared candidate, Miami's FloodTracker and 311 records as local reports, and Broward's RAIN and Document the Floods programs as initial leads. Broward Document the Floods is now out of scope. FDOT remains the source to check for a separate roadway status. [NOAA Local Storm Reports](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer) · [Miami FloodTracker](https://www.miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-Flooding) · [Broward RAIN](https://mapbroward.org/public-works/) · [FDOT FL511](https://www.fdot.gov/traffic/its/fl511)
- **M6.2** · Original 4 min 25 s recorded against the 105 min target (Dec 15). Reconciliation on Dec 22 took **42 s vs a 15–30 min follow-up ETA**. Current NWS 72-hour fields and valid-time policy are documented; later M6.4–M6.6 work resolved county, junction, correction, age and independent closure rules. City of Miami 311/FloodTracker and Broward RAIN remain deferred until their contracts qualify; Broward crowdsourced reports are out of scope. [Source reconciliation](RESEARCH_STREET_FLOOD_SOURCES.md#m62-source-qualification-reconciliation--december-22-2026)
- **M6.3** · 5 min actual against the original 225 min target and the revised 15 min estimate, from 15:50:25 to 15:55:25 EST on December 15. Added the NOAA Miami-office adapter, shared cache and outage handling at `/api/storm-reports`. The live endpoint returned HTTP 200 with zero matching records, and a second request reused the same snapshot. Offline fixtures checked populated data and outage recovery. All 211 Python tests, six JavaScript tests and both saved replays passed. [Ingestion contract](RESEARCH_SDD.md#planned-map-layers)
- **M6.4.1** · 3 min 46 s against the 25 min ETA, 21 min 14 s under, from 19:08:35 to 19:12:21 EST on December 18. Replayed the 24 archived NWS Miami flood records through the resolver against live Census county and road data. County assignment matched for all 10 Miami-Dade and 11 Broward records and excluded the 3 Collier records. Only one record received a street pin. Census confirms the Miami SW 1st Ave and SW 10th St, Biscayne Blvd and NE 14th St, and Hallandale NE 8th Ave and E Hallandale Beach Blvd crossings. It cannot confirm the Weston Road and Emerald Estates Drive junction, which stays text only. The two Hallandale products stay separate under verbatim matching. Added the archive fixture, a replay script and an offline archive test. 212 Python tests passed; one FEMA map browser test failed once and passed on rerun. [Expected outcomes](RESEARCH_STREET_FLOOD_SOURCES.md#census-replay-of-the-archived-sample)
- **M6.4.2** · 3 min 6 s against the 35 min ETA, 31 min 54 s under, from 19:14:33 to 19:17:39 EST on December 18. Live Census geometry puts the Miami-Dade/Broward line at about 25.957 N west of −80.2 and about 25.974 N toward the coast, so points rounded to 0.01° can fall on either side. Added offline tests on that stepped line for both sides, rounded points that span it, a crossing exactly on it, ten kinds of missing or invalid coordinates and three out-of-county points. Fixed one gap: a named crossing up to 0.015° away could move a report into a county its own rounded point rules out. Those reports now stay unassigned as text with `locationStatus: "conflict"`. The archive replay is unchanged, and all 231 Python tests passed. Carried forward: the street pattern reads a sentence-opening phrase such as "Flooding at Alpha St" as a street name (M6.4.3), and verbatim deduplication ignores location, so identical text at different points merges (M6.4.4).
- **M6.4.3** · 2 min 48 s against the 55 min ETA, 52 min 12 s under, from 19:20:53 to 19:23:41 EST on December 18. Census road names now decide where a street name starts, so "Flooding at Alpha St" reads as Alpha St. A street given without its direction matches each directional Census road and needs one crossing to resolve. Named directions such as East, parentheses and the "Steet" misspelling are read. Crossings within about 60 m count as one divided junction. Road pairs after near, around, area, vicinity, neighborhood or between stay in text, as do reports naming more than one junction. Against live Census, the archive now pins Miami SW 1st Ave and SW 10th St, Biscayne Blvd and NE 14th St, both Hallandale products and Pompano Beach Dixie Hwy and Atlantic Blvd. Weston and North Miami stay in text. Added nine offline resolver tests; all 240 Python tests passed.
- **M6.4.4** · 2 min 34 s against the 25 min ETA, 22 min 26 s under, from 19:24:26 to 19:27:00 EST on December 18. Repeat products now merge only when the time, event, locality and source point match and the resolved pin agrees. The remarks must be at least 90% the same word for word, with the same numbers and the same negation and status words. An NWS "Corrects previous" report replaces the earlier wording. Every merge keeps all source IDs and lists differing text by source in `alternateRemarks`. Unassigned reports are deduplicated the same way. Against live Census, the Hallandale pair and the 2 NW Fort Lauderdale I-95 correction pair each appear once. Broward shows 9 records from 11 sources and Miami-Dade 10 from 10. Added ten offline tests, including changed details, contradictions, numbers, later times and other source points that stay separate. All 250 Python tests passed.
- **M6.4.5** · 3 min 12 s against the 20 min ETA, 16 min 48 s under, from 19:30:37 to 19:33:49 EST on December 18. Every county record now carries `sourceIds`, `mappedPoint` and one `locationStatus`: located, text, unavailable, uncertain, conflict or missing. A Census county outage returns HTTP 200 with every report unassigned in the same record shape, deduplicated, and `locationStatus: "unavailable"`; it previously returned raw records. A road outage now costs one Census call per request instead of one timeout per report, and marks the response `partial`. The office-wide response and the NWS outage status are unchanged. Against live Census, Miami-Dade returns 2 located and 8 text records and Broward 2 located and 7 text. Added three API tests and documented the county view in the [technical specification](RESEARCH_SDD.md#planned-map-layers) and the [user guide](fourforces/README.md). All 253 Python tests passed.
- **M6.4.6** · 1 min 41 s against the 20 min ETA, 18 min 19 s under, from 19:34:33 to 19:36:14 EST on December 18. All 253 Python tests, six JavaScript tests and both saved brief replays passed. Replaying the archive through the county view against live Census returned `ok` for both counties with no unassigned records. Miami-Dade shows 10 records from 10 sources, 2 located. Broward shows 9 records from 11 sources, 2 located, with the Hallandale pair and the I-95 correction merged. [Final county replay](RESEARCH_STREET_FLOOD_SOURCES.md#final-county-replay)
- **M6.5.1** · 2 min 24 s against the 25 min ETA, 22 min 36 s under, from 20:27:33 to 20:29:57 EST on December 18. Flood and Flash Flood reports leave the current layer 6 hours after the NWS event time and Coastal Flood reports after 12 hours. Reports more than 10 minutes in the future or without a time zone are left out. The county view now returns only current reports, each with `expiresAt`, plus `checkedAt`, `agedCount` and `futureCount`, including during a Census outage. Retrieval times never extend a report. Popups show the NWS event time in Eastern time and keep source-stated times in the verbatim remarks. This closes the age item left open in M6.2; supplementary feed access remains. Moved the county API tests to times relative to the clock and added two age tests. All 255 Python tests passed. [Freshness and time rules](RESEARCH_SDD.md#planned-map-layers)
- **M6.5.2** · 2 min 25 s against the 20 min ETA, 17 min 35 s under, from 20:30:06 to 20:32:31 EST on December 18. Added [`fakes/storm_archive.py`](fourforces/fakes/storm_archive.py). It replays the June 2024 archive with Weston's report 30 minutes before the test clock, so June 12 reports are current and June 11 reports have aged. Three marked synthetic rows add a current Miami-Dade pin, a county-line point and a report without a point. Census is replaced by the stepped county line and the four road pairs the archive names. An API test confirms located, text, merged, unassigned and aged records in both counties. It also found that `agedCount` counted the whole office feed; it now counts only the county view's records after merging. All 256 Python tests passed.
- **M6.5.4** · 1 min 30 s against the 45 min ETA, 43 min 30 s under, from 20:33:56 to 20:35:26 EST on December 18. Added [`web/street-reports.mjs`](fourforces/web/street-reports.mjs). Only current `located` reports with a valid point become keyboard-focusable pins, newest first. Popups give the NWS event time in Eastern time, the publisher, place, removal time, verbatim remarks, every source ID and alternate wording, and a link only to the NWS report layer. All report text is set as text, never markup. The orange pin with a surface-colored ring is distinct from the NWS outlines and FEMA fills in both themes, and each marker's title and alt text name the event, place and time in English or Spanish. Built before M6.5.3, so the module is tested offline (5 tests) but not yet shown in **Layers**.
- **M6.5.5** · 1 min 24 s against the 30 min ETA, 28 min 36 s under, from 20:35:33 to 20:36:57 EST on December 18. Unpinned current reports go to a list with their place, time and a bilingual reason for text, uncertain, conflict, missing and unavailable records, and for a located record whose point is unusable. `watchExpiry` redraws at each report's `expiresAt`, so aged reports leave the pins and the list while the map stays open. Added 3 tests. All 14 JavaScript and 256 Python tests passed.
- **M6.5.3** · 9 min 10 s against the 35 min ETA, 25 min 50 s under, from 20:38:39 to 20:47:49 EST on December 18. Added a bilingual **Street reports** switch as the fourth Water switch in **Layers**, plus a report list below the NWS notices. The switch alone fetches `/api/storm-reports` for the selected county, refreshes on the server's `refreshAfterMs` (at least 60 s, 30 s after a failure), restarts on a county change and stops when switched off. It shares no state with the NWS notices, FEMA zones or the brief, and loading it made no Tavily or Claude call. Fixed one defect: a feed outage returns a structured 503 with empty lists, which first read as "No recent NWS reports"; it now reads "Reports unavailable". At 360 px in Spanish the four switches exceed the panel height; the panel scrolls, and the layout test now checks that the last switch is reachable. Added `test_street_map.py` (3 headless Chrome runs: both counties, both languages, light and dark, desktop and phone widths, popup by keyboard, leaving Water, feed outage). All 259 Python and 14 JavaScript tests passed.
- **M6.5.6** · 2 min 30 s against the 40 min ETA, 37 min 30 s under, from 20:54:04 to 20:56:34 EST on December 18. Added `streetStatus`, one bilingual state for the switch and the list: off, loading, available, empty, partial, stale and unavailable. Each shows the last NWS update (now `retrievedAt`; M6.5.3 had shown the server's check time) and a coverage note that reports are preliminary and sparse and closures are checked separately. Empty and unavailable states say flooding may still be occurring. A failed refresh keeps the last good reports for 30 minutes, matching the server, marked out of date. Notes count aged-out reports and reports with unusable times. Added 3 JavaScript tests and a headless Chrome check for failed street lookups. All 260 Python and 17 JavaScript tests passed. [Street layer states](RESEARCH_SDD.md#planned-map-layers)
- **M6.5.7** · 2 min 35 s against the 30 min ETA, 27 min 25 s under, from 20:57:41 to 21:00:16 EST on December 18. Added a keyboard-only headless Chrome matrix: Miami-Dade and Broward, English and Spanish, light and dark, 1280 and 360 px. It tabs to the switch, turns it on with Space, checks the counts and list reasons, closes the panel with Escape and confirms focus returns to **Layers**, checks pin colors per theme, opens a popup by keyboard and confirms no horizontal scroll and no Tavily or Claude call. Finding: at phone width the page opens on Doral, so the downtown Miami pin is off-screen while the status says "1 on the map"; panning shows it. All 264 Python and 17 JavaScript tests passed, and both saved replays ran.
- **M6.6.1** · 1 min 8 s against the 25 min ETA, 23 min 52 s under, from 21:22:16 to 21:23:24 EST on December 18. Checked FL511, Broward's roadway update, Miami-Dade's closure pages and City of Miami notices. FL511 has no confirmed public API and allows re-use only with FDOT's written consent. Broward's page is free text with no per-notice times, and its terms require written permission for reuse beyond credited fair use. Miami-Dade's pages refused automated requests (HTTP 403). Decision: closures stay attributed lookup links, and the app never states a road is closed or open. This shrinks M6.6.2–M6.6.5 (see the note above the M6.6 table). [Official closure sources](RESEARCH_STREET_FLOOD_SOURCES.md#official-closure-sources-m661)
- **M6.6.2** · 3 min 28 s against the 35 min ETA, 31 min 32 s under, from 21:34:46 to 21:38:14 EST on December 18. Added [`closure_match.py`](fourforces/closure_match.py) (functions only) as the gate for any future closure source. A notice matches a street report only when it is in the same county, current (dated with a time zone, started and not ended), on the same segment (within about 60 m of the pin and on one of the two streets the report names) and in a direction the report allows. Partial lane closures stay partial. Expired, future, undated, other-county, other-segment and other-direction notices are counted by reason and never read as open. A flood report alone, even one saying "closed", never establishes a closure. Several matching notices are all kept with their agencies, never merged. Located records now keep the two normalized street names they were pinned from (`roads`). Added 13 tests; all tests passed.
- **M6.6.3** · 2 min 16 s against the 15 min ETA, 12 min 44 s under, from 21:42:43 to 21:44:59 EST on December 18. Added [`fakes/closure_notices.py`](fourforces/fakes/closure_notices.py): six synthetic notices per county on the street each county's current archive pin names (Biscayne Blvd in Miami-Dade, Dixie Hwy in Broward): active full closure, expired, northbound only, southbound partial lanes, the same road name placed in the other county, and undated. Against the replayed archive, each county's pin matches the active, northbound and partial notices and excludes the rest by reason. A report stating "southbound" drops the northbound notice. Found that the other county's same-named copy placed inside this county is excluded by segment, not county, which is the intended layering. Added 2 tests; all 279 Python tests passed.
- **M6.6.4** · 2 min 33 s against the 20 min ETA, 17 min 27 s under, from 21:52:37 to 21:55:10 EST on December 18. Added `RoadClosureFeed` ([`road_closure_feed.py`](fourforces/road_closure_feed.py), one class) and `/api/road-closures?county=`, separate from `/api/storm-reports`. With no approved source it returns `links-only` with FL511 and the county page (Miami-Dade's is linked unread, since it refused automated requests). With a source it returns the county's notices, `retrievedAt`, and closure status for each pinned report; a failed refresh keeps the last notices for 30 minutes as `stale`, then returns 503 `unavailable` with the links. A closure outage leaves street reports unchanged, and a street report outage only empties the per-report statuses. Added 2 API tests; all 281 Python tests passed.
- **M6.6.5** · 3 min 20 s against the 25 min ETA, 21 min 40 s under, from 21:57:42 to 22:01:02 EST on December 18. Every street report popup and list entry now has a bilingual closure line. Today it reads "Closure status unknown. A flood report does not show whether the road is closed; check the official sources." with links to FL511 and the county page. With an approved source, each matching notice is shown separately and attributed, for example "Test transportation agency reports 2 of 3 lanes on Biscayne Blvd closed southbound, from … until further notice.", with a note that it is separate from the NWS report. Loading, unavailable and out-of-date closure data each have their own wording. Closure links must be https on FL511, Miami-Dade or Broward hosts. Closures load alongside reports but never hold them back, and popups read the latest closures when opened instead of redrawing markers (a redraw had left two popups open). Added 3 Node tests and 2 headless Chrome runs; all 283 Python and 20 JavaScript tests passed.
- **M6.6.6** · 4 min 38 s against the 15 min ETA, 10 min 22 s under, from 22:04:30 to 22:09:08 EST on December 18. Added a headless Chrome matrix for closures: Broward in Spanish and English and Miami-Dade in Spanish, desktop and phone, light and dark. Each run checks by keyboard that the pinned report shows exactly the three matching fixture notices with agency, direction and lanes, never an opening, then that a closure-source outage shows the unavailable line while the pin stays. Fixed a keyboard defect: Escape did not close a map popup opened from a focused pin, FEMA zone or area marker, because Leaflet only listens when the map itself has focus. The page now closes it and keeps focus on the item that opened it. Tests also target the newest popup, since a closed one fades out briefly. All 286 Python and 20 JavaScript tests passed, and both saved replays ran.

### M6.7 A14 execution · December 22, 2026

- Targeted A14 interval: **05:41:09–05:42:53 UTC, 1 min 44 s**, against the revised **30–45 min** test ETA. The first environment command could not use uv's inaccessible cache, so checks ran in the existing repository `.venv`.
- `test_storm_reports.py`, `test_storm_report_locations.py`, `test_closure_match.py` and `test_street_map.py`: **75 passed** in 24.40 s, including both counties' duplicate/correction handling, ambiguous and unlocated points, age and expiry, official segment/direction/time matching, desktop/mobile and keyboard layer behavior.
- `test_app.py -k 'storm_reports or road_closures'`: **6 passed** in 3.30 s, including county response shape and source outages.
- A separate initial targeted run passed 47 in 29.45 s; the complete files above were then run to include resolver and closure cases excluded by that filter. Final regression evidence is 75 + 6, with no failures. `git diff --check` passes.
- **A14's targeted county and browser acceptance checks passed.** The complete M6.7 regression and documentation close-out are recorded below.

### M6.7 full regression and guide/demo close-out · December 22, 2026

- M6.7 work interval: **05:55:07–06:08:03 UTC, 12 min 56 s**, against the existing **90–150 min ETA** (120 min target). The interval includes locked dependency setup, both Python matrix runs, Node/replay checks, guide/demo edits and final documentation checks. The first sandboxed attempt could not bind localhost; the full suite then ran with loopback access. A 3.11 package sync also needed network access after the sandbox's uv cache/DNS attempt failed.
- Full Python CI suite: **471 passed on Python 3.11** in 171.25 s and **471 passed on Python 3.13** in 181.39 s. This includes A14 across report parsing, duplicate/correction and expiry, county/junction assignment, separate closure matching, browser interactions, both counties, keyboard access and desktop/mobile layouts.
- Browser module tests: **40 passed**. Both offline replay exports (`demo.json` and `demo_board.json`) wrote non-empty FourForces Watch HTML reports. No live search was needed for the replays.
- Updated the main run guide, map guide and demo notes for the current Layers/Map details behavior, FEMA initial visibility and dismissal, both-county street reports and optional NASA footprint walkthrough. `git diff --check` passed. Remote GitHub CI is still pending publication.
- **M6.7 local close-out complete.**

### Phase 4 dependencies

```mermaid
flowchart LR
    S["M6.1 · Find sources"] --> Q["M6.2 · Qualify sources"]
    Q --> I["M6.3 · Ingest reports"]
    I --> L["M6.4 · Locate and deduplicate"]
    L --> M["M6.5 · Map observations"]
    Q --> C["M6.6 · Check official closures"]
    C --> A["M6.7 · Verify A14"]
    M --> A
```

**Ready when** a resident can tell where and when flooding was reported and which source confirms it. If no usable feed exists, show the coverage gap and keep the affected work open.

## Checks for every phase

- [x] Run the full browser-enabled acceptance suite on Python 3.11 and 3.13, all Node browser-module tests and both offline replay exports. A1–A14 and both saved replays pass locally; see the M6.7 execution log above.
- [x] Exercise the single-page map in English and Spanish at mobile and desktop widths, including keyboard use, light and dark themes and source failures; covered by the full headless browser suite.
- [x] Update [the user guide](fourforces/README.md) and [demo notes](fourforces/video/README.md) for the shipped map behavior.

## Other backlog

These items remain separate from the 31–57 hour flood-map estimate.

### On-map Layers control

| Step | Completion check | Range (min) | Target | Actual |
|---|---|---:|---:|---:|
| Layers UI | **Done** · Put the FEMA and two NWS switches in an on-map panel. The new Chrome keyboard checks passed for both county views. | 20–40 | 30 min | 4 min 48 s |
| Layers verification | **Done** · Run existing map checks, review the desktop and mobile layout, and update the guide. | 10–20 | 15 min | 6 min 15 s |

Original estimate **30–60 min**, with a **45 min** target. Total actual time **11 min 3 s** (33 min 57 s under target).

- **Layers UI** · 4 min 48 s against 30 min (25 min 12 s under), measured from 11:51:01 to 11:55:49 EST on December 15, 2026. Verified the Water shortcut, switch focus, dismissal and language change in Miami-Dade and Broward on desktop and mobile.
- **Layers verification** · 6 min 15 s against 15 min (8 min 45 s under), measured from 11:55:49 to 12:02:04 EST. Checked the layout in the running app, adjusted the mobile panel for longer translated statuses, and updated the guide and demo notes. All 178 pytest cases including A9–A12, six JavaScript tests, and both offline replays passed.

### Broader interface redesign

- [x] Front end UX/UI rework (`fourforces/web/`), with a design pass before any code (2–3 h). **Done December 23, 2026** in 9 steps, M4.16–M4.24: 1 h 30 min 49 s against the 3 h 55 min sum of step estimates. [Before and after](docs/redesign/8-summary.md). The original brief was:
  - Research: who opens it (resident on a phone, in Spanish, in a hurry) and the top tasks: "is anything happening near me?", "what about X?", "where do I check live?".
  - Information architecture: area-first landing (the four forces summary for my area), then drill into a topic; keep "unknown" honest and visible.
  - Mobile first: one column, large tap targets, sticky area picker; check at 360 px.
  - Visual system: type scale, spacing, status colors (blue = information, yellow = unknown, red = search failed), force symbols, light/dark; reuse the validated palette.
  - States: loading (Tavily → Claude steps), empty, no match, unavailable, error, cached; skeletons instead of spinners where possible.
  - Content: plain-language labels in EN/ES, short headlines, dates as "today / until Tue 16 Dec", source names before URLs.
  - Accessibility: WCAG AA contrast, keyboard and screen reader pass, `prefers-reduced-motion`, no color-only meaning.
  - Deliverables: wireframes for landing / topic / board, then implementation, screenshots in light/dark at 360 / 768 / 1280 px, tests for the new views.
- [ ] Follow-up: test with a real screen reader (VoiceOver, and TalkBack on a phone). Step 7 checked the accessibility tree and keyboard only (30–45 min).

### Immigration policy and enforcement briefs

Scope agreed: **A + B + help links**. Out of scope: **C** (real-time sightings).

- **A · Policy and official decisions** (287(g) agreements, city/county votes, state laws, court rulings). Low risk.
- **B · Already-reported operations** (ICE/DHS press releases, news about Krome or enforcement operations), every claim attributed to its source. Medium risk.
- **Help resources as lookup links only** (rapid-response hotline, legal aid, ICE detainee locator). Know-your-rights advice comes only from legal-aid organizations, never written by Claude.
- **Excluded · C · Real-time sightings / agent locations.** Our evidence model (approved, dated publishers, no social media) cannot verify them; false rumors cause panic, a false "nothing found" gives false safety, and agent locations raise legal and personal-safety risks. Would be a separate product (community intake, moderation, push, legal review), weeks of work.

New rules on top of R1–R6:
- Never name or identify individuals (detainees or officers) or private home addresses.
- Attribute loaded language to its source ("according to ICE…").
- No-match wording: "No publicly reported operations found. This does not mean there is no activity." (not "status unknown").
- Not a natural hazard: new "community" category (closer to Track 1 in IDEAS.md). Revisit Haitian Creole for this topic.

Tasks (estimated ≈ 3.5–4.5 h of technical work):
- [ ] 0. Confirm scope and no-match wording with the team (30 min).
- [ ] 1. Verify sources: official (`ice.gov`, `dhs.gov`, `miamidade.gov`, state), news (WLRN, Miami Herald, El Nuevo Herald…), help links (45 min).
- [ ] 2. Code: topics `immigration_policy` (~30-day freshness) and `immigration_enforcement` (~72 h) in `miami.json`; topic-specific prompt rules; "no personal names" check; EN/ES templates (1–1.5 h).
- [ ] 3. Tests: cited policy change, ICE release with attributed language, unconfirmed news report labeled as such, personal name removed, no-match wording (1 h).
- [ ] 4. Docs: PRD and SDD scope and limits (30 min).
- [ ] 5. External review by an immigrant legal-aid organization before any public launch (days, outside the tech team).

## Delivery history

### December 14, 2026

- [x] Upper-right four-element filter, shared topics, filtered board requests and per-element marker statuses.
- [x] Source cards with Tavily alone, optional Claude summaries and visible request errors.
- [x] One Python class per file, shared `keys` module, and separate test doubles.
- [x] Verified the live Doral brief, both offline replays and 118 tests.

<details>
<summary>Earlier starter alignment and Miami-Dade pilot checklist</summary>

These are historical decisions. The current [code layout](RESEARCH_SDD.md#5-code-layout-and-operating-limits) supersedes the original single-file plan.

#### 1. Simplify the code layout

- [x] Replace the five-module plan (`contracts.py`, `search.py`, `synthesize.py`, `brief.py`, `tests/`) with one script: `fourforces/brief.py`.
- [x] Inside `brief.py`, keep clear sections: models → config loading → Tavily search → Claude synthesis → template fallback → CLI.
- [x] Mirror `quickstart/claude.py`: reuse its `check_env()` and `explain()` patterns, `DEFAULT_MODEL = "claude-sonnet-5-5"`, `--model` flag, `rich` output.
- [x] Expose an importable helper, like `ask()` in the quickstart: `brief(topic, area=None, lang="en") -> dict`.
- [x] Keep `fourforces/miami.json` as the only config file.

#### 2. Add the folder README

- [x] Create `fourforces/README.md` with the same shape as `quickstart/README.md`: what it does, required keys, `uv run` commands, "Extending it".
- [x] Commands to document:
  - `uv run fourforces/brief.py --topic road_closures --area doral --lang es`
  - `uv run fourforces/brief.py --topic heat --lang en --json`
  - `uv run fourforces/brief.py --topic storms --no-claude` (source cards only)

#### 3. Align Tavily usage with the skill

- [x] Change `search_depth` from `"basic"` to `"advanced"` in the code and in [RESEARCH_SDD.md](RESEARCH_SDD.md) R2 (matches `quickstart/claude.py` and `.agents/skills/tavily-search/SKILL.md`; costs 2 credits).
- [x] Re-read `.agents/skills/tavily-sdk/SKILL.md` and `references/search.md` before writing the search code.
- [x] Use `include_usage=True` to print credits per run.
- [x] Map Tavily errors (`InvalidAPIKeyError`, `UsageLimitExceededError`, timeouts) to `search_state = "unavailable"` with a plain message.

#### 4. Keep tests small

- [x] One file, `fourforces/test_brief.py`, covering A1–A8 with mocked Tavily and Claude responses.
- [x] One fixtures file, `fourforces/fixtures.json`, including the G20 Doral closures (Dec 12–16, 2026) as a real-world case.
- [x] Add pytest with `uv add --dev pytest`; run with `uv run pytest -q fourforces`.

#### 5. Update the docs

- [x] [RESEARCH_SDD.md](RESEARCH_SDD.md) section 5: replace the five-file table with the single-script layout above.
- [x] [RESEARCH_SDD.md](RESEARCH_SDD.md) section 6: test command becomes `uv run pytest -q fourforces`.
- [x] [RESEARCH_PRD.md](RESEARCH_PRD.md) "Starting point": mention `fourforces/` as a third folder alongside `quickstart/` and `langchain-deepagents/`.
- [x] [README.md](README.md) "Where to start" table: add a `fourforces/` row and a run example.
- [x] `.env.example`: add optional `ANTHROPIC_MODEL=` (no values committed).

#### 6. Open questions

- [x] Ask Enrique whether older FourForces code exists elsewhere. Answer: no older code; `fourforces/brief.py` is the implementation.
- [x] Confirm `miami.gov` and `fl511.com` return results through Tavily. Result (2026-12-12): `fl511.com` only returns live list pages (`/List/Alerts`) → removed from search domains, kept as lookup link. `miami.gov` is indexed but returned no road-closure notices in news mode → kept, low yield; consider `general` mode or extra City of Miami sources.
- [x] ~~Confirm the full list of NWS forecast zones for Miami-Dade.~~ Dropped: zones are not used by the code (only `FLZ173` verified).
- [x] Decide whether the FastAPI endpoint stays a stretch goal. Decision: it stays optional.

#### 7. Search and summary caching

- [x] 10-minute cache (PRD milestone 4): reuse the Tavily search and the Claude summary for identical requests; keep the original search time and re-check notice expiry on every hit.

#### 7b. Miami-Dade close-out (2026-12-12)

- [x] Show conflicting reports (⚠ marker + note) — PRD P0.
- [x] Show provider outcome, latency, cache and usage per run — SDD section 5.
- [x] Regenerate `fourforces/demo.json` with the current code.
- [x] Live-test all six topics. Fixes from the test: irrelevant results now end as `no_match`; `cbsnews.com` limited to `/miami`; `jobs.miamidade.gov` excluded; Claude told to skip off-topic evidence; Tavily timeout 10 → 20 s.
- [x] Media check: `miamiherald.com` and `elnuevoherald.com` return nothing in Tavily → removed. Added `telemundo51.com`, `univision.com/local/miami-wltv`, `wlrn.org`.
- [x] Water topics: `coastal_flooding`, `boil_water`, `beach_water_quality` (sources verified, lifted-notice rule, tests, live run → `no_match` today, as expected).
- [x] Guard against tavily-python's silent keyless mode when `TAVILY_API_KEY` is missing (→ `unavailable`).
- [x] Security pass: strip terminal escapes/bidi from untrusted text, escape all rendered fields (incl. `--replay`), tag-safe evidence JSON, http(s)-only URLs, segment-exact path prefixes, drop invented links/emails/phones, secret scan of repo and history (clean). 10 security tests.
- [x] CI/CD: GitHub Actions (`.github/workflows/ci.yml`) runs `uv sync --locked`, the offline tests and a `--replay` smoke test on Python 3.11 and 3.13 on every push and PR (no secrets needed).
- [x] Graphical view, option A: `--html FILE` writes a static HTML report (status badge with icon + label, findings with citation links, source cards, light/dark, CSP with no scripts, all text escaped). Option B done: `--board` runs every topic in parallel and writes a four-column board (Air/Water/Fire/Land) with Google Maps links per card (to the first finding's place, else the area) and per finding. `matched` is informational blue, never the status green. Option C done in the web app: Leaflet + OpenStreetMap map with the 35 areas, click to pick, result color per area (static reports keep map links).
- [x] Board visuals (3 steps): (1) topics with findings first, empty topics collapsed in `<details>`, page label once; (2) cards show finding count, first-sentence headline, "latest: publisher · 2 days ago", blue emphasis vs. muted empty cards, map link only where there are findings; (3) force symbols 💨💧🔥⛰️ next to each name. Mobile: 1 column under 420 px.
- [x] Notice timeline ("When it applies" / "Cuándo aplica"): static inline SVG in every HTML brief and board section, one bar per finding over the days in its `applies_at` (else cited source published → stated end), dashed "today" line at generation time, hover via SVG `<title>` (no scripts), undated findings not drawn, window 7–45 days, ticks thinned under 640 px. Series blue validated in light (#257de0) and dark (#338ced).
- [x] Web app (`fourforces/app.py` + `fourforces/web/`, mirroring the original project's `app.py` + `web/`): one page with area/topic/language, live progress over Server-Sent Events (Tavily hosts, then Claude), brief and board rendered with the report HTML, shareable `?run=` links, and a `?demo=1` mode that plays the 60-second video in one window.
- [x] All 34 Miami-Dade municipalities in `miami.json` (28 added 2026-12-12), each with a verified official domain (home page title, or Tavily results from the city's own pages when the site blocks bots) and OpenStreetMap coordinates. Old domains kept where cities moved.
- [x] NWS alerts from `api.weather.gov` (PRD P1): `nws_events` per topic in `miami.json`; point query per area, Florida alerts naming Miami-Dade for the county; official sources with their own end time (expire on their own, also on cached replays); skips tests, cancellations, expired and non-NWS URLs; failure is a note, not a state change; 10-minute cache per area; `NWS:` in the provider line; tests offline via `conftest.py`. Live 2026-12-12: works; only a Rip Current Statement was active (no topic maps it yet).
- [x] Topic `rip_currents` (Water): NWS Rip Current Statement / High Surf / Beach Hazards alerts, Tavily over weather.gov + local media, lookup links to the NWS Miami surf zone forecast and Miami Beach Ocean Rescue. Live 2026-12-12 (Miami Beach, ES): `matched`, cited the active Rip Current Statement until Sun 13 Dec 7 PM.

</details>

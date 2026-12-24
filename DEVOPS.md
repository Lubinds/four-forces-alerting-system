# Local development and CI

The GitHub Actions [CI workflow](.github/workflows/ci.yml) checks pushes and pull requests on Python 3.11 and 3.13. It installs locked dependencies and Chrome with system dependencies, runs Python acceptance and browser tests, runs Node module tests, and renders saved brief and board examples. Tests and replay commands use fake providers and require no API keys. Installation requires network access.

## Reproduce the checks

Run from the repository root with uv and Node.js available:

```bash
uv sync --locked --group browser
uv run --locked --group browser playwright install --with-deps chrome
uv run --locked --group browser pytest -q fourforces --junitxml=/tmp/fourforces-tests.xml
node --test fourforces/test_*.mjs
uv run --locked fourforces/brief.py --replay fourforces/demo.json --html /tmp/fourforces-demo.html
uv run --locked fourforces/brief.py --replay fourforces/demo_board.json --html /tmp/fourforces-board.html
```

Both HTML files must be nonempty and contain `FourForces Watch`. To match CI without changing the project environment, set `UV_PROJECT_ENVIRONMENT=/tmp/fourforces-ci-311` or `/tmp/fourforces-ci-313` and use `uv sync --locked --group browser --python 3.11` or `3.13` first; retain that environment setting for subsequent uv commands. Run browser suites sequentially on a development machine to avoid resource contention.

## No live network calls in tests

Every pytest test, locally and in CI, runs behind [`network_guard.py`](fourforces/network_guard.py). An outside connection is refused at once, and the test that made it fails with "Live network call blocked" and the host's name, even if the app handled the refusal. Chrome is started so that only the test server's address resolves. When you add a feed, add a fake for it in [`conftest.py`](fourforces/conftest.py) next to the other `no_live_…` fixtures. The guard does not cover the Node module tests or the replay commands.

## Troubleshooting

- Missing Chrome or shared libraries: rerun the Playwright installation command. Tests launch the Chrome channel.
- Invalid-link retrieval: an invalid county or mismatched municipality must stop automatic data requests after configuration. Beach-site loading waits for validation. The browser test leaves its fixture page before recording requests to exclude earlier requests.
- FEMA refresh tests: disable the initial overview before installing scripted responses. Close keyboard-opened popups with Escape so the details panel cannot intercept a close-button click.
- County searches: without a municipality, brief and element-board requests cover Miami-Dade and Broward separately. A county outage must leave the other county's result visible and identify the failure.
- Inspect remote failures with `gh run list --workflow ci.yml` and `gh run view <run-id> --log-failed`. Local success does not establish that an unpublished change passed on GitHub.

CI validates the app; it does not deploy it. Start localhost using the [application guide](fourforces/README.md#4-web-app). Keep credentials in `.env` and out of logs and commits.

## NOAA observation checks

The NOAA layer adds no secrets or CI network dependency. The autouse `no_live_noaa_water` fixture replaces the live feed with synthetic, time-stamped observations for Virginia Key and South Port Everglades. `test_noaa_water.py` verifies identity, values, datum/units, quality flags, independent county caches, bounded stale fallback and API errors. `test_noaa_water_map.py` checks desktop/mobile pins, English/Spanish popups, topic filtering and a Broward outage. `test_noaa_water.mjs` checks browser-side freshness and partial coverage. These files are included by the existing CI commands automatically.

Q4 adds an autouse `no_live_noaa_tides` fixture and `test_noaa_predictions.py` for prediction windows, values, high/low events, duplicate/conflicting rows, independent outages, expiry and request parameters. Browser checks cover English/Spanish predictions, both county prediction outages, and slow predictions updating an open popup without delaying observed levels. The Node tests also validate prediction age, reference and station matching. Manual live checks can additionally inspect `/api/noaa-tides?county=miami-dade` and `/api/noaa-tides?county=broward`; HTTP 200 alone does not mean usable predictions.

For a manual live check, run the local app and inspect `/api/noaa-water?county=miami-dade` and `/api/noaa-water?county=broward`. Expect one verified station per county. A successful directory response may explicitly report missing or unavailable observations; do not interpret HTTP 200 alone as a fresh reading. Choose Water → NOAA tides & water levels to show both pins. NOAA remains off until that dedicated map sub-item is selected. No Tavily or Claude credits are used by the station endpoint.

## USGS checks and operation

`test_usgs_water.py` covers the modern API adapter, county/series identity, units and gauge reference, signed flow, timestamps and quality, duplicate/conflicting records, per-record metadata expiry, bounded pagination, quota/backoff, independent caches and API behavior. `test_usgs_water_map.py` checks the opt-in Water sub-item, both counties, English/Spanish popups, keyboard/mobile layout, county outages, invalid/shared links, switching to NOAA/normal topics and the absence of paid searches. `test_usgs_water.mjs` checks browser-side age, units/reference and source status. All tests use the `no_live_usgs_water` fixture or injected request functions; no USGS key or upstream access is needed by CI.

Manual local checks: `/api/usgs-water?county=miami-dade` and `/api/usgs-water?county=broward`. Read `status`, timestamps and coverage fields rather than treating HTTP 200 as fresh data. In the map, open **Layers → ⋯ Map details → Water → USGS water levels & flow**. Both counties load without municipality selection, and the item remains off until selected. Keyless operation checks hourly; optional `USGS_API_KEY` enables 15-minute checks. The key is read by `keys.usgs()` and sent in `X-Api-Key` only. Keep it in `.env` and restart the server after edits. It is never included in API responses, source links or logs.

The source fetches recent surface-water values and joins station and time-series metadata. It does not use USGS's legacy WaterServices endpoint, sensor operational thresholds as flood thresholds, or station altitude as a measurement datum. County caches isolate source failures; 429 responses have a one-hour backoff. See [USGS operations and timing](USGS_IMPLEMENTATION_PLAN.md) for bounds, freshness and remaining coverage limitations.

## Latest local verification

NASA pixel footprints FP1–FP3, December 21, 2026 UTC: **471 tests pass on Python 3.11 (172.42 s JUnit time) and Python 3.13 (172.38 s JUnit time)**; all **40 Node tests** pass. Live 1280/360 px Chrome checks confirm visible shading, click details, zoom and popup fit with no paid calls. Syntax, whitespace and one-class-per-file checks pass. Actual **17 min 19 s vs 45–70 min ETA**, with individual actuals in the NASA plan. A FEMA timer-test race found during validation was isolated and stabilized before the final 3.11 full pass; app behavior is unchanged. Remote CI awaits publication.

NASA FIRMS F1–F6, December 20, 2026: Python 3.11: 470 passed (167.32 s); Python 3.13: 470 passed (170.53 s). All 38 Node tests, both replay exports, four final targeted Python 3.13 NASA browser checks, syntax, whitespace and one-class-per-file checks pass. Both live county endpoints and 1280/360 px Chrome views were verified with no paid searches. The Fire topic/layout expectations include NASA. The measured time record flags the early uninstrumented gap and overlapping documentation/verification; no reliable active total is claimed. Remote CI awaits publication.

USGS U1–U6, December 20, 2026: **427 tests passed on Python 3.11 (153.85 s) and Python 3.13 (156.12 s)** after the final per-record metadata-expiry fix. All **36 Node tests**, both replay exports, JavaScript syntax, whitespace and one-class-per-file checks passed. The restarted local endpoints returned usable data at 61 Miami-Dade and 18 Broward stations, with zero rejected rows. Total measured delivery: 31 min 07 s vs 4–6 h ETA. These are local results; remote CI awaits publication.

NOAA Q4, December 20, 2026: Python 3.11 passed 391 tests in 143.50 s and Python 3.13 passed 391 in 148.91 s. Six targeted 3.11 browser checks passed after correcting mobile popup width; the final full 3.13 run includes that correction. All 33 Node tests and both replay HTML checks passed. Live prediction adapters and all four local NOAA endpoints returned usable data for both counties. Q4 elapsed time was 13 min 41 s against its 45–60 minute ETA. One class per new Python file, JavaScript syntax and `git diff --check` checks passed. Remote GitHub verification awaits publication.

NOAA Q1–Q3, December 20, 2026: Python 3.11 passed 370 tests in 143.58 s; Python 3.13 passed 370 in 145.91 s. All 31 Node tests and both replay HTML checks passed. Final targeted 3.11 browser checks passed after the refresh/UI adjustment. Live adapter and local endpoint checks returned fresh data in both counties. The NOAA implementation has not yet been verified in a remote GitHub run.

December 20, 2026 UTC: Python 3.11 passed 348 tests in 133.68 seconds; Python 3.13 passed 348 in 138.48 seconds. All 28 Node tests passed. Both saved replays produced nonempty HTML containing the application title. Workflow YAML parsing, the Python matrix check and `git diff --check` passed. These runs used local macOS Chrome; the modified Linux workflow still needs a GitHub run after publication.

Remote verification subsequently completed: [GitHub run 50582792260](https://github.com/Lubinds/four-forces-alerting-system/actions/runs/50582792260) passed on Linux for Python 3.11 and 3.13, including Chrome installation, acceptance tests, Node tests and both report replays.

NOAA sub-item follow-up: 62 map browser checks, 13 street-map checks and 33 Node tests passed. Final desktop/mobile checks confirm NOAA is off by default, its direct Water sub-item starts no paid search, shared links preserve the selection, and the normal Water board cache still works after leaving NOAA.


## NASA FIRMS operation and checks

Set the free NASA area-API key as `FIRMS_MAP_KEY` in `.env` and restart localhost. It is read with `import keys` / `keys.firms()` only on the server. NASA requires it in the request path, so never log upstream request URLs or raw exceptions. Endpoint responses and browser source links contain no key. No new CI secret or dependency is required.

Inspect `/api/firms?county=miami-dade` and `/api/firms?county=broward`. HTTP 200 includes explicit source status; `not_configured`, unavailable and valid empty results are different. Both views share one regional cache with separate NOAA-20/21 results. Normal refresh is 15 minutes, failed refresh retry five minutes, and HTTP 429/401/403 retry one hour. Empty results reflect only returned observations, not an absence of fires. County assignment additionally needs Census county boundaries; geometry failure prevents pins and returns unassigned records.

`test_firms.py` covers UTC midnight, expiry, product/quality/coordinates/units, invalid and empty CSVs, duplicate identity, polygon attribution, cache concurrency, missing keys, partial failures, stale retention, retry/rate-limit policies, bounded requests and credential containment. `test_firms_map.py` covers off-by-default behavior, both counties, bilingual keyboard/mobile popups, shared/invalid links, source switching and no paid requests. `test_firms.mjs` checks browser-side acquisition aging and county statuses. The autouse `no_live_firms` fixture supplies synthetic CSVs and county polygons; no NASA or Census network access is needed by CI. Existing workflow test globs include these files automatically. See [F1–F6](FIRMS_IMPLEMENTATION_PLAN.md) for dated live observations and timing caveats.


NASA pixel-footprint checks: `test_firms.mjs` additionally validates physical scan/track dimensions at Dade and Broward latitudes, centroid preservation, county-line crossing and rejection of absent/invalid dimensions without a nominal fallback. `test_firms_map.py` verifies both counties' rectangles, direct rectangle click details, zoom-button behavior, English/Spanish explanations, mobile popup fit, panel dismissal, stable paths/open details during refresh, stale styling, invalid dimensions, expiry and topic switching using real Leaflet. Live localhost checks confirmed shading, click details and popup fit at 1280 and 360 px without paid requests. Static assets are served without caching; refresh localhost to pick up the frontend update. No new key, package or Python production class is needed.

The full Python 3.11 run exposed an existing FEMA timer-test race: popup auto-pan could move the viewport and consume a scripted response when the popup closed. The timed-refresh case now disables auto-pan in its own page setup; other popup tests continue to cover app auto-pan. Application FEMA behavior is unchanged. The two isolated cases pass on 3.13, and the corrected full 3.11 rerun passes. See the [FP1–FP3 record](FIRMS_IMPLEMENTATION_PLAN.md#pixel-footprint-follow-up-fp1fp3) for final counts and actual time. Remote GitHub CI awaits publication.


## M6.2 / A14 follow-up · December 22, 2026

M6.2 source qualification was reconciled in 42 seconds. Current NWS service fields and time rules were rechecked against the 72-hour ArcGIS layer and Directive 10-517. City of Miami 311/FloodTracker and Broward RAIN remain candidates with the specific feed, reuse and timestamp gaps listed in the source register. Broward crowdsourced reports are out of scope; no provider was added.

A14 targeted regression passed in 1 min 44 s: 75 map/replay cases across report parsing, county/junction assignment, repeat/correction and age rules, closure matching and the street-map desktop/mobile browser suite; then six storm-report/closure API cases. The complete local M6.7 regression then passed on Python 3.11 and 3.13 (471 each), plus all 40 JavaScript module tests and both offline demo replays. The first pytest attempt could not bind localhost inside the sandbox; the full suites ran with loopback access. A 3.11 package sync required network access after the sandbox cache/DNS attempt failed. The run guide, map guide and demo notes were updated. Remote GitHub CI was not run and remains pending publication. See the [M6.7 timing log](TODO.md#phase-4).

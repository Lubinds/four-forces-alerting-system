# NASA FIRMS implementation

Status: complete for Miami-Dade and Broward. Final record: **2026-12-20 23:51:28 UTC**. Started December 20, 2026 at **17:49:05 UTC**. Original P3 estimate: **3–5 hours**, midpoint target **4 hours**. Actuals measure recorded wall-clock intervals, including checks and documentation; F5 verification and F6 documentation overlap, so their durations must not be summed; estimates remain the original engineering baseline.

| Step | Completion criterion | Severity | ETA (min) | Target (min) | Started UTC | Actual / variance | Status |
|---|---|---|---:|---:|---|---|---|
| F1 | Verify FIRMS access, current products, fields, coverage, latency and county assignment. | S3 | 30–60 | 45 | 17:49:05 | Shared F1–F3 interval below | Complete |
| F2 | Implement bounded acquisition, validation, identity, confidence and county normalization with fixtures. | S4 | 35–55 | 45 | Shared F1–F3 | Shared F1–F3 interval below | Complete |
| F3 | Add cached API and explicit missing-key, empty, partial, stale and unavailable states as applicable. | S4 | 25–40 | 32.5 | Shared F1–F3 | Shared F1–F3 interval below | Complete |
| F4 | Add an opt-in Fire sub-item, bilingual detection popups and source/status information for both counties. | S5 | 30–50 | 40 | 23:36:00 | 1 min 16 s / −38 min 44 s | Complete |
| F5 | Verify time/coordinate/quality failures, duplicates, county coverage, mobile/keyboard behavior, CI and live access. | S6 | 40–65 | 52.5 | 23:37:16 | 13 min 27 s / −39 min 03 s | Complete |
| F6 | Update source register, technical/user/DevOps documentation and to-do with actual time and limitations. | S7 | 20–30 | 25 | 23:42:20 | 9 min 08 s / −15 min 52 s (overlaps F5) | Complete |
| **Total** | | | **180–300** | **240** | | **6 h 2 min 23 s wall time; active total unavailable** | **Complete** |

Satellite thermal detections will be a dedicated Fire sub-item, off by default and separate from NWS fire-weather warnings. Both counties must load without municipality selection or paid searches. Detections identify satellite-observed thermal anomalies, not a confirmed wildfire, fire boundary, smoke plume or street-level location.

```mermaid
flowchart TD
    A["F1 Verify source and access"] --> B["F2 Validate detections and counties"]
    B --> C["F3 Cache and API"]
    C --> D["F4 Opt-in Fire sub-item"]
    D --> E["F5 Verification"]
    D --> F["F6 Documentation and actual time"]
    E --> G["Verified delivery and final time log"]
    F --> G
```

## Source/access decision and timing caveat

F1–F3 were implemented in one shared block ending **23:36:00 UTC**. The last earlier clock reading was 17:51:49 UTC, followed by a large clock/credential-handoff gap. The complete shared interval is **5 h 46 min 55 s wall time** against a combined **122.5 min target**; the gap includes uninstrumented work and cannot honestly be reported as active coding or split retrospectively into individual actuals. F4 and later steps use separate recorded boundaries. Original estimates remain unchanged. No simulated engineering durations are substituted for measured time.

Verified NASA's area API and VIIRS attribute table on December 20, 2026. NOAA-20 and NOAA-21 are current; the table lists S-NPP coverage ending November 2, 2026, so S-NPP is intentionally excluded from current requests. Area queries use two UTC calendar days, then retain only the preceding 24 hours by acquisition time. A free `FIRMS_MAP_KEY` is required and is present in `.env`. URLs containing it never reach the browser or error messages.

- [NASA area API: access, products and day ranges](https://firms.modaps.eosdis.nasa.gov/api/area/)
- [NASA VIIRS attributes, coverage, pixel dimensions, confidence and FRP](https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html)

F2: bounded CSV, strict UTC/coordinates/product/quality checks, exact observation identities and validated Census polygon assignment by pixel centroid. Points outside both county polygons are excluded; shared-boundary points remain unassigned. Different satellites/overpasses remain separate observations.

F3: one locked regional cache serves both counties, with independent product results, 15-minute normal refresh, 5-minute retry (60 minutes for HTTP 429/401/403). Missing-key, valid-empty, partial, unavailable and retained-stale states are distinct. Failed refresh never extends the 24-hour acquisition window. Census failure prevents county pins instead of falling back to overlapping bounding boxes.

F4: **Fire → NASA satellite detections** remains off by default, including when the whole Fire element is selected. Both county endpoints load together. No municipality selection, Tavily or Claude requests. Bilingual popups disclose acquisition/retrieval time, confidence, satellite/version, pixel dimensions and FRP in MW. Keyboard pins and constrained mobile popups follow the existing direct-data overlays.

Source research used the available web search/extraction fallback: Tavily MCP was not available and `tvly` was not installed. The official NASA API and attribute pages were read rather than guessing source URLs or field meanings.

## Verification and completion

Python 3.11: 470 passed (167.32 s); Python 3.13: 470 passed (170.53 s). All 38 Node tests and both saved replay exports pass. Four additional final Python 3.13 NASA browser checks pass (8.09 s), including the shared-link prompt correction. Existing Fire-topic expectations now include the third, opt-in NASA topic; desktop/mobile checks keep each element's sub-items on one row and avoid horizontal page overflow. Python AST confirms one class in `firms_feed.py` and no classes in the source/fixture functions modules. JavaScript syntax and whitespace checks pass. No dependency or CI-secret changes were needed; the existing workflow includes the new tests automatically. These are local macOS/Chrome results, not a new remote GitHub CI run.

The live source and restarted localhost API checks succeeded for both counties at 23:37–23:41 UTC on December 20: Miami-Dade returned a valid empty result and Broward returned one NOAA-21 centroid detection. NOAA-20 returned valid empty data. Live desktop (1280 px) and mobile (360 px) Chrome checks confirmed a visible detection, popup fit, no browser errors and no paid brief/board requests. The key was explicitly checked absent from API response bodies. These dated counts can change and do not establish incident or safety status.

F5 ended at **23:50:43 UTC**. F6 started while F5 was running; their overlap is **8 min 23 s**. Total elapsed wall time from the original start is **6 h 2 min 23 s**, including the uninstrumented F1–F3 handoff/clock gap. Reliable post-gap recorded wall time (from 23:36:00 UTC) is **15 min 28 s**. A separate active-work total or individual F1/F2/F3 actuals cannot be reconstructed. Use the original 3–5 hour engineering ETA and the documented caveat when comparing future work; do not treat the gap as coding effort.


## Pixel footprint follow-up (FP1–FP3)

Started **2026-12-20 23:59:07 UTC**. Original estimate for this follow-up: **45–70 min**, target **57.5 min**. Record each sequential step separately using UTC boundaries, including testing time. This is separate from the original F1–F6 delivery and its timing gap.

| Step | Scope | Severity | ETA (min) | Target | Start UTC | Actual / variance | Status |
|---|---|---|---:|---:|---|---|---|
| FP1 | Confirm size/orientation semantics; implement shaded, approximate scan/track rectangles and click details for both counties. | S4 | 15–25 | 20 min | Dec 20 23:59:07 | 1 min 41 s / −18 min 19 s | Complete |
| FP2 | Verify dimensions, invalid sizes, expiry/refresh, county coverage, click/keyboard, languages and mobile behavior; run relevant regression checks. | S6 | 20–30 | 25 min | Dec 21 00:00:48 | 14 min 15 s / −10 min 45 s | Complete |
| FP3 | Update user/source/design/DevOps documents and to-do; record actuals and remaining limitations. | S7 | 10–15 | 12.5 min | Dec 21 00:15:03 | 1 min 23 s / −11 min 07 s | Complete |

Footprints use each detection's actual scan/track dimensions when valid. They are approximate pixel rectangles, not fire perimeters. County assignment remains by centroid; pixels may cross county boundaries. Size is never inflated to make detections look larger at county zoom.

FP2 progress: five focused Chrome checks passed (10.27 s); live desktop/mobile shading, footprint click and popup fit passed without paid requests. All 40 Node checks passed. Full Python 3.13 regression: 471 passed (173.28 s). Final Python 3.11 rerun also passes all 471 after stabilizing the existing FEMA timer test; detailed final results follow below.


FP1–FP3 completed **2026-12-21 00:16:26 UTC**. Total measured follow-up: **17 min 19 s actual vs 45–70 min ETA**, **40 min 11 s under the 57.5 min target**. These are sequential wall-clock intervals, including source review, implementation, test authoring, failures/reruns, full regression runs and documentation. The new follow-up has no timing gap or overlapping steps. FP1 ended December 21 at 00:00:48 UTC; FP2 ended at 00:15:03 UTC; FP3 ended at 00:16:26 UTC. This follows a UTC midnight boundary.

Delivered: orange shaded rectangles from each assigned detection's scan/track km, with shared bilingual click details and a zoom-to-footprint button. Actual dimensions stay fixed at every zoom; scan is drawn east/west and track north/south using a mean-radius Earth approximation. NASA's area CSV provides no rotation/corners, so the UI labels these approximate north-aligned pixels. They are not fire perimeters. County attribution remains by centroid; pixels can straddle county lines. Invalid dimensions leave the center marker with an explanation, without inventing a 375 m fallback. Stale footprints use lighter fill/dashed borders; refresh, expiry and source switching keep rectangles and markers synchronized. Opening NASA details closes the Layers panel to expose mobile popup controls.

Final verification: **471 tests pass on Python 3.11 (172.42 s JUnit time) and Python 3.13 (172.38 s JUnit time)**; **40 Node tests pass**. Five focused NASA browser cases passed (10.27 s). The initial full 3.11 run had one unrelated FEMA refresh-test failure, and its isolated rerun passed. Investigation found popup auto-pan could consume an extra scripted viewport response. The test now fixes its own viewport by disabling popup auto-pan; production FEMA behavior is unchanged. Both focused cases pass on 3.13 (7.26 s), and the corrected full 3.11 rerun passes all 471. Geometry checks cover reported physical dimensions, invalid/missing sizes and county-line crossing. Browser lifecycle checks cover stable paths/open details on refresh, stale styling, expired/hidden removal, both counties, keyboard entry, direct rectangle clicks, languages and mobile fit. Syntax, whitespace and one-class-per-Python-file checks pass. No new Python production code, dependency, credential or API call was required.

Live desktop/mobile checks on December 21 around 00:04 UTC confirmed the current Broward detection's shading and direct rectangle click details. The zoomed footprint was visibly larger than the center icon (217 × 184 screen pixels at desktop inspection zoom; 154 × 131 on mobile), while its geographic size remained fixed. No browser errors or paid brief/board requests occurred. These screen dimensions are inspection results, not sensor dimensions. Synthetic fixtures verify both Dade and Broward even when live Dade is empty. User, source, product, design, DevOps and to-do documentation are updated. Remote CI still awaits publication.

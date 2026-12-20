# NOAA Tides & Currents implementation plan

Status: Q1–Q3 complete and locally verified. Scope: verified station pins and latest observed coastal water levels for Miami-Dade and Broward. Tide predictions remain a later increment. Priority P1 in the [structured-source roadmap](RESEARCH_OSINT_SOURCES.md#delivery-priority-and-estimated-completion).

## Q1–Q3 execution log

Started December 20, 2026 at 15:44:25 UTC. Actuals measure wall-clock elapsed time per step, including its checks and documentation; record separate final regression time so it is not counted twice. Q1–Q3 are a subset of the full N1 plan below, not additional work to sum with it.

| Step | Deliverable | ETA | Target | Started UTC | Actual | Variance vs target | Status |
|---|---|---|---|---|---|---|---|
| Q1 | Verify stations and county coverage | 30–60 min | 45 min | 15:44:25 | 1 min 11 s | −43 min 49 s | Done 15:45:36 UTC |
| Q2 | Water station pins and NOAA links | 30–45 min | 37.5 min | 15:45:36 | 1 min 27 s | −36 min 03 s | Done 15:47:03 UTC |
| Q3 | Latest observed value, units, datum, time and freshness | 45–60 min | 52.5 min | 15:47:03 | 3 min 37 s | −48 min 53 s | Done 15:50:40 UTC |

Q1–Q3 actual subtotal: **6 min 15 s**, versus a 135-minute target (128 min 45 s under). This is agent wall-clock elapsed time in the current workspace; it does not recalibrate the original human engineering estimates. Final regression/documentation close-out started at 15:50:40 UTC, tracked separately against the 45–75 minute allowance.

Final close-out finished at **15:56:32 UTC**: **5 min 52 s** versus the 60-minute target (54 min 08 s under). Total delivery elapsed time: **12 min 07 s**, against the 150–240 minute release estimate (195-minute midpoint). No time is counted twice.

Verification: **370 Python tests pass on 3.11 and 3.13**, **31 Node tests pass**, both offline replay exports validate, and final targeted 3.11 browser checks pass after the refresh/UI adjustment. Python runs took 143.58 s and 145.91 s respectively. Live adapter checks and both localhost endpoints returned fresh observations. New Python modules pass the one-class-per-file check; `git diff --check` and JavaScript syntax checks pass. These are local checks; the new NOAA changes still need a GitHub run after publication.

## Verified stations and delivered contract

On December 20, NOAA's active `waterlevels` station list returned two stations within the reviewed coastal area (25.1–26.4° N, 80.9–79.9° W). Expanded metadata lists Water Levels and Tide Predictions with no removal date for either. Live `water_level` requests returned observations at 15:36 UTC for both.

| County | Station | Coordinates | Initial live check | Coverage limit |
|---|---|---|---|---|
| Miami-Dade | [8723214 · Virginia Key](https://tidesandcurrents.noaa.gov/waterlevels.html?id=8723214) | 25.7314, −80.1618 | 0.286 m MLLW, preliminary; flags `1,0,0,0` | Coastal point measurement, not street or inland coverage |
| Broward | [8722956 · South Port Everglades](https://tidesandcurrents.noaa.gov/waterlevels.html?id=8722956) | 26.081667, −80.11667 | 0.302 m MLLW, preliminary; flags `0,0,0,0` | Coastal point measurement, not street or inland coverage |

These are dated verification values, not current conditions. The committed directory contains station IDs and coordinates, not readings. Runtime observations come from NOAA.

- **UI:** Water → Coastal flooding & storm surge shows both station pins. Selecting Water shows them alongside its other layers; other individual topics and elements hide them. Municipality selection does not narrow NOAA coverage. No county dropdown or new topic was added.
- **API:** `GET /api/noaa-water?county=miami-dade|broward` returns the station directory plus `status`, `retrievedAt`, `checkedAt` and station `observation`. Unknown county returns 400. A valid directory returns 200 even when live observation status is `empty` or `unavailable`.
- **Observation:** `value`, `units: "m"`, `datum: "MLLW"`, UTC `observedAt`, `quality`, raw four-part `flags` and `qualityFlagged`. Requests fix `water_level`, `date=latest`, metric units, MLLW and GMT. NOAA's latest query covers the most recent 18 minutes.
- **Freshness:** independent per-county six-minute caches; one-minute backend retry after failure. Up to 30 minutes is recent, over 30 minutes is stale, and after two hours the value is withheld. Refresh failures preserve bounded prior values with a warning. Retrieval never extends observation age. Times over five minutes in the future and non-finite values are rejected.
- **Quality:** preliminary and verified status and flags are preserved. The first preliminary flag is a sample outlier count; remaining flags identify tolerance checks. The popup explains MLLW as a station reference and distinguishes the measurement from street flood depth.
- **Implementation:** `noaa_water.py` contains functions; `noaa_water_feed.py` contains the single `NoaaWaterFeed` class. Retrieval is keyless and invokes neither Tavily nor Claude. CI uses synthetic NOAA observations.

References: [active station metadata](https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels), [metadata API](https://api.tidesandcurrents.noaa.gov/mdapi/prod/), [data API](https://api.tidesandcurrents.noaa.gov/api/prod/), [quality fields](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html). Tavily CLI was unavailable; documentation was read with the available web tool and API responses checked directly.

Q1–Q3 total: 105–165 minutes; target 135 minutes. Focused regression and documentation close-out have a separate 45–75 minute allowance, giving the proposed release estimate of 150–240 minutes (2.5–4 h). The earlier full N1 plan (3–5 h) also includes tide predictions and broader integration scope.

## Implemented observation flow

```mermaid
flowchart LR
    A["Verified two-station catalogue"] --> C["Per-county NOAA water-level cache"]
    B["NOAA latest observed levels"] --> C
    C --> D["GET /api/noaa-water?county="]
    D --> E["Water / Coastal topic: both station pins"]
    E --> F["Bilingual level, MLLW, time, quality and freshness"]
```

## Original full N1 estimate and tracking

Original full-scope total: **180–300 minutes (3–5 hours)**, with a **240-minute planning target**. The N1 estimates below include predictions and remain the original baseline; they do not imply all N1 work is complete. Q1–Q3 actuals above record the authorized observation-only increment. Severity refers to task categories in [SEVERITY.md](SEVERITY.md).

| Step | Scope and completion criterion | Severity | ETA (min) | Target (min) | Actual / variance | Status |
|---|---|---|---:|---:|---|---|
| N1.1 | Verify NOAA station metadata, supported observation and prediction products, current access conditions, time zones, datum and units. Record suitable stations and geographic coverage for each county, including any gaps. | S3 | 30–60 | 45 | — / — | Planned |
| N1.2 | Define normalized response fields, freshness and cache rules, station-to-county coverage and map interaction. Specify observed versus predicted values, datum, units and quality flags; decide where the layer appears under Water. | S4 | 20–30 | 25 | — / — | Planned |
| N1.3 | Implement the NOAA client and normalization with timeouts, bounded requests, validation and offline fixtures. Preserve source IDs, observation times and provenance. Keep each Python class in its own file; use `import keys` if credentials are needed. | S4 | 40–55 | 47.5 | — / — | Planned |
| N1.4 | Add the app endpoint and shared cache. Return independent county coverage and explicit empty, partial, stale and unavailable states. A county request must not depend on a selected municipality. | S4 | 20–35 | 27.5 | — / — | Planned |
| N1.5 | Add the Water map control and station pins, bilingual popup and status text. Show observed and predicted values separately with station location, units, datum, timestamps and NOAA link. Preserve existing element/topic behavior and both counties' coverage. | S5 | 35–55 | 45 | — / — | Planned |
| N1.6 | Verify both counties, missing coverage, partial outages, invalid readings, datum/unit mismatches, stale/future timestamps and refresh behavior. Check keyboard access and mobile layout offline; run required Python, Node and replay checks. | S6 | 25–40 | 32.5 | — / — | Planned |
| N1.7 | Update the user guide, technical design, source register, DevOps notes and to-do with actual elapsed time, test results and remaining coverage limitations. | S7 | 10–25 | 17.5 | — / — | Planned |
| **Total** | | | **180–300** | **240** | **Unmeasured** | **Planned** |

## Dependencies

```mermaid
flowchart TD
    A["N1.1 Verify stations and supported products"] --> B{"Useful coverage confirmed?"}
    B -->|Yes| C["N1.2 Define response and map behavior"]
    B -->|No or incomplete| D["Record gaps and revise scope / ETA"]
    D --> C
    C --> E["N1.3 Build client and fixtures"]
    E --> F["N1.4 Endpoint and cache"]
    F --> G["N1.5 Water layer and bilingual display"]
    G --> H["N1.6 Acceptance and CI checks"]
    H --> I["N1.7 Documentation and actual-time log"]
```

## Proposed data flow and acceptance

```mermaid
flowchart LR
    A["NOAA metadata, observations and predictions"] --> B["Backend validation and cache"]
    B --> C["Station points and county coverage"]
    C --> D["Water map layer"]
    C --> E["Source status and timestamps"]
```

Implementation is complete when both counties have an explicit coverage result, appropriate available stations appear without municipality selection, and unavailable coverage is disclosed without inventing a local measurement. A nearby station may provide regional context; its county and representativeness must be stated. Do not label a station reading as street flood depth. Predictions and observations must retain their distinct meanings; comparisons require matching datum, units and time basis.

Q1–Q3 use the existing coastal topic and `/api/noaa-water` contract above. Prediction display and observed-versus-predicted comparisons remain planned. Direct feed retrieval does not invoke Tavily or Claude.

Source references: [NOAA web services](https://www.tidesandcurrents.noaa.gov/web_services_info.html), [CO-OPS API documentation](https://api.tidesandcurrents.noaa.gov/api/prod/). Product support, station availability and current usage requirements must be rechecked during N1.1.

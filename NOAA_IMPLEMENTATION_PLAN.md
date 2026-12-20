# NOAA Tides & Currents implementation plan

Status: planned; implementation has not started. Scope: coastal observations and tide predictions for the map covering Miami-Dade and Broward. Priority P1 in the [structured-source roadmap](RESEARCH_OSINT_SOURCES.md#delivery-priority-and-estimated-completion).

## Estimate and tracking

Total: **180–300 minutes (3–5 hours)**, with a **240-minute planning target**. Estimates include source verification, implementation, testing and documentation by one developer. Access delays or unsuitable coverage require a revised estimate after N1.1. Actual time remains unmeasured until execution; record start and finish times, active elapsed time and variance against target for each step. Track waiting time separately. Severity refers to the task categories in [SEVERITY.md](SEVERITY.md).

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

This plan proposes no new topic ID or endpoint name yet. N1.2 must decide how the control fits existing Water topics and whether any configuration, API contract or UI additions are needed. Direct feed retrieval should not invoke Tavily or Claude.

Source references: [NOAA web services](https://www.tidesandcurrents.noaa.gov/web_services_info.html), [CO-OPS API documentation](https://api.tidesandcurrents.noaa.gov/api/prod/). Product support, station availability and current usage requirements must be rechecked during N1.1.

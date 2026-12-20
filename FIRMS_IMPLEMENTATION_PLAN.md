# NASA FIRMS implementation

Status: in progress for Miami-Dade and Broward. Started December 20, 2026 at **17:49:05 UTC**. Original P3 estimate: **3–5 hours**, midpoint target **4 hours**. Actuals measure sequential agent wall-clock time, including checks and documentation; estimates remain the original engineering baseline.

| Step | Completion criterion | Severity | ETA (min) | Target (min) | Started UTC | Actual / variance | Status |
|---|---|---|---:|---:|---|---|---|
| F1 | Verify FIRMS access, current products, fields, coverage, latency and county assignment. | S3 | 30–60 | 45 | 17:49:05 | — | In progress |
| F2 | Implement bounded acquisition, validation, identity, confidence and county normalization with fixtures. | S4 | 35–55 | 45 | — | — | Planned |
| F3 | Add cached API and explicit missing-key, empty, partial, stale and unavailable states as applicable. | S4 | 25–40 | 32.5 | — | — | Planned |
| F4 | Add an opt-in Fire sub-item, bilingual detection popups and source/status information for both counties. | S5 | 30–50 | 40 | — | — | Planned |
| F5 | Verify time/coordinate/quality failures, duplicates, county coverage, mobile/keyboard behavior, CI and live access. | S6 | 40–65 | 52.5 | — | — | Planned |
| F6 | Update source register, technical/user/DevOps documentation and to-do with actual time and limitations. | S7 | 20–30 | 25 | — | — | Planned |
| **Total** | | | **180–300** | **240** | | **Unmeasured** | **In progress** |

Satellite thermal detections will be a dedicated Fire sub-item, off by default and separate from NWS fire-weather warnings. Both counties must load without municipality selection or paid searches. Detections identify satellite-observed thermal anomalies, not a confirmed wildfire, fire boundary, smoke plume or street-level location.

```mermaid
flowchart TD
    A["F1 Verify source and access"] --> B["F2 Validate detections and counties"]
    B --> C["F3 Cache and API"]
    C --> D["F4 Opt-in Fire sub-item"]
    D --> E["F5 Verification"]
    E --> F["F6 Documentation and actual time"]
```

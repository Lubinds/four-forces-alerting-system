# USGS Water Data implementation

Status: complete and locally verified for Miami-Dade and Broward. Ran December 20, 2026 from **17:15:16 to 17:46:23 UTC**. Original P2 estimate: **4–6 hours**, target **5 hours**. **Actual total: 31 min 07 s**, 268 min 53 s under the target. Actuals measure agent wall-clock elapsed time, including each step's checks and documentation, rather than human developer effort. Steps are sequential for timing; no time is counted twice.

| Step | Completion criterion | Severity | ETA (min) | Target (min) | Started UTC | Actual / variance | Status |
|---|---|---|---:|---:|---|---|---|
| U1 | Verify current API, access conditions, stations and usable water-level/flow parameters for both counties; record coverage and units. | S3 | 30–60 | 45 | 17:15:16 | 4 min 03 s / −40 min 57 s | Done 17:19:19 UTC |
| U2 | Implement bounded retrieval, station identity, units/reference, timestamps and quality normalization with offline fixtures. | S4 | 45–60 | 52.5 | 17:19:19 | 4 min 27 s / −48 min 03 s | Done 17:23:46 UTC; 20 tests pass |
| U3 | Add independent county caches and API with explicit missing, partial, stale and unavailable states. | S4 | 30–45 | 37.5 | 17:23:46 | 2 min 57 s / −34 min 33 s | Done 17:26:43 UTC; 25 tests pass |
| U4 | Add a dedicated, opt-in Water sub-item for both counties with bilingual station popups, source links and no paid searches. | S5 | 45–60 | 52.5 | 17:26:43 | 5 min 18 s / −47 min 12 s | Done 17:32:01 UTC; 30 Python/browser + 3 JS checks pass |
| U5 | Verify source failures, county isolation, freshness, unit/reference semantics, keyboard/mobile behavior, CI tests and live endpoints. | S6 | 60–90 | 75 | 17:32:01 | 6 min 41 s / −68 min 19 s | Done 17:38:42 UTC |
| U6 | Update source register, technical/user/DevOps documentation and to-do; record actuals and remaining limitations. Includes metadata-expiry review correction and final rechecks. | S7 | 30–45 | 37.5 | 17:38:42 | 7 min 41 s / −29 min 49 s | Done 17:46:23 UTC |
| **Total** | | | **240–360** | **300** | | **31 min 07 s / −268 min 53 s** | **Complete** |

## Delivered behavior

U1 verified the modern `/ogcapi/v1` API and joined recent `latest-continuous` records to station and time-series metadata. The December 20 source check found **95 series at 61 Miami-Dade stations**, and **22 series at 18 Broward stations**, within the prior 24 hours. These are dated sample counts, not fixed promises of coverage. Supported live parameters are `00065` gage height (`ft`, relative to the station's own zero) and `00060` discharge (`ft^3/s`). Different sublocations/time series must remain separate. Station altitude datum must never be presented as the reference for a gage-height measurement. No flood severity is inferred from USGS operational/sensor thresholds.

Station examples include C-8 Canal at NE 135 St at North Miami and C-7 Canal near Miami/Hialeah in Miami-Dade, and North New River Canal/S-11 structures and water-conservation sites in Broward. Much of Broward's available sample is western wetland/canal coverage; it is not a street-level sensor network.

USGS permits public API requests and supports optional `X-Api-Key` credentials for higher limits. Runtime code will read optional `USGS_API_KEY` through `import keys`, keep it in request headers only and use conservative hourly checks without a key (15 minutes with a key). Metadata will be reused for 24 hours where possible. Rate-limit/source failures will produce explicit states and bounded stale fallback, not empty-success claims. Browser/CI tests will use offline fixtures.

Sources: [OGC API guide](https://api.waterdata.usgs.gov/docs/ogcapi), [modern API migration](https://api.waterdata.usgs.gov/docs/ogcapi/migration/), [API key guidance](https://api.waterdata.usgs.gov/docs/ogcapi/keys/), [efficient queries](https://api.waterdata.usgs.gov/docs/ogcapi/efficiency/). Tavily MCP/CLI were unavailable; official documentation and direct public API responses were used.

USGS is its own Water sub-item, off by default and separate from NOAA and flood warnings. Selecting it shows attributed monitoring locations in both counties without municipality selection or Tavily/Claude searches. Measurements retain their own units, reference/datum, observation and retrieval times and quality information. A gauge reading does not establish street flood depth, road closure or a flood threshold. Station coverage and any unavailable parameters must be explicit.

## Delivered source coverage

| County | Verified locations | Supported current series | Coverage examples |
|---|---:|---:|---|
| Miami-Dade | 61 | 95: 68 gage height, 27 discharge | C-8 and C-7 canals, Tamiami/Black Creek/C-111 canals, Everglades/wetland sites |
| Broward | 18 | 22: 21 gage height, 1 discharge | North New River Canal / S-11 structures, western water-conservation areas |

These counts describe the December 20 live check, not a fixed station directory or a guarantee of comprehensive coverage. API discovery is dynamic and time-filtered. Groundwater-only and other parameters are outside this first release. The map contains point observations, not continuous flood polygons or street sensors. USGS distinguishes [gage height from water depth](https://waterdata.usgs.gov/blog/gage_height/); the app retains the gage reference and does not infer it from a monitoring location's altitude datum.

## API and data contract

`GET /api/usgs-water?county=miami-dade|broward` is independent of municipality selection. Unknown counties return 400. A valid request returns HTTP 200 with explicit `status` rather than relying on HTTP success to imply fresh data.

- **Envelope:** `county`, `source`, `status` (`ok`, `partial`, `empty`, `stale`, `unavailable`), `retrievedAt`, `checkedAt`, `nextCheckAt`, `refreshFailed`, `rateLimited`, `coverageLimited`, `recordCount`, `rejectedCount`, `duplicateCount`, `freshForSeconds`, `retainForSeconds`, `stations`. Some count/coverage fields are absent on a cold source failure.
- **Station:** source `id`, `county`, `name`, `lat`, `lon`, `siteType`, official `url`, station `status`, `readings`.
- **Reading:** `seriesId`, `parameterCode`, `statisticId`, numeric `value`, `units`, `reference`, UTC `observedAt`, `quality`, original `approvalStatus`, `qualifiers`, `sublocation`, `description`, and computed `status`. Values are withheld as `null` after retention expires. Different upstream/downstream series remain separate, even when they share a station and parameter.
- **Supported parameters:** `00065` gage height in `ft`, with `reference: local_gage_zero`; `00060` discharge in `ft^3/s`, with `reference: discharge`. No conversion to NOAA MLLW, NAVD88 or ground/street height is made. Negative discharge is retained; no flow direction or safety conclusion is inferred.

Retrieval joins three modern OGC collections: `latest-continuous`, `monitoring-locations`, and `time-series-metadata`. Latest queries use Florida state code `12`, county `086` or `011`, supported parameters, and a time window from 24 hours ago to five minutes ahead for clock tolerance. Only primary, instantaneous series with matching station/parameter/unit/statistic metadata are accepted. County metadata is authoritative, with a coordinate plausibility check against the county vicinity. Observation points must match the station vicinity.

Requests have 12-second timeouts and a 5 MB per-response cap. Latest discovery is bounded to three pages of 500 rows and 200 candidate station IDs; metadata queries use batches of at most 100 IDs. Pagination uses local offsets rather than following external URLs. Any truncation, missing/mismatched metadata, rejected rows or conflicting values produces partial coverage. Stable identity is station + time-series ID + observation time, not the provider's changing row UUID. Identical repeats are deduplicated; conflicting same-time series values are withheld.

## Freshness and credentials

These are application policies, not USGS delivery guarantees:

- Latest readings refresh hourly without a key, or every 15 minutes when `USGS_API_KEY` is configured. Station/series metadata is reused for 24 hours when possible. No key is required for the verified public requests, but USGS recommends one for higher request volumes.
- Optional credentials are read through `import keys` and sent only in `X-Api-Key`. Keys remain in `.env`; no value is sent to the browser, written in URLs or included in responses.
- Readings are recent for up to two hours, stale after two hours and retained for at most 24 hours from observation time. Retrieval time never extends observation age. Refresh failures label retained readings as stale, then withhold values beyond retention. County caches and failures are independent.
- Rate limits trigger a one-hour backoff. Other complete-refresh failures retry after one hour without a key or five minutes with a key. Metadata quota failures remain partial rather than becoming successful empty responses. `nextCheckAt` lets the browser respect server scheduling.

## Interface and verification

Choose **Layers → More → Water → USGS water levels & flow**. The item is off by default, including when whole Water is selected. Both counties remain in scope regardless of municipality. This is a direct-data item: it starts no Tavily/Claude request, hides Get brief while selected, and preserves shared links through `board_topic=usgs_water`. Selecting NOAA or a normal topic hides the USGS pins. The regular searched Water board retains its cache.

Popups show bilingual parameter names, source series/sublocation, native units/reference, timestamps in `America/New_York`, provisional/approved/unrecognized quality, qualifiers, retrieval time and the official station link. Popup width/height and map panning keep them readable on phones. Partial coverage and provider outages are disclosed per county; neither means a lack of flooding.

`usgs_water.py` contains retrieval/normalization functions. `usgs_water_feed.py` contains the single `UsgsWaterFeed` class. Python classes remain one per file. CI replaces USGS with synthetic fixtures and does not require network access or a key.

Initial U5 verification passed 426 tests on both Python versions. After the U6 metadata-expiry correction, **final Python 3.11 passed 427 tests in 153.85 s and Python 3.13 passed 427 in 156.12 s**. All **36 Node tests**, both replay exports, one-class-per-file checks, JavaScript syntax checks and whitespace checks passed. Focused cases include county/series identity, wrong units/references, null/non-finite/future/naive times, qualifiers, duplicate/conflicting values, missing metadata, quota, retention, mobile keyboard popups, source switching, shared links and no paid calls. The live adapter and restarted localhost endpoints returned 61 Miami-Dade and 18 Broward stations with no rejected rows. Remote GitHub verification awaits publication.

```mermaid
flowchart LR
    A["Latest continuous: county and time filters"] --> D["Validate identity, units, time and quality"]
    B["Monitoring locations: names, county, points"] --> D
    C["Time series: parameter, sublocation, computation"] --> D
    D --> E["Independent county caches"]
    E --> F["GET /api/usgs-water?county="]
    F --> G["Water / USGS sub-item: both counties"]
    G --> H["Bilingual source-attributed gauge popups"]
```

```mermaid
flowchart TD
    A["U1 Verify stations and API"] --> B["U2 Retrieve and normalize"]
    B --> C["U3 County caches and endpoint"]
    C --> D["U4 Opt-in USGS Water sub-item"]
    D --> E["U5 Tests and live verification"]
    E --> F["U6 Documentation and timing close-out"]
```

Documentation review in U6 identified and fixed sliding metadata expiry: each station/series metadata record now retains its own retrieval time, so reads or discovery of another record cannot postpone its 24-hour refresh. A dedicated regression test and the final full matrix passed after that correction. This additional verification is included in U6 elapsed time.

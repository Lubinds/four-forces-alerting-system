# Street flood source verification

Initial review on December 15, 2026 for [M6](TODO.md#phase-4). The candidate for a first release in Miami-Dade and Broward is the National Weather Service Local Storm Reports feed. It can support a map of recent **reported** flooding where a record identifies a verifiable road or intersection. Expect gaps between storm reports and use the county-specific sources below to check coverage and corroborate individual locations.

## National Weather Service data check

| Check | Result |
|---|---|
| Access and format | At 14:23:58 EST, the official 72-hour ArcGIS layer returned HTTP 200 for its schema and for a GeoJSON query for Florida flood reports from the Miami office. That query returned zero features. A separate national sample from the 24-hour layer returned two point records, which verified the response shape and timestamp fields. [NWS service](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer) · [72-hour layer](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2) |
| Time and cadence | NOAA publishes rolling 24-, 48-, and 72-hour layers and lists a 30-minute refresh interval. Reports are preliminary and event-driven. The schema includes `lsr_validtime`, GIS file time, and ingest time. Use the event time to age a record. Verify the field against the underlying text product where available. The rolling retention window gives no duration for a flooded road. [NWS service and fields](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer) · [NWS reporting directive](https://www.weather.gov/media/directives/010_pdfs/pd01005017curr.pdf#page=17) |
| Location and identity | The live layer has point geometry, state, locality, remarks, office and ArcGIS object ID. It has no dedicated county field or original product ID. Use the stated road and locality and verify them against county boundaries. Check revisions and repeat records before choosing a durable key. [Live layer schema](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2) |
| Reuse | Published NOAA/NWS material is generally public domain unless marked otherwise. Attribute the report to NWS and retain the report origin as available. Label any app-derived road resolution separately. NOAA lists the GIS service as experimental and gives no guarantee of timely web delivery. [NWS data terms](https://www.weather.gov/disclaimer) · [GIS service catalog](https://www.weather.gov/gis/IDP-GISRestMetadata) |

### Historical sample from both counties

The Iowa Environmental Mesonet archive returned 27 NWS Miami records for the June 11–13, 2024 local-date window. Filtering the results to Florida and flood events in the two counties yielded **10 Miami-Dade and 11 Broward** records. All 21 raw points were rounded to two decimal places, a grid spacing of about 1 km at these latitudes. The same county, time and point appeared twice in two pairs of Broward records. Use the archive for historical evidence and fixture design. Its operator describes it as incomplete and unofficial. [Archive sample](https://mesonet.agron.iastate.edu/geojson/lsr.geojson?wfos=MFL&sts=2024-06-11T04%3A00Z&ets=2024-06-14T04%3A00Z) · [Archive documentation](https://mesonet.agron.iastate.edu/request/gis/lsrs.phtml) · [IEM reuse terms](https://mesonet.agron.iastate.edu/disclaimer.php)

| County | Historical report | Implication for A14 |
|---|---|---|
| Miami-Dade | Downtown Miami at Biscayne Boulevard and NE 14th Street, June 11 at 19:26 UTC. The same NWS product also includes a separate observation at SW 1st Avenue and 10th Street. | Keep separate observations from the same product. Miami-Dade documents the Biscayne intersection. Verify road geometry before deriving a pin. [Original NWS report via IEM](https://mesonet.agron.iastate.edu/wx/afos/p.php?e=202406111928&pil=LSRMFL) · [Miami-Dade intersection reference](https://www.miamidade.gov/Apps/RER/PZImages/new_documents/Z2015000088/TS.pdf#page=74) |
| Broward | Weston Road and Emerald Estates Drive, June 12 at 21:39 UTC in the archive. The remarks cite a city report at 5:30 p.m. local time. | Preserve the source's distinct times. Weston's records confirm the road junction. Verify its geometry and the time semantics before deriving a pin. [Original NWS report via IEM](https://mesonet.agron.iastate.edu/wx/afos/p.php?e=202406122140&pil=LSRMFL) · [City of Weston road reference](https://www.westonfl.org/home/showpublisheddocument/7251/638699484129670000#page=54) |
| Broward | The Hallandale Beach report of flooding at NE 8th Avenue and East Hallandale Beach Boulevard appears in two products with the same event time and point. | Test deduplication across repeat products that describe the same observation. [Archived sample](https://mesonet.agron.iastate.edu/geojson/lsr.geojson?wfos=MFL&sts=2024-06-11T04%3A00Z&ets=2024-06-14T04%3A00Z) |
| Miami-Dade | The county mitigation report identifies several streets flooded in June 2024 and gives an event date range. | Keep event summaries available as historical references. A street pin in the current layer needs a usable time for that observation. [County mitigation strategy](https://www.miamidade.gov/resources/emergency/documents/lms-part-1-the-strategy.pdf#page=85) |
| Broward | The county's November 2026 update distinguishes partial flooding, closed segments and cleared roads. At Pine Island Road and Gatehouse Road, it reports two flooded northbound lanes and one open lane. | Preserve direction and partial-lane wording. A current closure requires separate official evidence for the matching segment, direction and time. [Broward roadway update](https://www.broward.org/Closures) |

### Census replay of the archived sample

On December 18, 2026, the M6.4.1 replay ran the same June 2024 archive through the current resolver against live Census TIGERweb county and road data. The archive is saved as [`fourforces/storm_report_archive.json`](fourforces/storm_report_archive.json). Rerun it with `uv run python fourforces/storm_report_replay.py`.

County assignment matched the archive for all 21 records: 10 Miami-Dade, 11 Broward, and the 3 Collier records were excluded. Only one record received a street pin. The table gives the expected outcome that M6.4.2 to M6.4.4 must reach.

| Report | Current result | What Census confirms | Expected outcome |
|---|---|---|---|
| Miami · SW 1st Ave and 10th St, June 11 18:53 UTC | Miami-Dade, text only. The pattern captured "the intersection of SW 1st Ave" as the first street. | SW 1st Ave crosses SW 10th St, not SE 10th St. The crossing is two points about 40 m apart, 0.7 km from the rounded report point. | Located at SW 1st Ave and SW 10th St, about −80.1955, 25.7644, if the unprefixed "10th St" is resolved by the unique crossing. |
| Miami · Biscayne Blvd and NE 14th "Steet", June 11 19:26 UTC | Miami-Dade, text only. The source misspells "Street", so no intersection is read. | Biscayne Blvd crosses NE 14th St once at −80.1891, 25.7883, 0.2 km from the report point. | Located if the resolver accepts this misspelling; otherwise text only. M6.4.3 decides. |
| Weston · Weston Road and Emerald Estates Drive, June 12 21:39 UTC | Broward, text only. | Census lists both roads within about 9 km, but its geometry has no crossing between them. Emerald Estates Dr is about 5 km from the rounded point. | Broward, text only. The sources cannot confirm a junction. The city road reference names it, so keep the report text and the city's 5:30 p.m. time. |
| Hallandale Beach · NE 8th Ave and East Hallandale Beach Blvd, two products: 202406111932 and 202406121914 | Two Broward text-only records. The street names sit in parentheses, which the pattern misses. The remarks differ by one word, so verbatim matching keeps both. | NE 8th Ave crosses E Hallandale Beach Blvd once at −80.1403, 25.9858, 0.5 km from the report point. | One Broward record located at that crossing, with both product IDs kept as sources. |
| North Miami · "a neighborhood near NW 145th St and NW 7th Ave", June 12 20:01 UTC | Miami-Dade, located at −80.2117, 25.9074. | The two streets cross once. | Review in M6.4.3. The report describes a home rescue in a neighborhood near the junction, not flooding at the junction itself. |

All other county records are locality descriptions, highway segments, airport areas or road ranges. They stay as text in their county.

After M6.4.3 the replay reaches each expected location: Miami SW 1st Ave and SW 10th St, Biscayne Blvd and NE 14th St, and both Hallandale products are located. Weston and North Miami stay in text. Pompano Beach's Dixie Hwy and Atlantic Blvd report is also located, at about −80.1262, 26.2316. After M6.4.4 the two Hallandale products appear as one located record with both product IDs. The 2 NW Fort Lauderdale I-95 report and its NWS correction also appear once, using the corrected wording and keeping the original text under its own source ID.

### Final county replay

On December 18, 2026 at the close of M6.4, the finished resolver ran the archive through the county view against live Census data. Both counties returned `locationStatus: "ok"` with no unassigned records.

| County | Records | Located | Text only | Merged repeats |
|---|---:|---:|---:|---|
| Miami-Dade | 10 from 10 sources | 2 | 8 | None |
| Broward | 9 from 11 sources | 2 | 7 | Hallandale NE 8th Ave pair; 2 NW Fort Lauderdale I-95 report and its correction |

| County | Located report | Pin |
|---|---|---|
| Miami-Dade | SW 1st Ave and SW 10th St, June 11 18:53 UTC | −80.1954, 25.7644 |
| Miami-Dade | Biscayne Blvd and NE 14th St, June 11 19:26 UTC | −80.1891, 25.7882 |
| Broward | NE 8th Ave and E Hallandale Beach Blvd, June 11 19:30 UTC, two products | −80.1403, 25.9858 |
| Broward | Dixie Hwy and Atlantic Blvd, Pompano Beach, June 12 19:09 UTC | −80.1262, 26.2316 |

Weston Road and Emerald Estates Drive, the North Miami neighborhood report, the Hallandale reports at "Hwy 1" and "near Federal Hwy", and the locality, highway, airport and road-range reports stay as text in their county.

## Other candidates

| Coverage and source | What it offers | Status |
|---|---|---|
| Miami-Dade · City of Miami FloodTracker and 311 | FloodTracker routes resident street and drainage reports inside city limits. The city's public 311 dataset identifies service-request points and the city lists a daily update. The county also offers a public request viewer. | Candidate for corroboration. Check for an observation time distinct from submission, a way to tell a verified road condition from a complaint, and a supported, reusable extract. [City FloodTracker](https://www.miami.gov/My-Home-Neighborhood/Solve-a-Problem/Report-Flooding) · [City data inventory](https://www.miami.gov/files/assets/public/v/1/document-resources/pdf-docs/data/city-of-miami-data-inventory-2025_508.pdf#page=3) · [County 311](https://www.miamidade.gov/311direct/) |
| Broward · Rapid Alert and Information Network (RAIN) | The county documents sensors installed in roadside drainage structures and links to a preliminary viewer. This is the most promising local supplement if the published measurements can be tied to actual roadway flooding. | Public program and viewer link confirmed. An anonymously queryable station feed, road-level measurement interpretation, station coverage and reuse terms are open. [RAIN project](https://mapbroward.org/public-works/) |
| Broward · Document the Floods | The county crowdsources photos and reported locations into a public ArcGIS dashboard. | Public dashboard confirmed. Check whether a supported public extract exposes a reliable observation timestamp and review status. Reuse of resident submissions and photos is unverified. [County project announcement](https://broward.org/resilience/Documents/RESILIENCE%20NEWSLETTER%20-%20MAY%202023.pdf#page=2) · [Public dashboard](https://crowdsource.broward.org/) |
| Both · SFWMD Flood Information Resource | The viewer combines current-event and historical reports, including public and protected content. | Use the public viewer as a reference. Dataset-specific access and reuse remain open for any import. [SFWMD public viewer](https://exb.geoapps.sfwmd.gov/SFPublic/?page=Page&views=Current-Flooding-Events%2CImpact-Areas%2CMap-Widgets%2CUSGS-High-Water-Marks) |
| Both · FDOT FL511 and county traffic notices | Sources for lane and road status on covered roads. FDOT documents a third-party data feed and data-use agreement. | Keep the public lookup and check agency notices for exact segment, direction and effective time. M6.6.1 found no public API and reuse only with FDOT's written consent, so FL511 stays a lookup link. [Official closure sources](#official-closure-sources-m661) [FL511 coverage and verification](https://www.fl511.com/faq) · [FDOT data-use agreement summary](https://teo.fdot.gov/architecture/architectures/statewide/html/agreements/agreement1.html) |
| Both · NOAA NCEI Storm Events | Historical county events with start and end times, coordinates and narratives. | Use as historical corroboration and for fixtures. Coordinates and date ranges in event summaries can cover several streets. [June 2024 episode records](https://www.ncei.noaa.gov/access/storm-events-database/event-details/1192731) |

## Official closure sources (M6.6.1)

Checked on December 18, 2026. No official closure source for either county currently allows the app to read closures automatically under terms that permit reuse in a public app.

| Source | Access | Reuse terms | What a notice gives | Decision |
|---|---|---|---|---|
| FDOT FL511 | The developer pages returned 404, so no public API was confirmed. The site lists web, app, social and personal notifications only. | Content is for individual use; re-use requires FDOT's express written consent, which FDOT grants through its data and video agreements. | Incidents, construction, lane closures and road and bridge closures on interstates, toll roads, Miami-Dade Expressway Authority roads and other major roads. County and city road coverage is not stated. Field schema not found. | Lookup link. Automation needs a signed FDOT data agreement, which is the builder's decision. [FL511 FAQ](https://www.fl511.com/faq) · [FL511 conditions](https://www.fl511.com/privacy) |
| Broward County roadway update | Public web page during events; no feed, RSS, ArcGIS layer or open-data dataset found. | Reproduction or other use requires Broward's written permission unless it is fair use with unaltered, credited content. The county disclaims timeliness and accuracy. | Free text: road and cross streets ("between A and B"), sometimes direction and lanes, closed, partial-flooding and cleared sections. No per-notice start, end or update time; only a page date. The page checked describes the November 18–20 event. | Lookup link. Without per-notice times a notice cannot establish a current closure under R3. [Broward closures](https://www.broward.org/Closures) · [Broward terms](https://www.broward.org/Terms) |
| Miami-Dade County road and lane closures | Both county pages returned HTTP 403 to automated requests; content and terms are unverified. | Unverified. | Unverified. | Lookup link. Check in a browser before any automation. |
| City of Miami notices | The notices page loaded but held no road closures. | Not reviewed. | None found. | Not used. |

**Decision.** Closures stay as attributed lookup links: FL511 for both counties, the Broward roadway update, and Miami-Dade's closure page. The app never states that a road is closed or open. A street report keeps "Closure status unknown — check the official sources" with those links. The M6.6.2 matching rules are written as the gate for any source added later, which must give segment, direction, lanes and an effective period. Requesting the FDOT data agreement is the most direct path to automated closures.

## M6.2 source qualification reconciliation · December 22, 2026

M6.2 is reconciled against the later M6.3–M6.6 implementation. The shipped layer remains NWS Local Storm Reports; it does not imply complete roadway observation coverage. The live 72-hour ArcGIS service still exposes point geometries and distinct `lsr_validtime` (time of report), `valid_time`, `idp_filedate` and `idp_ingestdate` fields, plus state, locality, remarks, office and GIS source. Its rolling 72-hour retention is not a road-clearance period. NWS says LSRs are preliminary, event-driven, valid upon issuance and have no product expiration time; downstream display ages are the app's conservative product rule (6 h for Flood/Flash Flood, 12 h for Coastal Flood). Keep event time separate from retrieval/GIS ingest time. [Current service fields](https://mapservices.weather.noaa.gov/vector/rest/services/obs/nws_local_storm_reports/MapServer/2) · [NWS Directive 10-517 §5.2.3–5.2.5](https://www.weather.gov/media/directives/010_pdfs/pd01005017curr.pdf#page=17).

| Candidate | Reconciled finding | Release status |
|---|---|---|
| City of Miami FloodTracker | Official City page says the ISeeChange reporting tool is for flooding/drainage concerns **inside City of Miami limits**; reports route to departments. It is not county-wide Miami-Dade coverage. No supported public observation export, verified-vs-reported flag, or distinct observed-time contract was established in this check. | Keep as a manual reporting/reference link; do not ingest or label a service request as a verified current road condition. |
| City of Miami 311 public dataset | City Data Explorer and its 2025 inventory identify a public, daily-updated ArcGIS point dataset, “City of Miami 311 Service Requests Since 2015.” County 311 public pages also show open requests and submitted times, but a request's submission/status is not a measured flood observation or proof that a road is passable. The county ArcGIS service is a CRM/map, not an approved flood observations contract. | Candidate for a later, narrowly scoped corroboration study. First inspect flood-specific fields, duplicate/status semantics, privacy and license metadata on the exact service. City limit only. |
| Broward RAIN | Broward's current Public Works/MAP page says roadway drainage sensors send measurements to a central platform and points to a preliminary HydroMetCloud viewer. It does not publish a supported anonymous API/schema, station-road mapping, units/threshold interpretation or application reuse terms. | Promising sensor source, still manual/reference only until a county-published supported feed and interpretation/reuse terms are verified. |
| Broward Document the Floods | County campaign/dashboard accepts public reports/photos, but the public ArcGIS Hub/dashboard did not expose readable records/contracts in this review. The county's 2023 announcement describes crowdsourced flood observations. Submission/photo rights, review state, exact observation time and supported export remain unverified. | Keep as a reference. Do not ingest photos or report pins until permission, privacy, moderation and a supported data interface are clear. |
| Broward road updates and FL511 | M6.6 confirmed that current publicly readable notices do not provide an automatable permitted feed with per-notice segment, direction and effective times for this app. | Links only; closure remains unknown unless an exact official notice is matched by the implemented contract. |

This closes M6.2's **source-review reconciliation**, not the candidate-source investigations. M6.3–M6.6 satisfy the first release through NWS observations, Census-verified point eligibility, conservative expiry, explicit unknown location reasons and a separately attributed closure check. The archived sample's raw and normalized replay remains the offline acceptance baseline. Do not count a broad 311 complaint or a crowdsourced report as an official closure, a verified road state, or proof of current street flooding.

### Reconciled follow-up

1. (Deferred) Request/inspect the exact City of Miami 311 ArcGIS item metadata and flood/drainage feature examples; verify field meanings, duplicate statuses, license and submission versus observation/update times. Its city boundary is an explicit coverage limitation.
2. (Deferred) Ask Broward for the RAIN supported feed contract and sensor-to-road mapping, then confirm measurement units, thresholds, timestamp, outages and reuse terms before adding a source.
3. (Deferred) Ask the Broward Document the Floods owner for a public, supported data export and written terms covering submissions, privacy, photos, moderation and timestamps.
4. (Complete) Keep road reports and current closure notices separate; run A14 across both counties against synthetic known cases and verify the live feed contract without treating an empty live response as safety evidence.

## Remaining source qualification

M6.3 ingests the NOAA Miami-office report layer through `/api/storm-reports`. The feed preserves the raw point and source metadata for later road matching. Supplemental access remains part of source qualification. M6.4.4 settled correction handling and M6.5.1 settled observation display age: 6 hours for Flood and Flash Flood reports and 12 hours for Coastal Flood reports. [Freshness and time rules](RESEARCH_SDD.md#planned-map-layers) [Ingestion and refresh contract](RESEARCH_SDD.md#planned-map-layers)

- Validate the spatial join against both county boundaries and resolve the named example intersections against an authoritative road network. Keep a locality-only report in text.
- Compare the live NWS schema with original reports, including corrections and records published after the event. Decide how long to show a recent observation when the publisher provides no clearance or end time.
- Confirm any supplementary provider's supported access and reuse, and check how each record represents time, location and verification. Retain historical and crowdsourced data as references while those checks are open.
- Use [A14](RESEARCH_SDD.md#map-acceptance-tests) to verify that the overlay distinguishes a successful check with zero reports, a failed check, stale reports, and a current official closure.

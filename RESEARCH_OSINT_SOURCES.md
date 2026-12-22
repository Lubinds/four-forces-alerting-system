# Public-source intelligence for FourForces

Reviewed December 19, 2026. Publicly available information can supplement the existing map and briefs for Miami-Dade and Broward. A publicly viewable page is not automatically a reusable or real-time data feed. This review identifies candidates; NOAA coastal station observations were subsequently integrated for both counties in Q1–Q3.

| Candidate | Coverage and potential | Decision and outstanding checks |
|---|---|---|
| [NWS Local Storm Reports](https://www.weather.gov/bgm/helpLocalStormReports) | Already used for street-flood reports. NWS includes reports from the public, spotters, officials and other sources, then publishes a quality-controlled but preliminary product. Miami's NWS office serves both counties. | Continue using the existing dated and attributed layer. A report is not proof a road is currently flooded or closed; location and source coverage can be incomplete. See [street-flood research](RESEARCH_STREET_FLOOD_SOURCES.md). |
| [City of Miami 311 service requests](https://www.miami.gov/Maps-Data/Data-Explorer) | Public point dataset for the City of Miami, not all of Miami-Dade; the [city inventory](https://www.miami.gov/files/assets/public/v/1/document-resources/pdf-docs/data/city-of-miami-data-inventory-2025_508.pdf#page=3) lists daily updates. | Candidate for corroboration or historical patterns, not a real-time county-wide layer. Verify a supported extract, flood categories, event versus submission time, location precision and reuse terms. A service request is not a verified road condition. |
| [Broward Document the Floods](https://crowdsource.broward.org/) | County crowdsourcing project for flood locations and photos. The landing page redirected to an ArcGIS hub that was not readable in this review. | Candidate for corroboration. Verify a supported public feed, dates, geographic accuracy, moderation, terms and photo permissions before integration. Do not infer current flooding from an old submission. |
| [RiskMap.US](https://riskmap.mit.edu/usa) | MIT describes a Broward-supported platform for crowdsourced flood information. | Investigate whether it remains operational and offers an authorized public feed, timestamps, review status and permitted reuse; county-wide or real-time coverage is unconfirmed. |
| [AirNow Fire and Smoke Map](https://fire.airnow.gov/) | Public smoke, air-monitor and fire information may complement the existing Air and Fire warning layers in both counties. | Candidate only: check supported feeds, licenses and local coverage. Satellite smoke may be above ground and is not visible through clouds or at night; it does not establish ground-level air quality. |

## Structured open-data formats

| Source | Published formats | Fit for this project | Integration status |
|---|---|---|---|
| [NWS API](https://www.weather.gov/documentation/services-web-api) | GeoJSON, JSON-LD, CAP XML, Atom, depending on endpoint | Warning boundaries and weather observations for both counties; alerts may require zone geometry lookup. | Alerts already integrated. |
| [FEMA NFHL](https://msc.fema.gov/msccontent/FEMA_Hazard_Products_Direct_Download.pdf) | Downloadable GIS geodatabases; map services provide online access | Effective flood-risk boundaries. Risk maps describe mapped hazard rather than current flood observations. | Already integrated through the existing FEMA adapter. |
| [NOAA CO-OPS](https://www.tidesandcurrents.noaa.gov/web_services_info.html) | JSON, CSV, XML through the data API | Observed levels and astronomical high/low tides at Virginia Key and South Port Everglades, with matching units and datum. | Observations and predictions implemented and locally verified in Q1–Q4. |
| [USGS Water Data](https://api.waterdata.usgs.gov/docs/ogcapi) | GeoJSON through OGC APIs | Primary instantaneous surface-water gage height and discharge, with verified station/series identity and native units. A gauge reading alone does not establish street flooding. An optional key supports more frequent checks. | Implemented for both counties; see [U1–U6 and timing](USGS_IMPLEMENTATION_PLAN.md). |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area/) | CSV area queries (implemented); other NASA map services also available | NOAA-20/NOAA-21 VIIRS centroids and approximate shaded pixel rectangles under Fire, with acquisition time, confidence, FRP and pixel dimensions. These are thermal detections, not incident perimeters. | Implemented for both counties; requires `FIRMS_MAP_KEY`. [F1–F6 contract/time log](FIRMS_IMPLEMENTATION_PLAN.md). |

Use GeoJSON as the common map representation for vector features. Backend adapters can convert JSON or CSV observations to points, retaining source IDs, observation time, retrieval time, units and quality flags. WMS supplies rendered map images rather than the underlying vector features. Direct structured feeds avoid Tavily and Claude calls for routine retrieval, but provider access conditions and rate limits still apply. NOAA, USGS and FIRMS observations are now integrated as separate opt-in map sub-items.

## Delivery priority and estimated completion

These estimates cover one developer verifying coverage, implementing adapters and map behavior, testing and documenting both Miami-Dade and Broward. They are planning estimates of engineering effort, not measured durations or calendar commitments. Source access and usable local coverage remain assumptions.

| Priority | Source | Deliverable | Effort | Cumulative effort |
|---|---|---|---|---|
| P1 | NOAA Tides & Currents | Observed coastal water levels and tide predictions under Water | 3–5 h | 3–5 h |
| P2 | USGS Water Data | Water-level and flow observations under Water, where stations support them | 4–6 h | 7–11 h |
| P3 | NASA FIRMS | Satellite fire-detection points under Fire | 3–5 h | 10–16 h |
| Existing | NWS alerts | Integrated warnings for both counties | Complete | — |
| Existing | FEMA NFHL | Integrated flood-risk zones for both counties | Complete | — |

Start with NOAA because it adds measured coastal conditions alongside existing warnings. USGS is now implemented following local station verification; FIRMS is now implemented as a separate Fire integration. Each new source starts with a 30–60 minute source check included in its estimate. City 311 and crowdsourcing investigations remain separate candidates, with no integration ETA until access and data suitability are established.

NOAA observations (Q1–Q3) and high/low tide predictions (Q4) are implemented for Virginia Key and South Port Everglades. The 3–5 hour estimate above remains the original full-scope baseline. Actual execution and final verification are tracked separately in the NOAA plan; Q4 has its own 45–60 minute ETA.

The [NOAA implementation plan](NOAA_IMPLEMENTATION_PLAN.md) preserves the original P1 steps and records Q1–Q4 delivery and actual time. Predictions are retrieved independently of observations and retain explicit coverage, retrieval and expiry information.

## Other public-report investigations

1. Inspect the City of Miami 311 and Broward crowdsourcing feeds with representative records; document field meanings, lag, coverage, access, retention and reuse terms. Keep both counties' coverage explicit.
2. If suitable, prototype each source separately as attributed, time-stamped **reported observations**, distinct from FEMA risk zones, NWS warnings and official road closures. Avoid personal information and do not republish user photos without permission.
3. Before release, add offline fixtures and tests for stale, duplicate, unlocated, unverified and unavailable reports, partial county coverage, and misleading closure claims. Show observation and retrieval times and link to the original source.

Tavily MCP and CLI were unavailable during this review; source pages were checked using the available web search. The Broward ArcGIS landing page and Miami's flood-reporting page could not be read directly, so their detailed fields and access conditions remain unverified.

USGS delivery: the [U1–U6 implementation plan](USGS_IMPLEMENTATION_PLAN.md) records the original 4–6 hour baseline, measured substeps, source verification and delivered contract. The live December 20 sample contained 95 supported series at 61 Miami-Dade locations and 22 at 18 Broward locations. This is a time-filtered surface-water subset, not comprehensive street or groundwater coverage. A dedicated, opt-in Water sub-item reads the modern OGC API directly without searched briefs.

NASA delivery: choose **Fire → NASA satellite detections** for both counties. A December 20, 2026 live check at 23:37 UTC returned one NOAA-21 detection assigned to Broward and none assigned to Miami-Dade; this dated sample is not a coverage guarantee. NOAA-20 returned a valid empty response. County attribution uses validated Census county polygons and denotes the pixel centroid only; boundary ambiguity or unavailable county geometry produces unassigned records without pins. S-NPP is excluded from current acquisition because [NASA's attribute/coverage table](https://firms.modaps.eosdis.nasa.gov/content/descriptions/FIRMS_VIIRS_Firehotspots.html) lists its coverage ending November 2, 2026. VIIRS has a nominal 375 m resolution, actual scan/track dimensions vary, and cloud/overpass gaps limit observations. Detection confidence describes quality rather than wildfire probability; FRP is pixel-integrated power in MW. A successful empty query never establishes that there are no fires.


NASA footprint follow-up: the browser derives a north-aligned rectangle from each centroid and the reported scan/track dimensions in km, using a local mean-radius Earth approximation. The area CSV does not supply rotation or authoritative corner coordinates; shading is an approximate pixel depiction, not an incident perimeter. No footprint is invented when dimensions are invalid or absent. County attribution remains by centroid, and rectangles are not clipped to county borders. The same direct feeds serve both counties without extra searches. [FP1–FP3 estimates, actuals and checks](FIRMS_IMPLEMENTATION_PLAN.md#pixel-footprint-follow-up-fp1fp3)

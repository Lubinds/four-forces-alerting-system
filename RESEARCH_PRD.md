# FourForces Watch product requirements

**Pilot** · Miami-Dade County, Florida · [Build Day track 3, Ready for Anything](IDEAS.md)

**Next release** · Flood mapping on the existing English and Spanish web page

A resident or commuter should be able to answer **“What has been reported near me, when does it apply, and where can I verify it?”** FourForces summarizes public sources. It never issues an official alert.

This document describes the experience residents need. The [technical specification](RESEARCH_SDD.md) defines the evidence rules and acceptance cases. The [delivery plan](TODO.md#flood-map-roadmap) tracks work, estimates, dependencies and completion.

## Resident problem

After a storm, a Doral commuter sees a report of water on the road. A flood warning may cover a wider area, the route may cross a mapped risk zone and the road may still lack a current closure notice. Each source answers a different question. Combining them into one warning color would hide those distinctions.

| Resident question | What can answer it | What remains unknown |
|---|---|---|
| Is there an active warning here? | A current National Weather Service (NWS) notice with its stated scope and period | Conditions on an individual street |
| Is this location in a mapped flood zone? | A published Federal Emergency Management Agency (FEMA) zone, its code and effective date | Whether water is present now |
| Where was flooding reported? | A dated report with a verified location and source | Conditions beyond the observed place and time |
| Is my route closed? | A current official closure notice identifying the relevant road segment and direction | The status of any other segment or direction |

## Available today

The [local web app](fourforces/README.md#4-web-app) uses Leaflet and OpenStreetMap on a single page. One map shows Miami-Dade and Broward. Residents narrow a search with a map marker, which also selects its county. Water shows live NWS warnings and an independent FEMA overlay with color-coded zones and a bilingual legend. The notice list preserves text and source links when an alert has no drawable boundary.

1. Choose **Miami Beach → Water → coastal flooding**. The element buttons in **Layers** narrow the menu and board. **Storm** also appears under Water and covers flood and flash flood watches and warnings.
2. Request one brief or the filtered board. FourForces checks approved public agencies and, for configured topics, local news and active NWS alerts. The filter itself starts no paid search.
3. Inspect the scope, dates and source links in English or Spanish. Claude can summarize the evidence. With only Tavily configured, the web app shows source cards.
4. For a road question, switch to **Land → road closure**. A reported observation of flooding alone leaves the closure status unknown.

### Pilot requirements

| Priority | Requirement | Acceptance condition |
|---|---|---|
| P0 | Cover the four elements | All [10 topics](RESEARCH_SDD.md#2-coverage) work for a configured area or the whole county. Shared topics appear under either applicable element and once on the full board. |
| P0 | Make every finding traceable | A resident can open its source and identify scope and applicable time. A county-wide count keeps its county label in a neighborhood brief. |
| P0 | Preserve facts across languages | English and Spanish preserve numbers, units, directions, times and uncertainty. |
| P0 | Communicate gaps and disagreements | Expired information, a successful search with no match and an unavailable search have distinct meanings. Conflicting reports retain their attribution. |
| P0 | Inform, never alert | Each view identifies the product as a summary of public sources. Instructions require attribution to the source that gave them. |
| P1 | Control repeat searches | Cached results show the original search time, respect expiry and report provider usage. |
| P1 | Include structured evidence | Eligible NWS alerts carry their own source and end time. A failed NWS check is disclosed. |

## Flood map requirements

**Phases 1–3 passed A9–A13.** The web map, NWS feed and FEMA zones cover both counties. The app and CLI use county-specific municipal publishers and lookup links. The county acceptance checks cover older links, invalid scope, shared notices and delayed results. [Map acceptance cases](RESEARCH_SDD.md#map-acceptance-tests)

| Phase | Item | What residents should be able to do | Case |
|---|---|---|---|
| 1 | M1 · Water controls | Select Water and toggle individual layers without losing the area, map position or existing brief. Read each layer's availability and last update. | A9 |
| 1 | M2 · Active warnings | Select a warning boundary to see the event, affected area, expiry and official notice. Still read a valid notice when its boundary is missing. | A10 |
| 2 | M3 · FEMA flood zones | Inspect a mapped zone's code and the FIRM panel's effective date at the selected point independently of active warnings. Identify missing zone or panel coverage. | A11 |
| 2 | M4 · Legend | Distinguish risk zones, current warnings and area search results by text and visual cues in either language and theme. | A12 |
| 3 | M5 · Broward County | Switch between Broward and Miami-Dade. The selected county governs the places, map, sources, results and links. Existing Miami-Dade links keep working. | A13 |
| 4 | M6 · Street reports | Open a dated report at a verified street location, see who reported it and check any closure separately. Ambiguous reports retain their stated scope in text. | A14 |

### What a blank map means

A resident must be able to distinguish a hidden layer, a layer still loading, a successful check with no features, missing coverage and a failed or outdated check. A blank map never establishes that a location is safe. If only one source fails, the other layers and source-linked briefs should remain usable.

The scope excludes water-depth predictions, property-level determinations, automatic route advice and push alerts. Street-level coverage depends on finding suitable dated, location-specific reports for each county.

## Delivery and release criteria

The Miami-Dade pilot includes the CLI, bilingual web app, filtered board, source cards, timelines, cache and saved replays. Keep [A1–A8](RESEARCH_SDD.md#6-acceptance-tests) passing throughout the map work. In the [Spanish Doral walkthrough](fourforces/video/README.md), a resident should be able to identify which road segment a notice covers, when it applies, who published it and what remains unknown.

| Milestone | Walkthrough that demonstrates completion |
|---|---|
| Phase 1 · Warning map | Toggle an active boundary, open its official notice and show how the app handles a second notice without geometry. |
| Phase 2 · First combined map | At one location, compare a FEMA zone with an active warning. Turn each layer off independently and read both sources and dates. |
| Phase 3 · Two counties | Choose a marker in each county and open a shared link. Check that labels, areas and displayed evidence all belong to the selected county. |
| Phase 4 · Street reports | Show a precise report, an ambiguous report and an expired report. Explain why only one appears on the map and which evidence would establish a road closure. |

Use clearly labeled fixtures when a live example is unavailable. Check each walkthrough in English and Spanish on mobile and desktop, with keyboard access and cues that work without color. Track sign-off in the [phase checklists](TODO.md#phase-1).


## Satellite thermal detections

A resident can opt into **Fire → NASA satellite detections** and see the preceding 24 hours across both counties without choosing a municipality. Whole-Fire selection does not enable this source. It uses no searched brief. Pins disclose satellite, acquisition/retrieval time, detection confidence, FRP and approximate pixel dimensions in English or Spanish, with keyboard access and mobile scrolling. The interface distinguishes successful empty data, missing configuration, partial coverage, stale retained data and unavailable data. County attribution refers only to the pixel center; uncertain attribution produces no pin. The product must not describe these observations as confirmed wildfires, incident perimeters, smoke or proof that an area is safe. [Source contract and timing](FIRMS_IMPLEMENTATION_PLAN.md)


Satellite detections also show orange approximate pixel footprints for both counties. Clicking the shaded area or centroid opens the same detection details. The popup offers a zoom action because pixels are small at county-wide scale. Shading uses reported physical dimensions without a visibility buffer; unavailable orientation is disclosed. Missing dimensions must not produce guessed footprints. Stale, expired and hidden data keep the marker and rectangle states consistent. Mobile details close the Layers panel to keep their controls reachable.

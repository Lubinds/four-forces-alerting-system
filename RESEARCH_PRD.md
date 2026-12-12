# Product requirements document — FourForces Watch Research

**Pilot:** Miami-Dade County  
**Primary user:** A resident or commuter checking conditions in a neighborhood.  
**Product goal:** Help someone answer “What has been observed or officially reported near me, how recently, and where can I verify it?”

## How the PRD and SDD work together

The **product requirements document (PRD)** describes who needs the feature, the problem it solves, and what a successful experience looks like. For the Doral commuter, the requirement is to distinguish visible flooding from an official closure and identify the affected road segment.

**Specification-driven development (SDD)** is the practice of writing verifiable behavior before implementing it. The companion [research specification](RESEARCH_SDD.md) is the document used for that practice. It defines the request and response fields, evidence rules, provider failure behavior, and offline acceptance tests. For the same commuter, acceptance case A2 specifies that a wet camera, an expired local notice, and an active notice from another county still leave the local closure status unknown.

Use the PRD when deciding **what residents need and why**. Use the research specification when deciding **what the software must do and how to verify it**. If the resident-facing promise changes, update both the requirement and its acceptance case.

## User problem

After a storm, a Doral resident may see water on a traffic camera and still need to know whether their route is closed. The camera can answer the first question. A current transportation notice identifying the road segment and direction can answer the second. Today the resident has to find those sources separately and reconcile their locations and timestamps.

The Research view should bring both into one brief and make clear which question each source answers. The same principle applies to a county power outage count, a forecast heat peak, or smoke near a satellite hotspot.

## Resident experience

1. The resident selects **Doral → Road closures → Español** and requests a brief.
2. FourForces Watch gathers relevant feed observations. Tavily searches the public agencies configured for that topic and jurisdiction.
3. The resident sees the camera observation and any applicable closure notice as separate findings. Each shows its location, time, and source. Claude summarizes the supported details in Spanish.
4. If the agency notice covers only westbound lanes, the brief preserves that direction. If the search finds no applicable notice, the brief says the road’s current closure status is unknown. If the search service fails, the resident sees that distinction and can still inspect available feed evidence.

## Pilot requirements

| Priority | Requirement | Acceptance condition |
|---|---|---|
| P0 | Support storms, heat, wildfire, smoke, electric outages, and road closures. | A resident can request each topic for a configured neighborhood or the whole county. |
| P0 | Make every finding traceable. | Each finding identifies its publisher, geographic scope, applicable time, and source link when available. A county outage count retains its county label in a neighborhood brief. |
| P0 | Preserve facts across languages. | English, Spanish, and Haitian Creole briefs preserve numbers, units, road directions, times, uncertainty, and simulation labels. |
| P0 | Communicate gaps and disagreement. | The resident can distinguish an expired notice, a completed search with no match, and an unavailable search. Conflicting current reports appear with their respective sources. |
| P0 | Keep research independent of official-feed status. | Requesting a brief leaves Hazard Board badges and public alert exports unchanged. Provider failure still allows access to available observations. |
| P1 | Keep repeat searches responsive and costs predictable. | Identical concurrent searches share provider work. Cached briefs show the original search time and honor notice expiry. Operators can inspect usage and configure limits. |

## Delivery and release criteria

| Milestone | Deliverable | Status |
|---|---|---|
| 1. Feed research | Authenticated API, evidence contracts, multilingual templates, and offline tests | Implemented and tested locally |
| 2. Official-notice search | Tavily retrieval with publisher, jurisdiction, freshness, and expiry checks | Planned |
| 3. Multilingual synthesis | Claude summaries with validated citations and fallback source cards | Planned |
| 4. Resident pilot | Dashboard Research view, provider health, caching, and usage controls | Planned |

**Pilot release gate:** All eight SDD acceptance scenarios pass, including provider failure and conflicting evidence. In a walkthrough of the Doral road-closure case, a resident can identify which road segment the notice covers, when it applies, who published it, and what remains unknown.

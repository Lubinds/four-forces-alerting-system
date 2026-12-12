# Product requirements document — FourForces Watch Research

**Build Day track:** 3 · Ready for Anything (see [IDEAS.md](IDEAS.md))  
**Pilot:** Miami-Dade County  
**Primary user:** A resident or commuter checking conditions in a neighborhood.  
**Product goal:** Help someone answer “What has been officially reported near me, how recently, and where can I verify it?”

## How the PRD and SDD work together

The **product requirements document (PRD)** describes who needs the feature, the problem it solves, and what a successful experience looks like. For the Doral commuter, the requirement is to distinguish a news report of flooding from an official closure notice and identify the affected road segment.

**Specification-driven development (SDD)** is the practice of writing verifiable behavior before implementing it. The companion [research specification](RESEARCH_SDD.md) defines the request and response fields, evidence rules, provider failure behavior, and offline acceptance tests. For the same commuter, acceptance case A2 specifies that a news report of street flooding, an expired local notice, and an active notice from another county still leave the local closure status unknown.

Use the PRD when deciding **what residents need and why**. Use the research specification when deciding **what the software must do and how to verify it**. If the resident-facing promise changes, update both the requirement and its acceptance case.

## Starting point

This repository is the Tavily agent starter pack. FourForces Watch is built on top of it and keeps its structure:

- FourForces lives in [`fourforces/`](fourforces/), a third folder alongside [`quickstart/`](quickstart/) and [`langchain-deepagents/`](langchain-deepagents/). Like them, it is one runnable script (`brief.py`), its config (`miami.json`), a README and one test file, run with `uv run`.
- [`quickstart/claude.py`](quickstart/claude.py) is the base. It already shows the Anthropic SDK + `TavilyClient` wiring, key checks and friendly error messages.
- No hazard feeds, rule engine or dashboard exist yet. In v1, **Tavily search over approved public-agency domains is the evidence source**, and Claude only summarizes what Tavily returned.
- Keys come from `.env` (`ANTHROPIC_API_KEY`, `TAVILY_API_KEY`), as in [`.env.example`](.env.example).

## User problem

After a storm, a Doral resident may see posts about flooded streets and still need to know whether their route is closed. A news story can say there is water on the road. A current transportation or county notice identifying the road segment and direction answers whether it is closed. Today the resident has to find those sources separately and reconcile their locations and timestamps.

FourForces Watch should bring them into one brief and make clear which question each source answers. The same principle applies to a county power outage count, a forecast heat peak, or smoke near a reported fire.

## Resident experience

1. The resident selects **Doral → Road closures → Español** and requests a brief (`uv run fourforces/brief.py --topic road_closures --area doral --lang es` in v1, simple web page as a stretch goal).
2. FourForces Watch searches, through Tavily, the public agencies configured for that topic and jurisdiction.
3. The resident sees each relevant report as a separate finding. Each shows its location, time, and source. Claude summarizes the supported details in Spanish.
4. If the agency notice covers only westbound lanes, the brief preserves that direction. If the search finds no applicable notice, the brief says the road’s current closure status is unknown. If the search service fails, the resident sees “search unavailable”, not “no closures”.

## Pilot requirements

| Priority | Requirement | Acceptance condition |
|---|---|---|
| P0 | Support storms, heat, wildfire, smoke, electric outages, road closures, coastal flooding, boil water notices and beach water quality (all four forces: Air, Water, Fire, Land). | A resident can request each topic for a configured neighborhood or the whole county. |
| P0 | Make every finding traceable. | Each finding identifies its publisher, geographic scope, applicable time, and source link. A county outage count retains its county label in a neighborhood brief. |
| P0 | Preserve facts across languages. | English and Spanish briefs preserve numbers, units, road directions, times and uncertainty. |
| P0 | Communicate gaps and disagreement. | The resident can distinguish an expired notice, a completed search with no match, and an unavailable search. Conflicting current reports appear with their respective sources. |
| P0 | Inform, never alert. | A brief is labeled as a summary of public sources. It never presents itself as an official warning or issues instructions that no source gave. |
| P1 | Keep repeat searches responsive and costs predictable. | Identical requests within the cache window reuse the earlier search. Cached briefs show the original search time and honor notice expiry. Each run reports Tavily and Claude usage. |
| P1 | Add structured official data. | National Weather Service alerts for Miami-Dade (api.weather.gov) appear as findings alongside Tavily results. |

## Delivery and release criteria

| Milestone | Deliverable | Status |
|---|---|---|
| 1. Contracts | Models section of `fourforces/brief.py`, Miami-Dade config, template renderer and offline tests | Done (offline tests A1–A8 pass) |
| 2. Official-notice search | Tavily retrieval with publisher, jurisdiction, freshness, and expiry checks | Done |
| 3. Multilingual synthesis | Claude summaries with validated citations and fallback source cards | Done |
| 4. Demo | `fourforces/README.md`, repo README entry, CLI (and optional web page) for the Doral walkthrough, caching and usage report | Done (CLI demo, READMEs, 10-minute cache, usage per run) |

**Demo release gate:** All eight SDD acceptance scenarios pass offline (`uv run pytest -q fourforces`), including provider failure and conflicting evidence. In a live walkthrough of the Doral road-closure case, a resident can identify which road segment a notice covers, when it applies, who published it, and what remains unknown.

# FourForces Watch

[![CI](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml/badge.svg)](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml)

FourForces Watch answers "is anything happening where I am?" for Miami-Dade and Broward on one page, in English and Spanish. Pick your place from a list of 66 areas (35 in Miami-Dade, all 31 Broward municipalities) or a map dot. The page then shows one line each for Air, Water, Fire and Land from free official feeds (National Weather Service alerts and street-flood reports), with no paid search. **Search sources** on a line runs a source-linked search for that element, and a Leaflet map with OpenStreetMap tiles shows the layers beside it.

[Run locally](#run-fourforces-locally) · [User guide](fourforces/README.md) · [Flood map roadmap](TODO.md#flood-map-roadmap) · [Product requirements](RESEARCH_PRD.md) · [Technical specification](RESEARCH_SDD.md) · [Coding model guide](SEVERITY.md)

## Run FourForces locally

FourForces runs as a local server on your own machine at `http://127.0.0.1:8000`. It is a local demo, not a public deployment. You need [uv](https://docs.astral.sh/uv/) and Python 3.11 or later.

**1. Get the code and install** (first time only):

```bash
git clone https://github.com/Lubinds/four-forces-alerting-system.git
cd four-forces-alerting-system
uv sync
cp -n .env.example .env
```

`cp -n` never overwrites an existing `.env`.

**2. Add keys** (optional). The map, flood layers, street reports and offline demo work without keys. For live searches, set `TAVILY_API_KEY` in `.env`. Add `ANTHROPIC_API_KEY` for Claude summaries. Restart the server after changing `.env`.

**3. Start the server** from the repo root:

```bash
uv run fourforces/app.py
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000). To start on Miami Beach with Water selected, open [this link](http://127.0.0.1:8000/?lang=en&area=miami_beach&force=water). Press **Ctrl+C** in the terminal to stop the server.

If port 8000 is busy, choose another:

```bash
uv run fourforces/app.py --port 8001
```

**4. Try it without keys or network searches** (optional):

```bash
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html && open board.html
```

You can also open [http://127.0.0.1:8000/?demo=1](http://127.0.0.1:8000/?demo=1) to play the 60-second demo in the page.

**Using the page:** Type or pick your place under **Where are you?**; the page remembers it on this device, and **Change** forgets it. Each element line says what is reported, "nothing active (not proof of safety)" or that the check failed. **Search sources** runs that element's search; the topic chips above the answer then narrow it with no new search, and a one-topic answer folds its steps into **How we searched**. On screens 1024 px and wider, the answer is on the left and the map stays in view on the right.

**Using the map:** FEMA flood zones are visible on initial load for both counties. Click **Layers** in the bottom-left to open the four element icons; this hides FEMA. Choose **Air**, **Water**, **Fire** or **Land** to activate that element's topics. Use the **⋯** button to open map details and select individual topics. Under Water, **Coastal flooding & storm surge** and **Rain & flash floods** show National Weather Service warnings; under Land, **Street flood** shows recent reports for both counties. Under Fire, the optional NASA satellite detections topic can show shaded pixel footprints when configured. [Checking flood notices](fourforces/README.md#checking-flood-notices-today) · [All web app options](fourforces/README.md#4-web-app)

## Flood map roadmap

**Phases 1–3 and the local Phase 4 close-out are complete.** FEMA high-risk flood areas for both counties appear on first load, shaded blue (light for A zones, dark for coastal V zones). Opening **Layers** hides the default FEMA overlay and shows the four element icons. Use **⋯ Map details** to pick a topic. The bilingual **Flood map legend** explains A and V patterns. Select a detailed polygon to see its classification, FIRM panel and effective date at that point, and the official source. Choose **Land → Street flood** to pin recent NWS flood reports at named street junctions in both counties. Each report shows when it leaves the map and links to the official closure sources. See [M6.7](TODO.md#phase-4) for local acceptance results and remote CI follow-up.

| Phase | What it adds |
|---|---|
| [1 · Complete](TODO.md#phase-1) | Live NWS flood notice layers and text fallback in Miami-Dade |
| [2 · Complete](TODO.md#phase-2) | FEMA zone polygons and a bilingual legend in Miami-Dade and Broward |
| [3 · Complete](TODO.md#phase-3) | County-specific municipal publishers, map searches, and CLI briefs and boards for Miami-Dade and Broward |
| [4 · Local close-out complete](TODO.md#phase-4) | [Dated street flood reports](RESEARCH_STREET_FLOOD_SOURCES.md) on the map in both counties, with official closure lookup links (M6.1–M6.6). A14 and the full local regression pass; remote GitHub CI awaits publication. |

See the [ranked work items](TODO.md#quick-win-ranking) for complexity, estimates and quick-win coefficients. The [dependency diagram](TODO.md#dependencies) shows why the legend follows the FEMA layer.

## Tavily starter examples

The project builds on the [Tavily](https://tavily.com) agent starter. The original quickstart scripts and Deep Agents notebook remain available for experimenting with web search and extraction.

### Starter setup

The Claude examples use two keys and [uv](https://docs.astral.sh/uv/).

1. **Claude API key:** create one in the [Anthropic Console](https://console.anthropic.com/) → `ANTHROPIC_API_KEY`. At a Build Day, claim your event credits first with the link your host shares, then create the key in that same Console organization.
2. **Tavily API key:** sign up free at [app.tavily.com](https://app.tavily.com/) → `TAVILY_API_KEY`. At a Build Day, redeem the event code your host gives you for extra credits.
3. **Claude Code + the Tavily plugin** (optional, recommended): inside a Claude Code session run `/plugin install tavily --marketplace tavily-ai/skills`.
4. **Clone and install:**

   ```bash
   git clone https://github.com/Lubinds/four-forces-alerting-system.git
   cd four-forces-alerting-system
   uv sync
   cp -n .env.example .env    # preserve a configured .env
   ```

5. Set `TAVILY_API_KEY` and `ANTHROPIC_API_KEY` in `.env`. Run the smoke test and check that the answer cites its sources.

   ```bash
   uv run quickstart/claude.py "What shipped in AI this week?"
   ```

No Claude credits yet? One working key per team is enough: pair with a teammate and tell your host.

`quickstart/claude.py`, the Deep Agents script and the notebook all run on Claude with just those two keys. Prefer [Nebius Token Factory](https://tokenfactory.nebius.com/)? Add `NEBIUS_API_KEY` and use `quickstart/agent.py` (Nebius only) or `--provider nebius`.

## Where to start

| Folder / File | What's inside | Best for |
|---|---|---|
| [`quickstart/`](quickstart/) | Plain Python tool-calling loops using `anthropic` (`claude.py`) or `openai` on Nebius (`agent.py`) + `tavily-python` | Dropping into FastAPI, Slack/Discord bots, or custom scripts without an agent framework |
| [`langchain-deepagents/`](langchain-deepagents/) | Interactive Jupyter notebook (`tavily_agent.ipynb`) and CLI script (`agent.py`) built on [LangChain Deep Agents](https://docs.langchain.com/oss/python/deepagents/overview) | Multi-step planning, sub-agents, and live walkthroughs |
| [`fourforces/`](fourforces/) | English and Spanish hazard briefs, four-element board and interactive map | [Run the app, replay a saved brief or write a test](fourforces/README.md) |
| [`SEVERITY.md`](SEVERITY.md) | Codex and Claude Code model and effort for each kind of FourForces task, S1 to S8, with the exact config values | Choosing a model and effort before asking a coding assistant for project work |
| [`IDEAS.md`](IDEAS.md) | The Build Day challenge, three tracks with problem areas, and 6 API examples | Picking a track and scaffolding fast with your coding agent |

More to try once `.env` is ready:

```bash
# Claude + Tavily: the same question without web, then with Tavily
uv run quickstart/claude.py --compare

# LangChain Deep Agents on Claude (multi-step planning)
uv run langchain-deepagents/agent.py
uv run jupyter lab langchain-deepagents/tavily_agent.ipynb

# Nebius Token Factory + Tavily (needs NEBIUS_API_KEY)
uv run quickstart/agent.py --compare
```

## FourForces search flow

Choosing a place reads only free feeds. **Search sources** searches all topics in one element, including shared topics; a topic chip then filters that answer locally. A shared link with `run=brief` searches one topic. The CLI board covers all 10 topics.

```mermaid
flowchart TD
    A["Choose a place"] --> B["Area summary from free NWS and NASA feeds: Air, Water, Fire, Land"]
    B --> C["Search sources on one element"]
    L["Shared link with run=brief"] --> E["One topic"]
    C --> F["That element's topics in parallel"]
    E --> G["Check public sources and active alerts"]
    F --> G
    G --> H["Cited findings, source cards or an explanation of gaps"]
    H --> I["Topic bar: chips narrow the answer with no new search"]
```

For detailed evidence checks and failure handling, see the [brief workflow](fourforces/README.md#how-it-works).

See [development and CI operations](DEVOPS.md) for reproducible checks and [structured public data sources](RESEARCH_OSINT_SOURCES.md#structured-open-data-formats) for the delivered NOAA, USGS and NASA FIRMS layers.

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es              # one brief
uv run fourforces/brief.py --board --area doral --lang es --html board.html          # all topics, four forces board
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html     # offline demo, no keys
uv run --group browser pytest -q fourforces                                           # offline tests, browser cases need Google Chrome
node --test fourforces/test_*.mjs                                                     # browser module tests
```

## Using Tavily in your coding agent

This repo ships with [`.agents/skills/`](.agents/skills/), [`.mcp.json`](.mcp.json), [`AGENTS.md`](AGENTS.md), and [`CLAUDE.md`](CLAUDE.md), so coding agents already have Tavily SDK docs and MCP config when you open the project.

If you want Tavily set up globally across your coding agents (Claude Code, Cursor, Codex):

```bash
npx @tavily/cli init

# On a remote/SSH VM without a local browser (use SSH port forwarding or set TAVILY_API_KEY):
npx @tavily/cli init --no-browser
```

**Using Claude Code?** You can also install the official plugin directly inside a session to get the skills, hosted MCP server, and session hook together:

```text
/plugin install tavily --marketplace tavily-ai/skills
```

Or from the Anthropic marketplace: `claude plugin install tavily@claude-plugins-official`.

**Want just the skills (or ready-made workflows)?** Browse [skills.tavily.com](https://skills.tavily.com) or install from the CLI:

```bash
npx skills add tavily-ai/skills -y
npx skills add tavily-ai/official-workflows --skill tavily-competitor-analysis -y
```

## License

[MIT](LICENSE)


NASA FIRMS is available under **Layers → ⋯ → Fire → NASA satellite detections**, covering Miami-Dade and Broward together. Configure `FIRMS_MAP_KEY` in `.env` and restart localhost. This direct-data sub-item is off by default and uses no paid searches. Orange approximate pixel footprints open detection details; the popup provides **Zoom to pixel footprint** for inspection. [NASA integration and timing](FIRMS_IMPLEMENTATION_PLAN.md)

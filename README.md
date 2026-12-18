# FourForces Watch

[![CI](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml/badge.svg)](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml)

FourForces Watch brings source-linked hazard briefs, a board and a Leaflet map with OpenStreetMap tiles together on one page. Use the Miami-Dade and Broward buttons to switch counties. The map has 35 selectable Miami-Dade areas and markers for all 31 Broward municipalities. The 10 topics are available in English and Spanish.

[Run locally](#run-fourforces-locally) · [User guide](fourforces/README.md) · [Flood map roadmap](TODO.md#flood-map-roadmap) · [Product requirements](RESEARCH_PRD.md) · [Technical specification](RESEARCH_SDD.md) · [Coding model guide](SEVERITY.md)

## Run FourForces locally

From an existing checkout with [uv](https://docs.astral.sh/uv/) installed, run the following commands.

```bash
uv sync
uv run fourforces/app.py
```

Open [Miami Beach with Water selected](http://localhost:8000/?lang=en&area=miami_beach&force=water). The map and filter work without keys. Live searches use `TAVILY_API_KEY`. Add `ANTHROPIC_API_KEY` for Claude summaries. Keep both in the repo's `.env` and restart the server after changes.

The upper-right filter selects **Air**, **Water**, **Fire**, **Land** or **All elements**. Open **Layers** in the bottom-left of the map for the FEMA and two National Weather Service switches in Miami-Dade or Broward. Use **Show Water layers** if another element is selected. The notice list includes text-only alerts and official source links. [Checking flood notices](fourforces/README.md#checking-flood-notices-today)

## Flood map roadmap

**Phase 2 is complete.** Enable **FEMA flood zones** in **Layers** and zoom in to see color-coded zones. Use the bilingual **Flood map legend** to read the patterns. Select a polygon to see its classification, the FIRM panel and effective date at that point, and the official source.

| Phase | What it adds |
|---|---|
| [1 · Complete](TODO.md#phase-1) | Live NWS flood notice layers and text fallback in Miami-Dade |
| [2 · Complete](TODO.md#phase-2) | FEMA zone polygons and a bilingual legend in Miami-Dade and Broward |
| [3 · Complete](TODO.md#phase-3) | County-specific municipal publishers, map searches, and CLI briefs and boards for Miami-Dade and Broward |
| [4 · Source verification underway](TODO.md#phase-4) | [Dated street flood observations](RESEARCH_STREET_FLOOD_SOURCES.md) and independent road closure evidence |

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

A filter change updates the page locally. A brief searches one topic. A web board searches all topics in the selected element, including shared topics. The CLI board covers all 10 topics.

```mermaid
flowchart TD
    A["Choose an area and element"] --> B["Filter topics and existing results locally"]
    B --> C["Get brief"]
    B --> D["View board"]
    C --> E["One topic"]
    D --> F["Selected topics in parallel"]
    E --> G["Check public sources and active alerts"]
    F --> G
    G --> H["Cited findings, source cards or an explanation of gaps"]
    H --> I["Update results and marker status on the same page"]
```

For detailed evidence checks and failure handling, see the [brief workflow](fourforces/README.md#how-it-works).

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es              # one brief
uv run fourforces/brief.py --board --area doral --lang es --html board.html          # all topics, four forces board
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html     # offline demo, no keys
uv run pytest -q fourforces                                                           # offline tests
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

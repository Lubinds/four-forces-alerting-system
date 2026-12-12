# Tavily Agent Starter

[![CI](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml/badge.svg)](https://github.com/Lubinds/four-forces-alerting-system/actions/workflows/ci.yml)

A minimal starter repo for building AI agents with live web access via [Tavily](https://tavily.com).

Every example runs the same agent two ways: without web access, then with Tavily search and extract tools wired in. The whole point is to give you a clean base you can clone, run in two minutes, and fork into whatever you're building.

## Setup (10 minutes)

You need two keys and [uv](https://docs.astral.sh/uv/).

1. **Claude API key:** create one in the [Anthropic Console](https://console.anthropic.com/) → `ANTHROPIC_API_KEY`. At a Build Day, claim your event credits first with the link your host shares, then create the key in that same Console organization.
2. **Tavily API key:** sign up free at [app.tavily.com](https://app.tavily.com/) → `TAVILY_API_KEY`. At a Build Day, redeem the event code your host gives you for extra credits.
3. **Claude Code + the Tavily plugin** (optional, recommended): inside a Claude Code session run `/plugin install tavily --marketplace tavily-ai/skills`.
4. **Clone and install:**

   ```bash
   git clone https://github.com/lakshyaag-tavily/tavily-hackathon-starter
   cd tavily-hackathon-starter
   uv sync
   cp .env.example .env    # paste both keys
   ```

5. **Smoke test:** you should see a cited answer.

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
| [`fourforces/`](fourforces/) | **FourForces Watch**: source-linked Miami-Dade hazard briefs (storms, heat, wildfire, smoke, outages, road closures, coastal flooding, boil water, beach water quality) in EN/ES. One Tavily search over approved agencies + one structured Claude summary with validated citations | Our Build Day project (Track 3 · Ready for Anything). Try `uv run fourforces/brief.py --topic road_closures --area doral --lang es`. Usage guide, workflow diagram and test examples: [`fourforces/README.md`](fourforces/README.md) |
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

## FourForces Watch: how it works

Source-linked hazard briefs for Miami-Dade neighborhoods, in English or Spanish. One Tavily search over approved public agencies, then one structured Claude summary where every finding must cite a source. It informs, it never alerts.

```mermaid
flowchart LR
    A["topic · area · lang"] --> B["Tavily search<br/>approved domains only"]
    B -- "search fails" --> U["unavailable<br/>status unknown"]
    B --> C["Evidence checks<br/>allowlist · freshness · dedupe"]
    C -- "nothing left" --> N["no_match<br/>+ official lookup links"]
    C --> D["Claude, no tools<br/>structured JSON"]
    D --> E{"Every finding cites<br/>a real source?"}
    E -- no --> T["Fallback:<br/>plain source cards"]
    E -- yes --> M["matched<br/>cited findings"]
    M --> O["Terminal · JSON · HTML<br/>report · board · timeline"]
    T --> O
    N --> O
    U --> O
```

```bash
uv run fourforces/brief.py --topic road_closures --area doral --lang es              # one brief
uv run fourforces/brief.py --board --area doral --lang es --html board.html          # all topics, four forces board
uv run fourforces/brief.py --replay fourforces/demo_board.json --html board.html     # offline demo, no keys
uv run pytest -q fourforces                                                           # offline tests
```

Full guide (detailed workflow, options, search states, test examples): [`fourforces/README.md`](fourforces/README.md).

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

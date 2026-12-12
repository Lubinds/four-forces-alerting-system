# TO-DO — Align FourForces Watch with the Tavily starter structure

Goal: make `fourforces/` look and run like `quickstart/` and `langchain-deepagents/`, following [AGENTS.md](AGENTS.md) ("keep examples short and hackable; one script shows one clear idea").

## 1. Simplify the code layout

- [x] Replace the five-module plan (`contracts.py`, `search.py`, `synthesize.py`, `brief.py`, `tests/`) with one script: `fourforces/brief.py`.
- [x] Inside `brief.py`, keep clear sections: models → config loading → Tavily search → Claude synthesis → template fallback → CLI.
- [x] Mirror `quickstart/claude.py`: reuse its `check_env()` and `explain()` patterns, `DEFAULT_MODEL = "claude-sonnet-5-5"`, `--model` flag, `rich` output.
- [x] Expose an importable helper, like `ask()` in the quickstart: `brief(topic, area=None, lang="en") -> dict`.
- [x] Keep `fourforces/miami.json` as the only config file.

## 2. Add the folder README

- [x] Create `fourforces/README.md` with the same shape as `quickstart/README.md`: what it does, required keys, `uv run` commands, "Extending it".
- [x] Commands to document:
  - `uv run fourforces/brief.py --topic road_closures --area doral --lang es`
  - `uv run fourforces/brief.py --topic heat --lang en --json`
  - `uv run fourforces/brief.py --topic storms --no-claude` (source cards only)

## 3. Align Tavily usage with the skill

- [x] Change `search_depth` from `"basic"` to `"advanced"` in the code and in [RESEARCH_SDD.md](RESEARCH_SDD.md) R2 (matches `quickstart/claude.py` and `.agents/skills/tavily-search/SKILL.md`; costs 2 credits).
- [x] Re-read `.agents/skills/tavily-sdk/SKILL.md` and `references/search.md` before writing the search code.
- [x] Use `include_usage=True` to print credits per run.
- [x] Map Tavily errors (`InvalidAPIKeyError`, `UsageLimitExceededError`, timeouts) to `search_state = "unavailable"` with a plain message.

## 4. Keep tests small

- [x] One file, `fourforces/test_brief.py`, covering A1–A8 with mocked Tavily and Claude responses.
- [x] One fixtures file, `fourforces/fixtures.json`, including the G20 Doral closures (Dec 12–16, 2026) as a real-world case.
- [x] Add pytest with `uv add --dev pytest`; run with `uv run pytest -q fourforces`.

## 5. Update the docs

- [x] [RESEARCH_SDD.md](RESEARCH_SDD.md) section 5: replace the five-file table with the single-script layout above.
- [x] [RESEARCH_SDD.md](RESEARCH_SDD.md) section 6: test command becomes `uv run pytest -q fourforces`.
- [x] [RESEARCH_PRD.md](RESEARCH_PRD.md) "Starting point": mention `fourforces/` as a third folder alongside `quickstart/` and `langchain-deepagents/`.
- [x] [README.md](README.md) "Where to start" table: add a `fourforces/` row and a run example.
- [x] `.env.example`: add optional `ANTHROPIC_MODEL=` (no values committed).

## 6. Open questions

- [x] Ask Enrique whether older FourForces code exists elsewhere. Answer: no older code; `fourforces/brief.py` is the implementation.
- [x] Confirm `miami.gov` and `fl511.com` return results through Tavily. Result (2026-12-12): `fl511.com` only returns live list pages (`/List/Alerts`) → removed from search domains, kept as lookup link. `miami.gov` is indexed but returned no road-closure notices in news mode → kept, low yield; consider `general` mode or extra City of Miami sources.
- [x] ~~Confirm the full list of NWS forecast zones for Miami-Dade.~~ Dropped: zones are not used by the code (only `FLZ173` verified).
- [x] Decide whether the FastAPI endpoint stays a stretch goal. Decision: it stays optional.

## 7. Next

- [x] 10-minute cache (PRD milestone 4): reuse the Tavily search and the Claude summary for identical requests; keep the original search time and re-check notice expiry on every hit.

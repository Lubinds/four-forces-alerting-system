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

## 7b. Miami-Dade close-out (2026-12-12)

- [x] Show conflicting reports (⚠ marker + note) — PRD P0.
- [x] Show provider outcome, latency, cache and usage per run — SDD section 5.
- [x] Regenerate `fourforces/demo.json` with the current code.
- [x] Live-test all six topics. Fixes from the test: irrelevant results now end as `no_match`; `cbsnews.com` limited to `/miami`; `jobs.miamidade.gov` excluded; Claude told to skip off-topic evidence; Tavily timeout 10 → 20 s.
- [x] Media check: `miamiherald.com` and `elnuevoherald.com` return nothing in Tavily → removed. Added `telemundo51.com`, `univision.com/local/miami-wltv`, `wlrn.org`.
- [x] Water topics: `coastal_flooding`, `boil_water`, `beach_water_quality` (sources verified, lifted-notice rule, tests, live run → `no_match` today, as expected).
- [x] Guard against tavily-python's silent keyless mode when `TAVILY_API_KEY` is missing (→ `unavailable`).
- [x] Security pass: strip terminal escapes/bidi from untrusted text, escape all rendered fields (incl. `--replay`), tag-safe evidence JSON, http(s)-only URLs, segment-exact path prefixes, drop invented links/emails/phones, secret scan of repo and history (clean). 10 security tests.
- [x] CI/CD: GitHub Actions (`.github/workflows/ci.yml`) runs `uv sync --locked`, the offline tests and a `--replay` smoke test on Python 3.11 and 3.13 on every push and PR (no secrets needed).
- [x] Graphical view, option A: `--html FILE` writes a static HTML report (status badge with icon + label, findings with citation links, source cards, light/dark, CSP with no scripts, all text escaped). Option B done: `--board` runs every topic in parallel and writes a four-column board (Air/Water/Fire/Land) with Google Maps links per card (to the first finding's place, else the area) and per finding. `matched` is informational blue, never the status green. Option C done in the web app: Leaflet + OpenStreetMap map with the 35 areas, click to pick, result color per area (static reports keep map links).
- [x] Board visuals (3 steps): (1) topics with findings first, empty topics collapsed in `<details>`, page label once; (2) cards show finding count, first-sentence headline, "latest: publisher · 2 days ago", blue emphasis vs. muted empty cards, map link only where there are findings; (3) force symbols 💨💧🔥⛰️ next to each name. Mobile: 1 column under 420 px.
- [x] Notice timeline ("When it applies" / "Cuándo aplica"): static inline SVG in every HTML brief and board section, one bar per finding over the days in its `applies_at` (else cited source published → stated end), dashed "today" line at generation time, hover via SVG `<title>` (no scripts), undated findings not drawn, window 7–45 days, ticks thinned under 640 px. Series blue validated in light (#257de0) and dark (#338ced).
- [x] Web app (`fourforces/app.py` + `fourforces/web/`, mirroring the original project's `app.py` + `web/`): one page with area/topic/language, live progress over Server-Sent Events (Tavily hosts, then Claude), brief and board rendered with the report HTML, shareable `?run=` links, and a `?demo=1` mode that plays the 60-second video in one window.
- [x] All 34 Miami-Dade municipalities in `miami.json` (28 added 2026-12-12), each with a verified official domain (home page title, or Tavily results from the city's own pages when the site blocks bots) and OpenStreetMap coordinates. Old domains kept where cities moved.
- [x] NWS alerts from `api.weather.gov` (PRD P1): `nws_events` per topic in `miami.json`; point query per area, Florida alerts naming Miami-Dade for the county; official sources with their own end time (expire on their own, also on cached replays); skips tests, cancellations, expired and non-NWS URLs; failure is a note, not a state change; 10-minute cache per area; `NWS:` in the provider line; tests offline via `conftest.py`. Live 2026-12-12: works; only a Rip Current Statement was active (no topic maps it yet).
- [x] Topic `rip_currents` (Water): NWS Rip Current Statement / High Surf / Beach Hazards alerts, Tavily over weather.gov + local media, lookup links to the NWS Miami surf zone forecast and Miami Beach Ocean Rescue. Live 2026-12-12 (Miami Beach, ES): `matched`, cited the active Rip Current Statement until Sun 13 Dec 7 PM.
- [ ] Front end UX/UI rework (`fourforces/web/`), with a design pass before any code (2–3 h):
  - Research: who opens it (resident on a phone, in Spanish, in a hurry) and the top tasks: "is anything happening near me?", "what about X?", "where do I check live?".
  - Information architecture: area-first landing (the four forces summary for my area), then drill into a topic; keep "unknown" honest and visible.
  - Mobile first: one column, large tap targets, sticky area picker; check at 360 px.
  - Visual system: type scale, spacing, status colors (blue = information, yellow = unknown, red = search failed), force symbols, light/dark; reuse the validated palette.
  - States: loading (Tavily → Claude steps), empty, no match, unavailable, error, cached; skeletons instead of spinners where possible.
  - Content: plain-language labels in EN/ES, short headlines, dates as "today / until Tue 16 Dec", source names before URLs.
  - Accessibility: WCAG AA contrast, keyboard and screen reader pass, `prefers-reduced-motion`, no color-only meaning.
  - Deliverables: wireframes for landing / topic / board, then implementation, screenshots in light/dark at 360 / 768 / 1280 px, tests for the new views.

## 8. ICE / immigration enforcement briefs (planned)

Scope agreed: **A + B + help links**. Out of scope: **C** (real-time sightings).

- **A · Policy and official decisions** (287(g) agreements, city/county votes, state laws, court rulings). Low risk.
- **B · Already-reported operations** (ICE/DHS press releases, news about Krome or enforcement operations), every claim attributed to its source. Medium risk.
- **Help resources as lookup links only** (rapid-response hotline, legal aid, ICE detainee locator). Know-your-rights advice comes only from legal-aid organizations, never written by Claude.
- **Excluded · C · Real-time sightings / agent locations.** Our evidence model (approved, dated publishers, no social media) cannot verify them; false rumors cause panic, a false "nothing found" gives false safety, and agent locations raise legal and personal-safety risks. Would be a separate product (community intake, moderation, push, legal review), weeks of work.

New rules on top of R1–R6:
- Never name or identify individuals (detainees or officers) or private home addresses.
- Attribute loaded language to its source ("according to ICE…").
- No-match wording: "No publicly reported operations found. This does not mean there is no activity." (not "status unknown").
- Not a natural hazard: new "community" category (closer to Track 1 in IDEAS.md). Revisit Haitian Creole for this topic.

Tasks (estimated ≈ 3.5–4.5 h of technical work):
- [ ] 0. Confirm scope and no-match wording with the team (30 min).
- [ ] 1. Verify sources: official (`ice.gov`, `dhs.gov`, `miamidade.gov`, state), news (WLRN, Miami Herald, El Nuevo Herald…), help links (45 min).
- [ ] 2. Code: topics `immigration_policy` (~30-day freshness) and `immigration_enforcement` (~72 h) in `miami.json`; topic-specific prompt rules; "no personal names" check; EN/ES templates (1–1.5 h).
- [ ] 3. Tests: cited policy change, ICE release with attributed language, unconfirmed news report labeled as such, personal name removed, no-match wording (1 h).
- [ ] 4. Docs: PRD and SDD scope and limits (30 min).
- [ ] 5. External review by an immigrant legal-aid organization before any public launch (days, outside the tech team).

## 9. Extend beyond Miami-Dade (Broward first)

Feasible: the code is config-driven. Miami-Dade is hardcoded only in `CONFIG_PATH`, the first line of `SYSTEM_PROMPT`, and the context line sent to Claude. The cache key already includes `city_id`.

Broward sources found (2026-12-12):
- County: `broward.org` (has `/Closures` and `/emergency/AllHazards`).
- FDOT District 4: `d4fdot.com` (lane closures by Broward zone).
- Cities: `fortlauderdale.gov` (dated traffic advisories, incl. G20), `hollywoodfl.org`, `hallandalebeachfl.gov`, `oaklandparkfl.gov`.
- Shared with Miami-Dade: NWS (`weather.gov`), FPL, regional news (NBC6, Local10, WSVN, CBS Miami).
- Not confirmed yet: `sheriff.org` (BSO), `sun-sentinel.com`, `ppines.com`, `coralsprings.gov`.

Design decision needed: regional notices that span counties (e.g. G20 Turnpike closures, published on `miamidade.gov`) are rejected in a Broward brief because the host is not approved for Broward. Option: allow neighbor-county domains as "regional" evidence with their own county scope.

Tasks (estimated ≈ 2–2.5 h):
- [ ] 1. Code: `--city` flag (`miami` default), load `fourforces/<city>.json`, take county name/state from config in `SYSTEM_PROMPT` and the Claude context line (30–45 min).
- [ ] 2. `fourforces/broward.json`: neighborhoods (Fort Lauderdale, Hollywood, Hallandale Beach, Oakland Park, Pembroke Pines, Coral Springs…), domains per topic, NWS zones, lookup links (45 min incl. verifying the unconfirmed domains).
- [ ] 3. Tests: Broward A1 variant (county scope label), Miami-Dade host rejected in a Broward brief (or accepted as regional, per decision), `--city` validation (30 min).
- [ ] 4. Docs: PRD/SDD pilot scope, READMEs (20 min).

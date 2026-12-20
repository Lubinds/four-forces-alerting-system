# Local development and CI

The GitHub Actions [CI workflow](.github/workflows/ci.yml) checks pushes and pull requests on Python 3.11 and 3.13. It installs locked dependencies and Chrome with system dependencies, runs Python acceptance and browser tests, runs Node module tests, and renders saved brief and board examples. Tests and replay commands use fake providers and require no API keys. Installation requires network access.

## Reproduce the checks

Run from the repository root with uv and Node.js available:

```bash
uv sync --locked --group browser
uv run --locked --group browser playwright install --with-deps chrome
uv run --locked --group browser pytest -q fourforces --junitxml=/tmp/fourforces-tests.xml
node --test fourforces/test_*.mjs
uv run --locked fourforces/brief.py --replay fourforces/demo.json --html /tmp/fourforces-demo.html
uv run --locked fourforces/brief.py --replay fourforces/demo_board.json --html /tmp/fourforces-board.html
```

Both HTML files must be nonempty and contain `FourForces Watch`. To match CI without changing the project environment, set `UV_PROJECT_ENVIRONMENT=/tmp/fourforces-ci-311` or `/tmp/fourforces-ci-313` and use `uv sync --locked --group browser --python 3.11` or `3.13` first; retain that environment setting for subsequent uv commands. Run browser suites sequentially on a development machine to avoid resource contention.

## Troubleshooting

- Missing Chrome or shared libraries: rerun the Playwright installation command. Tests launch the Chrome channel.
- Invalid-link retrieval: an invalid county or mismatched municipality must stop automatic data requests after configuration. Beach-site loading waits for validation. The browser test leaves its fixture page before recording requests to exclude earlier requests.
- FEMA refresh tests: disable the initial overview before installing scripted responses. Close keyboard-opened popups with Escape so the details panel cannot intercept a close-button click.
- County searches: without a municipality, brief and element-board requests cover Miami-Dade and Broward separately. A county outage must leave the other county's result visible and identify the failure.
- Inspect remote failures with `gh run list --workflow ci.yml` and `gh run view <run-id> --log-failed`. Local success does not establish that an unpublished change passed on GitHub.

CI validates the app; it does not deploy it. Start localhost using the [application guide](fourforces/README.md#4-web-app). Keep credentials in `.env` and out of logs and commits.

## Latest local verification

December 20, 2026 UTC: Python 3.11 passed 348 tests in 133.68 seconds; Python 3.13 passed 348 in 138.48 seconds. All 28 Node tests passed. Both saved replays produced nonempty HTML containing the application title. Workflow YAML parsing, the Python matrix check and `git diff --check` passed. These runs used local macOS Chrome; the modified Linux workflow still needs a GitHub run after publication.

Remote verification subsequently completed: [GitHub run 50582792260](https://github.com/Lubinds/four-forces-alerting-system/actions/runs/50582792260) passed on Linux for Python 3.11 and 3.13, including Chrome installation, acceptance tests, Node tests and both report replays.

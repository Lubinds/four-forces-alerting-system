# Model and reasoning guide

Use this table to choose a coding-assistant model for work on FourForces, in Codex or in Claude Code. The levels group requests by **expected token consumption**, from highest at S1 to lowest at S8. They are planning estimates, not measurements or incident-severity ratings. The task description is included in the Severity column.

| Severity | Codex model & version | Codex effort | Claude Code model & version | Claude Code effort |
|---|---|---|---|---|
| **S1 · Full milestone or cross-system delivery** | GPT-6.3-Astra (`gpt-6.3-astra`) | High (`high`) | Claude Fable 5.2 (`claude-fable-5-2`) | High (`high`) |
| **S2 · Difficult geographic or safety-critical logic** | GPT-6.3-Astra (`gpt-6.3-astra`) | High (`high`) | Claude Fable 5.2 (`claude-fable-5-2`) | High (`high`) |
| **S3 · Multi-source investigation** | GPT-6.2-Sol (`gpt-6.2-sol`) | High (`high`) | Claude Opus 5.6 (`claude-opus-5-6`) | High (`high`) |
| **S4 · Feature substep and integration** | GPT-6.2-Sol (`gpt-6.2-sol`) | Medium (`medium`) | Claude Opus 5.6 (`claude-opus-5-6`) | Medium (`medium`) |
| **S5 · Visual implementation or review** | GPT-6.1 Terra (`gpt-6.1-terra`) | Medium (`medium`) | Claude Opus 5.6 (`claude-opus-5-6`) | Medium (`medium`) |
| **S6 · Focused debugging or verification** | GPT-6.2-Sol (`gpt-6.2-sol`) | Medium (`medium`) | Claude Opus 5.6 (`claude-opus-5-6`) | Medium (`medium`) |
| **S7 · Planning and documentation updates** | GPT-6-Luna (`gpt-6-luna`) | Medium (`medium`) | Claude Sonnet 5.6 (`claude-sonnet-5-6`) | Medium (`medium`) |
| **S8 · Small lookup, explanation or edit** | GPT-6-Luna (`gpt-6-luna`) | Low (`low`) | Claude Haiku 5.5 (`claude-haiku-5-5`) | Low (`low`) |

The Claude Code columns match each Codex row by tier: Fable 5.2 is Anthropic's most capable widely released model, Opus 5.6 is the main working model, Sonnet 5.6 is the faster mid tier and Haiku 5.5 the smallest. The two tool lines are not benchmarked against each other, so treat a row as a starting point in either tool.

## How to use the table

- Start with the row matching the requested outcome. The code values in each cell are what each tool accepts:
  - **Codex:** `model` and `model_reasoning_effort` in `~/.codex/config.toml`, or `codex -m <model> -c model_reasoning_effort=<effort>` for one run. Check the Codex model picker for availability in your account.
  - **Claude Code:** `claude --model <model> --effort <effort>` for one session, or `/model` inside a session. The aliases `fable`, `opus` and `sonnet` pick the latest model of that tier.
- For a focused coding task, start with **GPT-6.2-Sol or Claude Opus 5.6 at Medium**. Increase effort or move to Astra or Fable when the task needs deeper cross-system reasoning, the first attempt misses requirements, or a representative test reveals a meaningful quality gap.
- Use `xhigh`, `max` or `ultra` only when the extra work produces a demonstrable improvement.
  - **Codex:** GPT-6-Luna stops at `max` (no `ultra`), and `persistent` is offered only on GPT-6.3-Astra.
  - **Claude Code:** every model offers `low`, `medium`, `high`, `xhigh` and `max`; there is no `ultra`. Fable 5.2 gains unevenly above `high`, so raise it only where a gain is measured. Fable 5.2 defaults to `high`; Opus 5.6, Sonnet 5.6 and Haiku 5.5 default to `medium`, so state the effort you want. Effort levels are recalibrated from Opus 5.5 and Sonnet 5.5, so the same level can use a different amount of thinking.
- Give the task a clear boundary. Include the milestone or files, desired outcome, acceptance check and constraints such as one Python class per file. Ask for the to-do and elapsed-time update in the same request when they belong to that milestone.
- Keep source material and command output targeted. Reuse existing project documents, ask for a short result, and open only the files needed for the request. Long histories, large files, repeated searches and test failures can change the ranking.
- Compare similar completed tasks using the usage information available in your plan or API. Track input, output, reasoning and cached tokens when available, along with retries and cost per successful task. A smaller model or lower effort does not guarantee lower total usage if it requires additional attempts.

These choices apply to the **coding assistant doing project work**. The FourForces application's Claude model for resident briefs is configured separately in the application.

Model versions reviewed December 23, 2026. Codex model IDs and effort levels checked against the [Codex model list](https://github.com/openai/codex/blob/main/codex-rs/models-manager/models.json); Claude model IDs and effort levels checked against Claude Code 2.1.352 and Anthropic's model list. [OpenAI reasoning guidance](https://developers.openai.com/api/docs/guides/reasoning) · [Model selection guidance](https://developers.openai.com/api/docs/guides/model-selection) · [Choosing a model in ChatGPT](https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt) · [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview) · [Claude effort](https://platform.claude.com/docs/en/build-with-claude/effort)

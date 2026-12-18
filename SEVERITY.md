# Model and reasoning guide

Use this table to choose a Codex model for work on FourForces. The levels group requests by **expected token consumption**, from highest at S1 to lowest at S8. They are planning estimates, not measurements or incident-severity ratings. The task description is included in the Severity column.

| Severity | Model & Version | Effort |
|---|---|---|
| **S1 · Full milestone or cross-system delivery** | GPT-6.3-Astra (`gpt-6.3-astra`) | High (`high`) |
| **S2 · Difficult geographic or safety-critical logic** | GPT-6.3-Astra (`gpt-6.3-astra`) | High (`high`) |
| **S3 · Multi-source investigation** | GPT-6.2-Sol (`gpt-6.2-sol`) | High (`high`) |
| **S4 · Feature substep and integration** | GPT-6.2-Sol (`gpt-6.2-sol`) | Medium (`medium`) |
| **S5 · Visual implementation or review** | GPT-6.1 Terra (`gpt-6.1-terra`) | Medium (`medium`) |
| **S6 · Focused debugging or verification** | GPT-6.2-Sol (`gpt-6.2-sol`) | Medium (`medium`) |
| **S7 · Planning and documentation updates** | GPT-6-Luna (`gpt-6-luna`) | Medium (`medium`) |
| **S8 · Small lookup, explanation or edit** | GPT-6-Luna (`gpt-6-luna`) | Low (`low`) |

## How to use the table

- Start with the row matching the requested outcome. The code values in each cell are what Codex accepts: `model` and `model_reasoning_effort` in `~/.codex/config.toml`, or `codex -m <model> -c model_reasoning_effort=<effort>` for one run. The recommendations name model versions available to this session's agent configuration. Check the Codex model picker for availability in your account.
- For a focused coding task, start with **GPT-6.2-Sol at Medium**. Increase effort or move to Astra when the task needs deeper cross-system reasoning, the first attempt misses requirements, or a representative test reveals a meaningful quality gap. Use `xhigh`, `max` or `ultra` only when the extra work produces a demonstrable improvement. GPT-6-Luna stops at `max` (no `ultra`), and `persistent` is offered only on GPT-6.3-Astra.
- Give the task a clear boundary. Include the milestone or files, desired outcome, acceptance check and constraints such as one Python class per file. Ask for the to-do and elapsed-time update in the same request when they belong to that milestone.
- Keep source material and command output targeted. Reuse existing project documents, ask for a short result, and open only the files needed for the request. Long histories, large files, repeated searches and test failures can change the ranking.
- Compare similar completed tasks using the usage information available in your plan or API. Track input, output, reasoning and cached tokens when available, along with retries and cost per successful task. A smaller model or lower effort does not guarantee lower total usage if it requires additional attempts.

These choices apply to the **Codex assistant doing project work**. The FourForces application's Claude model for resident briefs is configured separately in the application.

Guidance reviewed December 17, 2026. Model IDs and effort levels checked against the Codex model list on December 18, 2026. [OpenAI reasoning guidance](https://developers.openai.com/api/docs/guides/reasoning) · [Model selection guidance](https://developers.openai.com/api/docs/guides/model-selection) · [Choosing a model in ChatGPT](https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt)

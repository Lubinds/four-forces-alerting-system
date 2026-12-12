# 60-second demo video

One script plays the whole demo in time with the narration: problem slide → live brief in the terminal (Tavily + Claude) → HTML report with the timeline → four forces board ("unknown" topics) → closing slide. You start the screen recording and speak.

## Before recording (5 minutes)

1. `.env` has `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` (the demo makes a live search).
2. Build the board (live, ~20 s), so it opens instantly during the video:

   ```bash
   fourforces/video/demo.sh prep
   ```

3. Screen layout: Terminal and Google Chrome **maximized on the same desktop** (not macOS full screen, so switching between them doesn't animate). Terminal font ~18 pt. Close other Chrome tabs. Turn on Do Not Disturb.
4. If your terminal isn't Apple Terminal or iTerm, set the app to bring back after the first slide: `export FF_TERMINAL="Warp"`.

## Record

Start the screen recording (Cmd+Shift+5 → Record entire screen, microphone on), then:

```bash
fourforces/video/demo.sh            # FF_SPEED=1.2 fourforces/video/demo.sh if you speak slower
```

## Script and timings

| Time | On screen | You say |
|---|---|---|
| 0:00 | Problem slide | "When there's a road closure, a heat wave, a flood or a fire in Miami, information is scattered across county, city and sheriff websites, often outdated, and mostly in English." |
| 0:10 | Terminal: the command is typed and runs | "Let me ask about road closures in Doral, in Spanish." |
| 0:13 | Spinner: *Tavily: searching approved official sources…* | "Tavily searches only official sources in real time, like Miami-Dade County and the Sheriff, and drops anything outdated." |
| ~0:19 | Spinner: *Claude: writing a short summary…* → the brief appears (~0:33) | "Claude turns it into a short summary with dates and sources." |
| ~0:36 | HTML report at **Cuándo aplica** (timeline) and sources | *(short pause: let the bars and dates speak)* |
| ~0:43 | Four forces board: yellow "Sin avisos que coincidan: estado desconocido" cards | "And if there's no current information, it says so instead of making things up." |
| ~0:50 | Closing slide | "Four Forces: reliable, local, multilingual information for everyone in Miami. Thanks!" |

The live run takes 15–25 s. The script waits for it, so the times after it shift a little. If the live search fails, the script shows the saved real run from Dec 12, 2026 (`demo.json`) instead.

### Wording notes (accuracy)

- **FL511** is not searched: the brief shows it as a "Consulta directamente" (check directly) link for live traffic. The searched sources are Miami-Dade County, the Sheriff's Office, city sites, FDOT, the NWS and local newsrooms. Say "like Miami-Dade County and the Sheriff", or "and links FL511 for live traffic".
- The product says **"Not an official alert"** on every brief, so the script uses "summary" and "information" instead of "alert".

## Files

| File | What it is |
|---|---|
| `demo.sh` | The timed sequence (`prep` builds the board first) |
| `problem.html`, `close.html` | Slides (static, no scripts, light/dark) |

Outputs go to `/tmp/ff-video/` (`doral.html`, `board.html`). Nothing is written to the repo.

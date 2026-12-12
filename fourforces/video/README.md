# 60-second demo video

The whole demo plays in **one browser window** (the web app's demo mode, `/?demo=1`), with cross-fades instead of tabs. The story goes: problem scene → the area and topic are picked → live progress (Tavily searching the listed official hosts, then Claude writing) → the brief fades in and scrolls to the timeline → the four forces board ("unknown" topics) → closing scene.

## Before recording

1. `.env` has `ANTHROPIC_API_KEY` and `TAVILY_API_KEY` (the brief is searched live).
2. Optional, less than 10 minutes before recording: `fourforces/video/demo.sh prep` pre-builds the board, so it's ready instantly. Without it, the board builds in the background during the first scenes.
3. Do Not Disturb on. Microphone ready.

## Record

```bash
fourforces/video/demo.sh             # FF_SPEED=1.2 fourforces/video/demo.sh if you speak slower
```

A Chrome window opens on the problem scene, with no tabs or address bar. Press **Cmd+Ctrl+F** for full screen, start the screen recording (Cmd+Shift+5 → record the window or the screen, microphone on), then press **Space**. Press **→** to skip a pause, and **Esc** to leave demo mode. Press Ctrl+C in the terminal at the end to stop the server.

## Script and timings

| Time | On screen | You say |
|---|---|---|
| 0:00 (Space) | Problem scene, its cards fading in | "When there's a road closure, a heat wave, a flood or a fire in Miami, information is scattered across county, city and sheriff websites, often outdated, and mostly in English." |
| 0:10 | Cross-fade to the app: Doral and *cierres de vías* get picked, the button is pressed | "Let me ask about road closures in Doral, in Spanish." |
| 0:13 | **Tavily** step spins, and the approved hosts appear one by one (miamidade.gov, mdso.com, cityofdoral.com, fdot.gov…) | "Tavily searches only official sources in real time, like Miami-Dade County and the Sheriff, and drops anything outdated." |
| ~0:19 | **Claude** step spins, with a live timer | "Claude turns it into a short summary with dates and sources." |
| ~0:35 | The brief fades in, then scrolls to the **Cuándo aplica** timeline | *(short pause: let the bars and dates speak)* |
| ~0:45 | The four forces board: yellow "Sin avisos que coincidan: estado desconocido" cards | "And if there's no current information, it says so instead of making things up." |
| ~0:52 | Closing scene | "Four Forces: reliable, local, multilingual information for everyone in Miami. Thanks!" |

The live Claude step takes 15–30 s. The demo waits for it, so the later times shift. If it runs long, press → during the timeline pause.

### Wording notes (accuracy)

- **FL511** is not searched: the brief shows it as a "Consulta directamente" (check directly) link. The searched hosts appear on screen during the Tavily step.
- Every brief says **"Not an official alert"**, so the script uses "summary" and "information" instead of "alert".

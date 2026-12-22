# 60-second demo video

The automated demo (`/?demo=1`) shows a Spanish road-closure brief for Doral, its timeline and the full four-element board in **one browser window**. For a separate recording of the current Water filter, see [Checking flood notices](#checking-flood-notices).

## Before recording

1. Follow the [setup instructions](../README.md#setup) and configure both keys for the live demo. Opening demo mode requests the board in the background, even before you press **Space**. The recorded brief always runs a fresh search.
2. Optionally run `fourforces/video/demo.sh prep` less than 10 minutes before recording to cache the board. This runs all 10 topics and may use provider credits.
3. Turn on Do Not Disturb and check your microphone.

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
| 0:13 | **Tavily** step spins, and the approved hosts appear one by one (miamidade.gov, mdso.com, cityofdoral.com, fdot.gov…) | "Tavily searches public agencies and local news. We check dates and look for an official notice to confirm a closure." |
| ~0:19 | **Claude** step spins, with a live timer | "Claude turns it into a short summary with dates and sources." |
| ~0:35 | The brief fades in, then scrolls to the **Cuándo aplica** timeline | *(short pause: let the bars and dates speak)* |
| ~0:45 | The four forces board: yellow "Sin avisos que coincidan: estado desconocido" cards | "And if there's no current information, it says so instead of making things up." |
| ~0:52 | Closing scene | "Four Forces: reliable, local, multilingual information for everyone in Miami. Thanks!" |

The live Claude step takes 15–30 s. The demo waits for it, so the later times shift. If it runs long, press → during the timeline pause.

### Wording notes (accuracy)

- **FL511** appears as a "Consulta directamente" (check directly) link. The searched hosts appear on screen during the Tavily step.
- Each brief includes a disclaimer in the chosen language. Describe it as a summary of public sources.

## Checking flood notices

For a manual walkthrough with the [local server](../README.md#4-web-app) running, open [Miami Beach with Water selected](http://localhost:8000/?lang=en&area=miami_beach&force=water). Selecting Water loads the NWS county warning feed.

1. Point out the FEMA A/V-zone overview on first load. Open **Layers** in the bottom-left: FEMA hides and the four element icons appear in one row. Choose **Water** to show all Water topics, then open **⋯** and choose **Rain & flash floods** or **Coastal flooding & storm surge**. Close the details panel and show the NWS notice list. If a boundary is visible, open it and show the official source link. Press **Get brief** for a source-linked summary.
2. Show the source, scope and dates if a notice is available. If there is no match or a search fails, show the actual status and explain what remains unknown.
3. Point out that each dot represents an area's search result. Show the notice list for warnings without drawable boundaries.

## Map layer demo notes

For a short map-only recording, start with FEMA visible, then show the **Layers** row and **⋯ Map details** panel. The panel lists one element per line and its topic choices on the same line. Demonstrate **Land → Street flood** for recent, located NWS reports in both counties; use a marker popup to show the report time, source and separate closure links. Then demonstrate **Fire → NASA satellite detections** if `FIRMS_MAP_KEY` is configured: the off-by-default topic shades approximate VIIRS scan/track footprints and opens satellite, acquisition, confidence, FRP and footprint details on click. A missing detection or stale feed is not proof of safety. See the [map data and limitations](../README.md#flood-map-roadmap) and [NASA footprint implementation notes](../../FIRMS_IMPLEMENTATION_PLAN.md#pixel-footprint-follow-up-fp1fp3).

Record the [planned flood map walkthroughs](../../RESEARCH_PRD.md#delivery-and-release-criteria) as their [phases](../../TODO.md#flood-map-roadmap) ship. Label any sample data used in a recording. The automated script continues to cover Doral road closures.

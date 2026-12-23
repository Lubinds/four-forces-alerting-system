# Redesign step 6: wording, English and Spanish

## Word list

| Use | English | Spanish | Instead of |
|---|---|---|---|
| A National Weather Service product | alert | alerta | notice, aviso |
| A city or county health notice, such as boil-water | notice | aviso | — |
| Starting a paid search | Search sources | Buscar fuentes | View board, Get brief, Ver tablero |
| Picking where you are | pick a place (list or map) | elegir un lugar | select a map marker, punto |
| Air, Water, Fire and Land together | all four elements | los cuatro elementos | four forces board, tablero |
| Nothing active | not proof of safety | no prueba que no haya riesgo | local conditions remain uncertain |
| A feed we could not reach | Could not reach NWS: status unknown | No se pudo consultar el NWS: estado desconocido | two longer variants |
| An alert with no shape | no map outline | sin contorno en el mapa | no drawable boundary |
| County names on the page | Miami-Dade, Broward | Miami-Dade, Broward | "Miami-Dade County" in Spanish |

## What changed

- **"Notices" became "alerts" wherever a string means NWS products.** That covers the Layers names, the help text, the feed status lines, the popup link and the flood legend, in both languages. Spanish used "avisos", which is also the NWS word for a *warning*, so "Avisos de tormenta" could read as "storm warnings".
- **"Board" and "marker" are gone** from the page. "View board" is now "Search sources", the same label as on the area summary. The map hint now says you can also pick your place on the map, since a dot opens the area summary and no longer starts a search.
- **The power note** says the *Land search* links to FPL Power Tracker. "The brief" no longer exists as a button.
- **County names** in the Start view, the place list and the street-report line drop "County". Before, the Spanish page showed "Miami-Dade County: ninguna vigente".
- **The "nothing active" and "failed" wording** in the map panel now matches the area summary word for word.

## Kept on purpose

- **Topic names are unchanged.** They appear in search prompts, templates, tests and shared links, and renaming them is a larger change with its own risk. "Boil water" reads as a chip but is clunky in sentences ("No matching boil water notice").
- **Place names stay as the county lists them,** for example "City of Miami".
- **Search results keep the label "Notices found".** It describes what a search found in agency and news pages, not NWS products.

## Tests

- [test_wording.mjs](../../fourforces/test_wording.mjs) covers the page's three string tables: the main page text, the area summary and the flood legend. For each one it checks:
  - English and Spanish have the same keys and placeholders
  - no Spanish string is left in English
  - the word list holds: no "board" or "marker", and no NWS "notices" in English or "avisos del NWS" in Spanish
- [test_wording.py](../../fourforces/test_wording.py) checks the same key and placeholder rules for the brief's own labels and topic names.
- Changed: three map tests and one landing test that matched the old text.

## Measured

- All 24 view screenshots (3 widths × EN/ES × light/dark, before and after a search) have no text below 4.5:1 contrast and no sideways scrolling.
- Python: 491 passed, 14 skipped. JS: 55 passed.

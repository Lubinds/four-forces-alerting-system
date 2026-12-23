# Redesign step 3: visual system

The tokens are at the top of [style.css](../../fourforces/web/style.css). Surface, text, muted and link colors stay in `brief.py` `HTML_CSS`, which the static reports share.

## Tokens

| Group | Tokens |
|---|---|
| Type | `--fs-xs` 12 · `--fs-sm` 13 · `--fs-md` 15 · `--fs-lg` 17 · `--fs-xl` 22 px |
| Spacing | `--sp-1` 4 · `--sp-2` 8 · `--sp-3` 12 · `--sp-4` 16 · `--sp-5` 24 · `--sp-6` 32 px |
| Shape | `--radius-sm` 6 · `--radius` 10 · `--radius-lg` 12 px |
| Tap size | `--tap` 44 px (minimum target) |
| Buttons | `--accent`: #1b66c9 light, #1f6fd1 dark. `--on-accent`: white. |
| Status | `--status-info` #1b66c9 (reported) · `--status-unknown` #fbb315 (nothing found) · `--status-failed` #c62f30 (search failed) · `--status-off` #8a8a8a (not checked) |
| Map | `--map-ink` #191919 · `--map-link` #1a5fb4. The map stays light in both themes. |

The status fills match `STATUS_STYLE` in `brief.py` and `STATUS_COLOR` in `app.js`. Each status also has a symbol and a word, so color is never the only cue.

## Contrast (WCAG AA ≥ 4.5:1 for text)

| Pair | Before | After |
|---|---|---|
| Get brief, white text on the button, light | 4.13 | 5.54 |
| Get brief, white text on the button, dark | 3.43 | 4.94 |
| "i" on the reported dot | 4.13 | 5.54 |
| "!" on the failed dot | 4.41 | 5.45 |
| Map +/− and credits, dark theme | 2.46 | 15+ / 6+ |
| Text below 4.5:1, across 24 screens | 2 light / 6 dark per screen | **0** (lowest 4.53) |

The guard is [test_ui_contrast.py](../../fourforces/test_ui_contrast.py), which checks 360 px ES dark and 1280 px EN light, before and after a brief. It fails on the old colors.

## Tap size

The language buttons, map zoom, Show whole county and Refresh grew from 30 px to 44 px.

Still to do:
- **Step 4:** the area dots.
- **Steps 5 and 7:** the source chips (20 px), the Google Maps and Check directly links (15–18 px), and the legend title (23 px).

Inline text links are exempt from WCAG's 24 px rule, but the Topic view still turns them into 44 px rows.

Type and spacing tokens apply to existing rules as each view is rebuilt in steps 4 and 5, to avoid restyling twice.

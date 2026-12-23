# Redesign step 7: accessibility

Checked against WCAG 2.2 AA on the redesigned page, with a keyboard and the page's accessibility tree, at 320, 360, 768 and 1280 px in light and dark.

## Found and fixed

| Problem | Who it hurt | Fix |
|---|---|---|
| After **Search sources**, keyboard focus fell to the top of the page | Keyboard and screen-reader users lost their place | When the answer is ready, focus moves to its heading ("Doral · Water") |
| The whole answer was a live region | A screen reader would read the full board aloud | The answer is no longer live; one short status line says "Doral · Water: results ready." or the error |
| Pressing a topic chip lost focus, because the chips are redrawn | Keyboard users | Focus stays on the chip that was pressed |
| The area lines are redrawn when feeds arrive | A focused **Search sources** button could vanish | Focus returns to the same element's button |
| The place search gave no feedback, and Enter did nothing | Screen-reader and keyboard users | A status reads "1 place(s). Enter opens the first." or "No place matches…", and Enter opens the first match |
| The page had no level-1 heading | Screen-reader users navigating by headings | The brand is marked as heading level 1; it looks the same |
| Standalone links in an answer were 15 px tall: topic names, map links, the S1 chip, source titles | Touch users (WCAG 2.5.8 asks for 24 px) | These links are now at least 24 px tall |

## Checked and already fine

- **Focus:** every control shows a visible focus ring. Map dots draw a 4 px ring in the link color.
- **Names:** every button and field has a name. **Search sources** buttons say which element they search, for example "Search agencies and news: Water".
- **State in words:** each area line says its state in words ("Reported", "Nothing active", "Check failed"), not only with a symbol or color. The chips report which one is pressed to screen readers (`aria-pressed`).
- **Reduced motion:** honored (`prefers-reduced-motion`).
- **Contrast:** no text below 4.5:1 on any of the 24 screens.
- **Reflow:** no sideways scrolling at 320 px (400% zoom), before or after a search.

## Left as is

- **Map dots stay 12 px,** under the 24 px minimum. WCAG allows that when the same choice is available elsewhere, and the place list offers every place with 48 px buttons. The dots also stay in the Tab order after the answer, for people who use the map.
- **Links inside a sentence or a long title keep the text's height.** WCAG exempts inline links. One long source title at 1280 px is 18 px tall.
- **Not tested:** a real screen reader (VoiceOver, TalkBack). This step used the accessibility tree and keyboard only. Testing with a real screen reader on a phone is the remaining check.

## Tests

[test_accessibility.py](../../fourforces/test_accessibility.py), 6 tests:
- a keyboard-only path: type a place, Enter, Tab to Water, Enter, focus lands on the answer's heading, status line, chip keeps focus
- no match is announced
- a failed search is announced
- map dots show focus
- links in an answer are at least 24 px tall
- no sideways scrolling at 320 px

Full suites: Python 497 passed, 14 skipped; JS 55 passed.

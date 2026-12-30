# Bugs & Iterations

## 2026-12-30: ITER: Stack card removed

**Asked by Joona:** "this takes up too much of the screen on my git. remove this 2nd page" (showing the tall 9-group Stack card).
**What:** removed the Stack `<picture>` block from `README.md`, deleted `assets/stack-dark.svg` and `assets/stack-light.svg`, and removed `STACK`, `stack()`, and unused helpers from `scripts/build.py` so only the charcoal-glyph header card remains.
**Verified:** rebuilt the two header SVGs with `scripts/build.py --preview` (identical XML, 0 diff on `header-*.svg`), ran SVG geometry checks across 1280/768/390 px (0 problems), and verified the live `Joona-t/Joona-t` README on GitHub.
**Files:** README.md, scripts/build.py, assets/stack-dark.svg (deleted), assets/stack-light.svg (deleted)

## 2026-12-11: ITER: Languages card removed, Gemini added to Stack

**Asked by Joona:** "remove this from my git but kee the stack", then "add gemini as well".
**What:** the Languages card is gone from the README, with its SVGs, `data/languages.json` and the code that drew and counted it (`languages()`, `refresh()`, `--refresh`). Stack's agents / ai line is now Claude Code / Gemini / MCP / LangGraph / local models.
**Verified:** `check_svg_diagrams.py` on the four SVGs inline: 0 problems. Screenshots read in dark at 878 px and light at 390 px; the longer agents line ends inside the rule.
**RSI:** ~5 min -> none -> none, one-off edit.
**Files:** README.md, scripts/build.py, assets/*.svg, data/languages.json (deleted)

## 2026-12-04: ITER: charcoal glyph cards (the lovespark.love basalt / cream look)

**Asked by Joona:** "this is tacky let's change it to be sota and charcoal themed from our glyph grid work and themes".
**What was tacky:** the name as a 5x7 dot font of `#` and `@`, a typewriter line, rounded gold gradient bars, pill chips, boxes with thick rounded borders.
**What:**
- `scripts/glyphs.py` is now the site's charcoal ink as vectors. A glyph is its strokes (the hatching ramp ╷ ┆ ╎ ¦ │ ┃ ║ as short vertical line segments), not a character, so nothing depends on the reader's fonts. `lettering()` sets Cinzel (the basalt display face; `scripts/fonts/Cinzel.woff2`, OFL) into a mask with Pillow and clips every glyph's strokes to the letter: true letter outlines, hatched fill, a few dry gaps. `field()` is the site's glyph field (value noise, 4x4 Bayer, density ramp) and fades to nothing where text sits.
- Header: JOONA large, TYRNINOKSA beneath it at .82 of its width so the J's tail hangs clear; a lozenge rule; the two lines of copy. An ember glint crosses the name every 11 s and the field drifts by cross-fading three moments of the noise.
- Languages: each bar is a tally of strokes with an accent stroke at its tip and faint ticks for the rest of the scale; counts unchanged from `data/languages.json`.
- Stack: a ruled ledger, tools split by slashes. No pills.
- Colours are the site's tokens: basalt stone `#16171a`, beige ink `#ece3cc`, ember `#d9a23b` for GitHub dark; cream paper `#ece3cc`, ink `#232220`, oxblood `#7a1f1a` for GitHub light.
**Defects found on the way:** the J's tail ran into the T below it (surname narrowed and shifted); the surname's letters touched (the width forced negative spacing; cap height 36 -> 32); titles at 17 units read as dust (denser ramp, cap 20); random gaps in the tallies looked like missing data (removed).
**Verified:** `check_svg_diagrams.py` on the six SVGs inline: 0 problems; on a known-bad build with the field running under the text it fails 21. Every SVG parses as XML (the build asserts it). Under reduced motion the name, field and tallies are still and fully drawn (computed styles read in Chromium). Screenshots read in dark and light at 878 px and 390 px.
**Size:** header 50 -> 60 KB, languages 7 -> 34 KB, stack 7 -> 12 KB (the lettering and field are paths now).
**RSI:** ~35 min, 3 build-and-look rounds -> each round was found by eye (collision, cramped letters, faint titles) -> none worth automating for a one-off card set; the text-on-art class is already gated by the check.
**Files:** scripts/build.py, scripts/glyphs.py, scripts/fonts/{Cinzel.woff2,OFL.txt}, assets/*.svg

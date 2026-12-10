# Engine audit (December 2026): why the output looked templated, and what changed

## What was inspected
SKILL.md, every script in `scripts/` and `scripts/deckkit/`, the reference PDFs (rendered and
measured), and every deck the engine had produced (loop benchmark A/B, Rivalry in three systems,
Forge v1 deck).

## Root causes, in order of impact

1. **Layouts were coordinates measured from the references.** `layouts.py` placed headlines, bodies
   and figures at positions read off deck.pdf and xyz.pdf (`at(cv, ref_top, ...)`, `FIG_REGIONS`,
   triad tops 142/117, notes at x 1092). Any content poured into them came out as a reference
   page with new words. This is the main reason output "copied" the references.
2. **Systems A and B were reproductions; the "original" themes were recolourings.** Swiss, noir and
   paper were derived from A's type-role table and used the same 13 layouts, so three "styles"
   shared one skeleton. The Forge deck v1 was system A with the accent swapped to orange.
3. **No grid, no baseline.** Vertical positions were tuned per layout, so rhythm differed page to
   page and nothing aligned across pages. There was no notion of columns.
4. **One slide formula.** headline + body + figure + kicker on almost every page, the main reason
   decks felt generated rather than edited.
5. **No editorial furniture.** No running heads, figure numbers, captions, evidence notes; nothing
   that tells a reader they are holding a publication.
6. **Type too small and too timid for a reading document**, and line breaks (widows) unmanaged
   outside headlines.
7. **Highlight italics were synthetic** for most families (the font index ignored separate italic
   families), so PDF and PPTX disagreed.

## What was sound and is kept
- The scene graph written twice (native PPTX shapes; SVG to Chromium PDF with embedded fonts).
  Vector quality, font fidelity and editability are already where they should be; HTML/CSS layout
  was considered and rejected because it gives less control over measured line breaks and cannot
  produce editable PPTX from the same geometry.
- Real font metrics for every line (`textfit`), the figure library (diagram router, process,
  table, chart, timeline), the facts ledger and copy linter, the dual-render QA.

## What was replaced or added
| Area | Before | Now |
|---|---|---|
| Reference use | templates (coordinates, fonts, colours) | `analyze_reference.py` extracts page-relative principles; invariants become QA bands, art-direction variables stay free; reference fonts and palettes are blocked for new work |
| Art direction | pick one of 5 fixed themes | `deckkit/direction.py`: brief -> three distinct design systems (concept, OKLCH palette from project hue anchors, type pairing from a 12-family library, modular scale on a baseline unit, 12-col grid, graphic/diagram/image language) with originality checks and automatic hue walks |
| Composition | 13 fixed layouts | `deckkit/compose.py`: content-driven page kinds on the grid and half-baseline; compositions chosen from content length, figure type and archetype |
| Typography | headline balancing only | measured wrapping everywhere, widow control, column flow without widows/orphans, line pitches on the half-baseline, true italic families, numerals aligned on cap height, lockups set as one measured block |
| Furniture | page number + kicker | running heads, folios, numbered figures and captions, contents, evidence-id footers, colophon |
| Formats | 1920x1080 only | `screen`, `a4-landscape`, `a4-portrait` page sizes through every writer |
| QA | overflow, fonts, render drift | + `qa_publication.py`: baseline grid, column grid, margins, glyph collisions, widows, measure, size count, whitespace/accent bands, originality, embedded fonts, numbers vs ledger; + fonts-missing PPTX render; + independent reviewer |

The deck engine (`build_deck.py`, layouts, systems A/B) remains for slide decks and as the
calibration record of the references.

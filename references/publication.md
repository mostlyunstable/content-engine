# Publication spec, page kinds, typography and geometry

`scripts/publish.py` composes pages from content. You never give coordinates.

```json
{"meta": {"title": "...", "running": "Project · An engineering case study", "code": "PRJ-CS"},
 "pages": [ {"kind": "cover", ...}, {"kind": "figure", ...}, ... ]}
```

Every page except the cover takes `section` (running head, right) and `facts` (ledger ids, printed
in the footer and checked by QA). Headlines take `highlight` (one phrase; the system decides the
treatment: italic, colour, underline or block).

| kind | content | composition |
|---|---|---|
| `cover` | title (`\n` breaks), highlight, standfirst, kicker, masthead, issue, contents `[[n, title]]`, meta `[[label, value]]`, motif (a figure spec) | masthead (journalism/research), plate (industrial/brutalist: title lockup on the bottom margin, motif top right), schematic (swiss/diagrammatic) |
| `findings` | title, deck, kicker, items `[{value or label, title, text, emphasis}]`, per_row | rule-hung items in rows at a steady rhythm; values set as stats |
| `opener` | number, title, body `[paragraphs]` | oversized numeral cap-aligned with the title; body flows under the title |
| `essay` | title, deck, body `[paragraphs]`, aside `{type: pullquote/notes}` | 1 or 2 text columns by length, aside in the outer 3 columns |
| `figure` | title, deck, figure, caption, notes `[...]`, figure_layout `wide/side` | wide: figure under the title block, notes in the outer column; side: text column left, figure right. Figures are numbered automatically |
| `compare` | title, deck, columns `[{label, title, points, emphasis}]` | equal columns; the emphasised one is an inked panel that hugs its content |
| `closing` | title (lockup), highlight, text, colophon | one measured lockup, short paragraph, two-column colophon |

Figures are the library from `references/layouts.md` (diagram, process, timeline, table, chart,
cycle, stack, code, image, chat), drawn in the system's diagram language and grouped so they move
as one object in PowerPoint.

## Choosing pages
Let the content pick the kind: a mechanism is a `figure` (diagram or process), a comparison of
numbers is a `figure` with a chart or table, a list of findings is `findings`, an argument is an
`essay`, a contrast is `compare`, a new part of the story starts with an `opener`. Page count
follows the story; Forge needed 17.

## Typography rules the composer enforces
- Wrapping uses the real font metrics at the size used; a last line holding one word is fixed by
  narrowing the measure (up to 50%) rather than accepted.
- Columns break without widows or orphans (never one line of a paragraph alone at a column edge).
- Paragraph space is half a line, so text stays on the half-baseline grid.
- Display lines break on meaning (`\n`) and are set as one block; highlights use true italic
  families.
- Section numerals align on cap height with the title they introduce.
- Minimum 15 px (7.5 pt) anywhere; body measure 45 to 90 characters.

## Geometry
- `x = margin + col * (col_w + gutter)` on a 12-column grid; text starts on a column edge.
- Every text top, rule and figure edge snaps to the half baseline unit.
- Running head at the top margin, folio and evidence footer on the bottom margin; nothing else
  enters the margins (the opener numeral may optically overhang by a few pixels).

## Formats
`screen` 1920x1080 (16:9; PDF for screens and an editable PPTX), `a4-landscape` 1754x1240,
`a4-portrait` 1240x1754 (reports and explainers). Set `format` in the brief or `--format`.

# Themes

A theme is a complete visual system: ground, ink, accent, three typefaces with jobs, card material,
connector style, highlight style, pill style, texture. All defined in `scripts/deckkit/themes.py`.

## Catalogue

| id | origin | look | choose when |
|---|---|---|---|
| `pixel-brutalist` | System A, measured from reference A | an independent engineering publication: cream graph paper (42.2 px grid), Pixelify 700 caps, Hanken 500 body, Patrick Hand asides, window cards with 6 px hard shadows, dashed ink arrows with rounded corners, yellow marker | dev tools, infra, automation, agents, internal engineering talks; builder audiences |
| `cobalt-editorial` | System B, measured from reference B | an art-directed technical magazine: cobalt `#2443D0`, Big Shoulders 900 caps, Familjen body, bold Caveat annotations, taped cream stickies that tilt with their contents, hand-drawn yellow strokes, ellipse highlights | explainers, conference talks, education, product stories for mixed audiences |
| `swiss-minimal` | new | warm white, Archivo ExtraBold sentence case, flat tiles with a red rule, hairline arrows, Instrument Serif italic asides | premium product, B2B SaaS, design-led teams, investor and exec audiences |
| `noir-terminal` | new | near-black, dot grid, Space Grotesk, outline cards, lime accent, `// mono` annotations | security, data/ML, backend & platform engineering, deep technical reviews |
| `paper-serif` | new | warm paper, large Instrument Serif headlines with italic accent words, terracotta, Caveat notes | research, writing, social impact, editorial/long-read case studies, design portfolios |

Picking: match the **audience** first, then the **project's character**. If nothing points anywhere,
`swiss-minimal` for business audiences and `pixel-brutalist` for technical ones. Don't default to the
same theme every time: two different projects should rarely look identical.

Preview any spec in another theme: `python3 scripts/build_deck.py spec.json -o out/x.pptx --theme noir-terminal`.

## Adjusting a theme for a project

`theme_overrides` in the spec merges into the theme. Typical: brand accent.
```json
"theme_overrides": {"colors": {"accent": "FF5A1F", "on_accent": "FFFFFF", "pill_text": "FF5A1F"}}
```
Check contrast: `on_accent` must read on `accent` (qa.py warns below 4.5:1 for small text).
If the project has a strong brand (logo colours in screenshots/README), take its primary as accent and
keep everything else; never import more than one brand colour.

Systems A and B are reproductions, measured to within a few pixels of the references (see
`measurements.md`). Don't "improve" their tokens casually; re-run the calibration
(`scripts/compare_ref.py`) after any change. The three originals derive from them and inherit their
type-role structure.

## Creating a new theme

Copy an entry in `THEMES` (or derive one with `_derive()` as SWISS/NOIR/PAPER do) and change tokens.
The `type` table maps every role (hero, statement, triad, h2, body, lead, small, note, kicker, label,
card_hand, node_hand, edge, group, th, td_label, td, td_hand, list_item, list_num, chat_who, chat_text,
contrast_tag, contrast_text, stat, code, pill, page, meta, byline, tag, caption, card_title) to
(font key, size px, line height, tracking em, uppercase, colour key). Size roles per component, as the
references do. Other tokens:

- `colors`: `bg, texture, ink, text, muted, paper, paper_text, accent, on_accent, rule, group, shadow,
  dark, on_dark, pill_bg, pill_text, kicker` (+ `tape` for sticky cards). Hex without `#`. `shadow: None` = no shadow.
- `fonts`: `display, body, body_strong, label, hand, mono, kicker, stat` (+ `hand_italic: True` to use
  an italic serif as the hand voice). Each must be an installed family name; add new TTFs to
  `assets/fonts` (static instances: `scripts/build_fonts.py` shows how to cut them from variable fonts).
- `display`: `upper`, `tracking` (em), `lh`, optional `size_boost` for condensed faces.
- `label`: `upper`, `tracking`.
- `card`: `window | sticky | flat | outline | paper`. `connector`: `dashed | hand | hand-ink | solid`.
- `highlight` (in-slide) and `cover_highlight`: `block | color | italic | ellipse | underline | none`.
- `texture`: `grid | dots | None` (+ `texture_step`). `pill`: `solid | outline | square | underline`.
- `table`: `window | paper | rules`. `tilt`: max sticky rotation in degrees. Optional `hand_prefix` ("// ").

Rules that keep a new theme good: one accent; display face with real character (condensed, pixel,
serif display, wide grotesk) paired with a calm grotesk; a hand/aside voice that differs clearly from
the body; card material that matches the connector style (paper ↔ hand-drawn, digital ↔ dashed/solid).

## Fonts

All bundled fonts are SIL OFL (licences in `assets/fonts/`), free to embed in documents. PowerPoint
renders them only where they are installed: deliver the `.pdf` alongside the `.pptx`, and tell the
user to install `assets/fonts/*.ttf` (or zip them next to the deck) before editing on another machine.

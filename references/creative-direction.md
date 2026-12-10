# Creative direction: how a project gets its own design system

The references teach *craft*; they never supply the look. `scripts/analyze_reference.py` measured
both reference decks (`references/principles/principles.md`). They tell the same nine-page story in
opposite art directions, and what they share is the part worth learning:

- about 6 type sizes a page, display:body scale 5 to 6x, and a strict type hierarchy
- about 6 left-alignment axes a page, with ~84% of text lines sitting on a shared axis
- a constant outer margin (~5% of page width) and generous whitespace
- ~110 words a page; one accent colour used sparingly (under ~14% of the page)
- every page says one thing, and the display type carries it

What they disagree on (ground, colour field, typefaces, decoration, illustration style) is free per
project. Those values are recorded so new work can be checked *against* them for originality.

## Process

1. **Write the brief** (`work/brief.json`): subject, audience, purpose, personality tags, subject
   tags, `hue_anchors` (OKLCH hues that belong to the project: Forge used ember 38, steel 250,
   patina 200), `neutral_hue`, `density`, `format`.
2. **Propose.** `direction.propose(brief)` ranks the archetypes by affinity with the brief and picks
   three that differ in display class and ground. Archetypes are starting points:
   swiss-editorial, technical-journalism, industrial-documentation, research-editorial,
   contemporary-brutalist, diagrammatic. Each is mixed with the brief: palette from the project's
   hue anchors, a font variant per proposal, density from the brief.
3. **Prototype.** `publish.py --prototype` renders a cover and a dense page (pages marked
   `"prototype": true`) in each direction, writes `directions.png` and `directions.md`, and
   scores the prototypes against the craft bands (whitespace, accent coverage, scale) and the
   originality check.
4. **Choose by looking.** Read the comparison sheet. Choose the direction that communicates the
   project to its audience, not the loudest one. Record why in one sentence.
5. **Publish** with `--direction <archetype>` (or a saved `.design.json` you have adjusted).

## What a design system contains (`<out>.design.json`)
concept, personality, palette (ground, ink, raised, muted, rule, accent, text-safe accent,
secondary, tint, a 6-step accent ramp), fonts (display, display italic, text, text medium, text
strong, text italic, mono), pairing rationale, case and tracking, type scale (base, ratio,
baseline unit, sizes, pitches), grid (page size, margins, 12 columns, gutter, baseline, spacing
steps), graphic language (rules, frames, markers, texture, corner), diagram style (card, connector,
node fill), highlight style, image treatment, layout principles.

## Palette construction
Colours are made in OKLCH so lightness steps look even: ground and ink from the neutral hue, the
accent at a fixed lightness and the archetype's chroma, a secondary from the next anchor, a tint
for groups. Text colours are pushed until they meet WCAG contrast (4.5:1 for text). If a proposal
lands within a few delta-E of a reference colour, or of a sibling proposal, the engine walks the
hue away and records the shift.

## Typography
Pairings come from the library in `direction.FONTS`, each tagged by class and personality
(neo-grotesk, humanist, techno-grotesk, grotesk widths, condensed poster, geometric, display
serif, oldstyle serif, contemporary serif, slab, mono). Reference typefaces are never selected.
Sizes follow a modular ratio from the base size; every page-level line pitch is a whole number of
half baseline units, so text set anywhere on the half-unit grid keeps the rhythm.

## Adding an archetype
Add an entry to `ARCHETYPES` with: concept, affinity tags, display/text candidates, accent font,
case, tracking, ratio, density, ground, palette lightness/chroma, secondary, graphic language,
diagram style, highlight, layout principles, image treatment. Add a cover composition to
`compose.COVERS` if none of masthead / plate / schematic fits.

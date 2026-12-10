# Measured specification of the two reference systems

All values on the 1920 × 1080 px canvas (1 px = 0.5 pt). Measured, not estimated:
- type sizes and positions read from the reference PDFs' text layer (pdfplumber)
- weights found by matching measured word widths against every weight of the variable fonts
- colours sampled from 1920 px renders
- geometry from pixel analysis of crops

These numbers live in `scripts/deckkit/themes.py` (type roles) and `layouts.py` (positions).
Use this file when adding a system, auditing a deck, or arguing about a pixel.

## Contents
1. Typefaces and weights
2. Type roles (size · leading · tracking)
3. Colour
4. Construction details
5. Composition geometry
6. How the engine stays calibrated
7. What v1 got wrong (audit log)

---

## 1. Typefaces and weights

| | System A (`pixel-brutalist`) | System B (`cobalt-editorial`) |
|---|---|---|
| Display | Pixelify Sans **700**, caps | Big Shoulders Display **900**, caps |
| Body | Hanken Grotesk **500** | Familjen Grotesk 400 |
| Labels | Hanken Grotesk 700, caps, +0.15 em | Familjen Grotesk 700, caps, +0.15 em |
| Hand voice | Patrick Hand 400 | Caveat **700** |
| Meta (org) | Pixelify Sans 700, 34.3 px | Big Shoulders 900, 39.6 px |

(The PDFs name the fonts "PixelifySans-Regular" and "BigShouldersDisplay-Thin". Those are the
variable fonts' default-instance names; the drawn widths match 700 and 900 exactly.)

## 2. Type roles

| Role | A size / lh | B size / lh | Where |
|---|---|---|---|
| hero (cover, closer) | 284 / 0.90 (closer 434) | 373 / 0.82 (closer 448) | bookends |
| statement | 191 / 0.98 | 212 / 0.86 | "BUILD IT IN THIS ORDER." |
| triad | 171 / 1.20 | 227 / 0.91 | stacked words |
| h2 | 111 / 0.98 (diagram slide ×0.955) | 145 / 0.86 (diagram slide ×0.83) | content headlines |
| body | 25.1 / 1.50 | 25.1 / 1.50 | paragraphs |
| lead | 26.4 / 1.40 | 26.4 / 1.40 | cover subtitle, closer CTA |
| small | 22.4 | 22.4 | triad sub-lines, byline |
| note (annotation) | 39.6 hand | 50.1 hand | margin questions, "every turn…" |
| kicker | 31.6 hand, ink | 40.9 hand, yellow | bottom-right takeaway |
| label | 15.8 caps +0.15 | 15.8 caps +0.15 | card labels |
| card hand | 27.7 | 35.6 | cycle/process card text |
| node hand | 25.1 | 33.0 | architecture-diagram card text |
| edge label | 18.5 | 18.5 semibold | verbs on arrows |
| table: head / label / text / hand | 15.8 / 17.1 / 22.4 / 27.7 | 15.8 / 17.1 / 22.4 / 35.6 | editorial table |
| list item / number | 29.0 semibold / 18.5 | 29.0 / 18.5 | numbered steps |
| chat who / text | 14.5 / 22.4 | 14.7 / 22.7 | transcript |
| pill / page | 17.1 caps / 17.1 | 17.1 / 17.1 | chrome |

## 3. Colour

| Token | A | B |
|---|---|---|
| ground | `#EEEDE6` + grid `#E0DFD8`, 42.2 px pitch, 1.5 px lines | `#2443D0` flat |
| ink / text | `#141414` | cream `#F7F2E4`; on paper `#1A1A1A` |
| paper (cards) | `#FFFFFF` | `#F7F2E4` |
| accent | `#F2C230` | `#FFD84A` |
| group fill | `#EEE6C8` | none (dashed cream outline) |
| bubbles you / other | `#F2C230` / `#FFFFFF` (outlined) | `#FFD84A` / `#E9E2CF` (rounded, no outline) |
| shadow | ink, solid, offset 6 px | `#1E38AE` strip, offset 12 px down |
| tape | none | white at 55 % opacity |
| table rules | ink 2.6 px | `#CFCBBF` 1.5 px |

## 4. Construction details

- **Window card (A):** 2.7 px ink frame; 32 px accent title bar with its own frame; three 11 px
  rings filled with paper at x+13, +32, +51; 6 px solid ink shadow down-right. Label row 20 px
  below the bar, with an 18 px line icon before the label on architecture diagrams.
- **Sticky (B):** no frame; tilt ±1.3°; tape 26 px tall, about 40 % of the card width, set ±12 %
  off-centre, ±2.5°, overlapping the top edge by 12 px; an under-strip 12 px lower in
  `#1E38AE`. Content rotates *with* the card.
- **Connectors:** A uses a dashed ink line (3.2 px, butt caps, dash 4:3), rounded corners
  (r ≈ 26) and a small solid head. B uses a hand stroke (4.4 px yellow), wobble about 1.4 px,
  rounded corners (r ≈ 30) and an open chevron head.
- **Highlight:**
  - A on covers: a yellow marker from cap height to 0.32× size below the baseline, with a right
    tail of 0.40× size.
  - A on in-slide headlines: from 0.19× size above cap height to 0.16× size below the baseline.
  - A on closers: ends 0.10× size below the baseline.
  - B: an accent word on content slides. The ellipse on the cover is loose: cap top +0.11×,
    baseline +0.29×, tail +0.32×. On the closer it is snug: +0.05×, +0.08×, +0.10×.
- **Chrome:**
  - pill: top-right, 38 px tall, text 17.1 px, glyph top at y = 63
  - page number "02 / 09": x = 95, glyph top 1003
  - kicker: right-aligned to x = 1825, glyph top about 995
  - meta block: top-right, starting at y = 120

## 5. Composition geometry (glyph tops)

| Slide job | Headline | Body | Evidence |
|---|---|---|---|
| cover | x 74, top 89, ENGINEERING to x 1856 | subtitle top 848, width ~860 | tag top ~790 |
| split / chat | top 136 (A) / 130 (B), width ≤ 760 | top 595, width ~820 | chat panel x 944–1840, y 147–905 |
| triad | words at 142 + k·206 (A); 117 + k·206 (B) | top 800, width ~1180 | notes x 1092, +72 (A) / +89 (B) under each word |
| split / cycle | top 136 | top 632, width ~730; contrast rows at 828 and 886 | ring x 905–1840, y 152–922; nodes ~268 × 166, centre ~318 wide |
| split / diagram | ×0.955 size, width ~540 | top 527, 23.7 px | x 690–1840, y 150–910 |
| full / process | top 131 | intro x 1192, top 162 | 4 columns at 454 px pitch, row pitch 271 |
| full / table | top 132 | intro x 1319, top 162 | table x 95–1825, header top ~395, rows 83 (A) / 90 (B) |
| steps | statement at top 120 | intro x 1029, top 167 | list x 1029–1825, items at 95 px pitch from ~445 |
| closer | hero 434/448 from top −48 | CTA top 885 | meta top-right |

## 6. How the engine stays calibrated

`layouts.at()` converts a reference glyph-top into a text-box top using a per-typeface factor
(`CAL`). The factor was fitted by rendering, measuring ink tops against the references, and
correcting, until all probes landed within 4 px.

LibreOffice and PowerPoint place a line's baseline at `top + L − 0.22·size` for exact line
spacing, whatever the font; the SVG writer uses the same rule, so the PDF and the PPTX agree.

To re-check after changing anything, build the reference recreation, then compare it with the
reference PDF:
- side by side: `python3 scripts/compare_ref.py REF.pdf MINE.pdf outdir`
- red/cyan overlay: cyan is the reference, red is the build.

## 7. What v1 got wrong (audit log)

v1 got the composition roughly right but executed it badly. The independent audit found:
- **Type sizes:** one global body/hand size, where the references size type per component. Card
  and table text came out 40–60 % too small, and B's hand voice was regular instead of bold.
- **Weights:** three were wrong — B display 800 instead of 900, A body 400 instead of 500, and
  Caveat 400 instead of 700.
- **Construction details:** missing card icons, white-filled title-bar rings, rounded dashed
  corners, off-centre tape, and contents that rotate with the paper.
- **Grid:** the SVG grid was drawn as a pattern, which clips each stroke to half width. It is now
  drawn as explicit lines.
- **Figure geometry:** improvised rather than measured.
- **PDF:** a LibreOffice conversion. It is now a Chromium render of the same scene.
- **Copy:** an aphorism on every kicker, repeated "X, not Y" constructions, a fencepost error
  ("eight hand-offs" for eight steps), and a part count that disagreed with the diagram.

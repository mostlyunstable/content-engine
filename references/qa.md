# Quality assurance loop

A deck is not done when the .pptx exists. It is done when it has been rendered, checked by
script, looked at slide by slide, fixed, and rendered again with nothing left to fix.

## The loop

```bash
python3 scripts/lint_copy.py work/deck.json                             # writing: filler, tics, headline rules
python3 scripts/build_deck.py work/deck.json -o out/deck.pptx           # PPTX + Chromium PDF; prints overflow
python3 scripts/render.py out/deck.pptx                                 # PDF + PPTX renders, contact sheets, drift
python3 scripts/qa.py out/deck.pptx --spec work/deck.json --facts work/facts.json
```
Then look:
1. Read `out/render/contact.png` for the rhythm of the whole deck.
2. Read **every** `out/render/pdf-NN.png` at full size; the PDF is the publication.
3. Read `out/render/contact-pptx.png` to confirm the editable deck holds up the same way. Check any
   slide whose drift is above 0.06.
4. Read `out/render/contact-nofonts.png`: the PPTX as a font-less preview or laptop shows it.
   A substitute font will change the look, but no headline may grow a line or land on other
   text. (A real report: the in-app PPTX preview had no deck fonts and "AGENT." fell onto the body.)
5. Fix the spec, rebuild, re-render and re-run until lint and qa exit 0 and the visual pass finds
   nothing. Two to four rounds is normal.
6. Last, an **independent review**: hand `references/review-brief.md`, the PDFs, the spec and the
   facts to a fresh reviewer (spawn a subagent if you can, otherwise do a cold pass yourself after
   re-reading the brief). Fix what it finds, especially logic and count errors, and rebuild.

## What qa.py catches (automated)

overflow · shrink > 22 % · type below floor (labels 13 px, text 17 px) · off-slide / outside safe area · text colliding (line-accurate)
· non-theme fonts · font substitution in either render · words lost in either render · PDF/PPTX drift
· edges routed under cards · highlights that don't match the headline · contrast · repeated
compositions / type-only streaks · word density · numbers without a verified fact · unknown or unavailable facts.

## What you must check by eye (qa.py can't)

For each slide, ask:
1. **Does the headline make a claim** a stranger would understand without the body?
2. **Is there one focal point?** The eye should land on the highlight or the emphasised node first.
3. **Diagram legibility**: arrows start/end on cards (not floating, not hidden under a card); labels
   sit beside their arrow, not on a card or another label; no arrow crosses text; loop-back lane clear of the pill.
4. **Balance**: big empty holes or a figure jammed against the text column? Adjust `figure_top/bottom`,
   `figure_width`, `col_widths`, or move content to another slide.
5. **Rag & breaks**: headline lines break on meaning; no single orphan word on a line of body; consider `\n`.
6. **Highlight**: lands on the right word, the marker/ellipse aligns with it.
7. **Images**: not distorted, the important part is visible (adjust `focus` or use `mode: "fit"`),
   callout markers sit on the thing they describe.
8. **Truth**: every visible claim matches facts.json; illustrative figures captioned as such.
9. **Deck rhythm** (contact sheet): alternating density, no run of look-alike slides, cover and closing bookend.

## Common fixes

| symptom | fix |
|---|---|
| overflow / heavy shrink in body | cut words (preferred) or move detail to notes |
| overflow in a card | shorter card text (≤ 8 words); fewer nodes; wider column (`col_widths`) |
| edge label on a card | it's on a too-short segment: give that column more width, or move the label to another edge, or shorten to one verb |
| arrows overlapping | use `from_side`/`to_side`, `via` for feedback edges, or rearrange nodes on the grid |
| headline too small | shorter headline; for statements use the `statement` layout (fills its box) |
| same-looking slides | change layout or figure; `mirror` a split; turn a list into cards or a process |
| screenshot unreadable | showcase layout (bigger), `mode: "fit"`, crop with `focus`, or phone frame |
| fonts substituted | `bash scripts/install_fonts.sh`, re-render |
| contrast warning | on dark/accent fills use `on_accent`/`on_dark`; avoid muted text on tinted fills |

Only deliver after the final render passes both the script and your visual review. Deliver the PDF too,
so the user sees exactly what you saw even before installing fonts.

---
name: case-study-deck
description: Turn a project (repo, GitHub URL, screenshots, architecture diagrams, docs, specs, or just a short description) into a designer-quality, fully editable PowerPoint case study or explainer, plus a publication-grade PDF, with real diagrams, framed screenshots, editorial writing and a rendered visual and writing QA pass. Use whenever the user wants a presentation, pitch deck, case study, project showcase, demo-day slides, architecture review, technical explainer or "slides about my project/app/repo", even if they only paste a repo link and say "make a deck", and whenever they want slides that look art-directed rather than templated.
---

# Case Study Deck

Builds a deck the way an art director and a technical editor would together:
1. Read the material and find the argument.
2. Choose a visual system.
3. Compose every slide for what it has to say.
4. Render and inspect every slide.
5. Have the work reviewed by someone who didn't make it.

Every slide is recorded once as a scene of primitives and written twice:
- `.pptx`: native shapes and text, fully editable.
- `.pdf`: SVG pages printed by Chromium with the real fonts, which is the publication.

`SKILL_DIR` below means the folder containing this file.

## Read first (once per session)
- `references/design-principles.md`: the grammar both reference decks share.
- `references/writing.md`: the editorial standard, with the failures it was learned from.

## 0. Setup (once per machine)
```bash
bash SKILL_DIR/scripts/check_env.sh      # python-pptx, Pillow, fontTools, lxml, Playwright+Chromium, LibreOffice, poppler
bash SKILL_DIR/scripts/install_fonts.sh  # bundled OFL fonts: needed for measuring, rendering and editing
```
If something is missing, install it (`pip install playwright && playwright install chromium`;
LibreOffice and poppler via apt or brew). Without Chromium you get no PDF. Without LibreOffice you
can't check the PPTX render. Tell the user rather than skipping silently.

## 1. Understand the material
Work in `work/`. Read everything before planning.
- **Repo or URL:** run `python3 SKILL_DIR/scripts/scan_project.py <path|url> -o work/inventory`.
  Read `inventory.md`, then the README, docs and the source behind every feature you might claim.
  The code is the ground truth.
- **Screenshots and diagrams:** look at each one. Note what it proves. Transcribe diagrams into
  nodes and edges.
- **Docs and specs:** extract goals, users, constraints, decisions, risks and open questions.

Ask only if the purpose or audience is unclear *and* would change the story. Otherwise infer it,
and say so at the end.

## 2. Facts ledger: `work/facts.json`
Give every claim an `id`, `claim`, `source` and `status`:
- `verified`: demonstrably true from the material.
- `inferred`: on slides only with hedged wording.
- `unavailable`: never on a slide; report it to the user.
- `illustrative`: an example you wrote; label it on the slide.

Never invent features, metrics, users, results or integrations. `qa.py` fails numbers that no
verified fact supports. Details are in `references/narrative.md` §2.

## 3. Story
Follow `references/narrative.md`:
1. Write the spine sentence.
2. Find the most compelling aspect.
3. Pick an arc. The reference arc is problem → reframe → definition → anatomy → walkthrough →
   limits → path → close; adapt it to the material.
4. Count the ideas to set the number of slides.

Draft each slide as **claim headline + mechanism body + evidence figure + kicker**, to the
standard in `writing.md`:
- Counts match the picture.
- Mechanisms are right: who writes, who reads, and when.
- Slides don't contradict each other.
- Each idea is said once per slide.
- Kickers vary and add something new.

## 4. Visual system (`references/themes.md`)
| System | Look | Choose for |
|---|---|---|
| `pixel-brutalist` | A: engineering publication — graph paper, pixel type, window cards | builder audiences, infra, agents, dev tools |
| `cobalt-editorial` | B: technical magazine — cobalt field, condensed caps, taped stickies | explainers, talks, mixed audiences |
| `swiss-minimal` | premium, one loud colour | product, B2B, executives |
| `noir-terminal` | dark and precise, mono asides | security, data, platform deep-dives |
| `paper-serif` | literary, serif display | research, writing, editorial case studies |

A and B are measured reproductions of the reference decks (`references/measurements.md`). Pick
by audience and the project's character. Use one brand accent at most, via `theme_overrides`.

## 5. Compose: `work/deck.json` (`references/layouts.md`)
- **Layouts (13):** cover, closing, statement, section, triad, split, full, steps, metrics,
  compare, cards, showcase, quote. Use `custom` for bespoke illustrations.
- **Figures (10):** diagram (grid-placed, auto-routed, icons, groups, loop-back lanes, uncertain
  links), cycle, process (with retry `loops`), chat, image, code, chart, table, stack, timeline.
- Choose each composition from its content. Alternate type-led and figure-led slides. Never use
  the same layout and figure twice in a row.
- Headlines are ≤ 9 words and break on meaning with `\n`. Highlight one phrase on about half the
  slides. Bodies are ≤ 60 words. Card text says what the part does. Edge labels are verbs.
- Use one `emphasis` per figure. Caption mock-ups "illustrative". Put `facts` on every claiming
  slide.
- Worked examples:
  - `examples/benchmark-loop/` (an explainer, both reference systems)
  - `examples/rivalry/` (a case study from a repo: inventory → facts → spec)
  - `examples/loop-engineering/` (the reference recreation)

## 6. Build, render, check, fix (do not skip)
```bash
python3 SKILL_DIR/scripts/lint_copy.py work/deck.json
python3 SKILL_DIR/scripts/build_deck.py work/deck.json -o out/<name>.pptx      # + out/<name>.pdf
python3 SKILL_DIR/scripts/render.py out/<name>.pptx                            # PDF + PPTX renders
python3 SKILL_DIR/scripts/qa.py out/<name>.pptx --spec work/deck.json --facts work/facts.json
```
Next to the deliverables you'll find `.build.json`, `.qa.md`, `.html` and `render/`
(`pdf-NN.png`, `pptx-NN.png`, contact sheets, `drift.json`).

Then:
1. Read `render/contact.png` and **every** `render/pdf-NN.png`.
2. Read `render/contact-pptx.png` to check the editable deck.
3. Apply the eye checklist in `references/qa.md`.
4. Fix and repeat until lint and qa exit 0 and nothing visible is left to fix.

**Independent review.** Give a fresh reviewer `references/review-brief.md`, the PDF, the spec and
the facts. Spawn a subagent if you can; otherwise do a cold pass yourself after re-reading the
brief. Reviewers catch what builders can't see: count errors, contradictions, thinned-out
details, tics. Apply the fixes and rebuild.

## 7. Deliver
- Send the `.pptx` and the `.pdf`.
- One line on the system and the arc you chose, plus any assumption about audience or purpose.
- A verified / inferred / not-in-the-material note listing what the user could supply.
- Fonts are bundled under the OFL. Before editing in PowerPoint or Keynote, install
  `SKILL_DIR/assets/fonts/*.ttf` (or zip them alongside the deck). The PDF shows the intended look
  in the meantime.

## Files
- `scripts/build_deck.py`: spec → scene → PPTX and PDF
- `scripts/render.py`: renders both outputs; contact sheets and drift
- `scripts/qa.py`: layout, fonts, render, facts and contrast checks
- `scripts/lint_copy.py`: writing checks
- `scripts/scan_project.py`: repo inventory
- `scripts/compare_ref.py`, `calibrate_probe.py`: reference comparison and calibration
- `scripts/deckkit/`:
  - `themes.py`: measured systems and type roles
  - `draw.py`: components
  - `figures.py`, `layouts.py`
  - `icons.py`
  - `scene.py`, `pptx_writer.py`, `svg_writer.py`
  - `textfit.py`: real font metrics
- `references/`: design-principles, measurements, writing, narrative, layouts, themes, qa, review-brief
- `assets/fonts/`: static OFL fonts with licences
- `examples/`: worked decks with specs and facts

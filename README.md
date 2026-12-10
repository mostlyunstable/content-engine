# content-engine

A Claude Skill that turns a project (GitHub repo, description, screenshots, docs, notes) into a
professionally art-directed PDF publication, with an editable PPTX: case study, project explainer,
technical report or editorial presentation.

It investigates the material, keeps an evidence ledger (verified, source-reported, reproduced,
interpretation, missing), develops an **original** design system per project (three directions
prototyped, one chosen), writes the publication, composes every page on a measured grid and
baseline, draws its own diagrams, and runs content, typography, geometry, design and publication
QA before delivery.

## Layout
| Path | What |
|---|---|
| `SKILL.md` | skill entry point (still describes the older deck workflow; see Status) |
| `scripts/publish.py` | publication pipeline: brief + content -> directions -> PDF + PPTX |
| `scripts/deckkit/direction.py` | creative-direction engine (archetypes, OKLCH palettes, type scale, grid, originality) |
| `scripts/deckkit/compose.py` | grid/baseline page composer and editorial furniture |
| `scripts/deckkit/{draw,figures,textfit,scene,svg_writer,pptx_writer}.py` | canvas, figure library, font metrics, scene graph, writers |
| `scripts/analyze_reference.py` | extracts design principles (not templates) from reference PDFs |
| `scripts/qa_publication.py`, `scripts/render.py` | publication QA; PDF/PPTX/fonts-missing renders |
| `scripts/build_deck.py`, `qa.py`, `lint_copy.py` | the earlier slide-deck engine, kept for decks |
| `references/` | engine audit, creative direction, publication spec, measured principles, writing standard |
| `assets/fonts/` | OFL font library with licences |
| `work/forge/` | first real-world test: brief, content, evidence ledger, reproduction scripts, outputs, before/after |
| `docs/HANDOFF.md` | full project context and a continuation prompt |

## Use
```bash
bash scripts/check_env.sh && bash scripts/install_fonts.sh
python3 scripts/publish.py work/forge/forge-publication.json --brief work/forge/forge-brief.json --prototype -o out/proto/
python3 scripts/publish.py work/forge/forge-publication.json --brief work/forge/forge-brief.json --direction technical-journalism -o out/forge.pdf
python3 scripts/qa_publication.py out/forge.pdf --facts work/forge/facts.json
python3 scripts/render.py out/forge.pptx
```
Requires Python 3 (python-pptx, Pillow, fontTools, numpy, pdfplumber), Playwright + Chromium,
LibreOffice, poppler.

## Status
Work in progress. Open items are listed in `docs/HANDOFF.md`: the independent review's findings
for the Forge publication (two accuracy fixes), A4-portrait polish, and rewriting `SKILL.md` for
the publication pipeline.

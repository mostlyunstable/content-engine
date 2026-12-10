# Handoff: autonomous editorial publication engine + Forge case study

Paste everything below the line into the other model and give it this repository. The repository
root is the skill; Forge working files are in `work/forge/`. The two reference PDFs are not in the
repo (third-party decks): attach them separately as reference-A-deck.pdf and reference-B-xyz.pdf.
Section 1 is the prompt; sections 2-7 are the context it refers to.

---

## 1. PROMPT

You are taking over a software project that is partly built. Continue it; do not start over unless
something below is clearly wrong. The repository root is the skill (paths below written as
`skill/...` mean the repo root); Forge inputs, ledger, reproduction scripts and current outputs are
in `work/forge/` (`audit/`, `output/`); the reference PDFs are attached separately.

**Goal.** A reusable Claude Skill (folder with SKILL.md + scripts) that turns minimal input (a
GitHub repo, a description, screenshots, docs, notes, PDFs) into a finished, professionally
art-directed PDF publication (case study, project explainer, technical report, or editorial
presentation), plus an editable PPTX where practical. The user should not have to write content,
pick layouts or design anything. The engine investigates the material, finds the real story, keeps
an evidence ledger, develops an *original* creative direction for each project, writes the
publication, composes every page on a grid, makes its own diagrams, renders, reviews, fixes and
delivers.

**Non-negotiables.**
1. Never invent metrics, features, users or results. Every substantive claim is in an evidence
   ledger marked verified implementation / source-reported / independently reproduced /
   interpretation / missing. Contradictory source numbers are reported, not reconciled.
2. The two reference PDFs (`references-pdf/`) are a *quality bar*, not templates. Do not reproduce
   their layouts, palettes, fonts, diagrams, backgrounds or decorations. Learn their principles.
   Every project gets its own design system.
3. Typography and geometry are enforced in code: measured text (real font metrics), explicit grid
   and baseline, no widows, no clipped or colliding text, deliberate line breaks, closing titles set
   as one lockup.
4. Passing automated checks is not proof of quality: render every page at full resolution and look
   at each one, then fix and re-render. Finish with an independent review by someone (or a fresh
   agent) that did not do the work.
5. Writing like a strong technical journalist: specific headlines that state an insight,
   mechanisms and decisions rather than feature lists, no filler, no hype, no unsupported claims,
   no generic openings or conclusions.

**Immediate tasks (in order).**
1. Apply the independent-review findings for the Forge publication (section 6), which are not yet
   applied. Two are accuracy blockers.
2. Finish A4-portrait support (section 5, known issues).
3. Rewrite `skill/SKILL.md` around the new publication pipeline (it still describes the older
   deck-only workflow), update `references/qa.md`, add `examples/forge-publication/` (brief,
   publication.json, facts.json), and package the skill.
4. Rebuild the Forge publication, run `qa_publication.py` to 0 errors / 0 warnings, render, inspect
   every page, run an independent review, fix, and deliver: PDF, PPTX, before/after sheet, the
   skill package, and a short summary of what changed and what remains limited.

**How to run things** (from `skill/`):
```bash
bash scripts/install_fonts.sh                     # bundled OFL fonts (needed for measuring/PPTX)
python3 scripts/analyze_reference.py refA.pdf refB.pdf -o references/principles
python3 scripts/publish.py <publication.json> --brief <brief.json> --prototype -o out/proto/     # 3 directions
python3 scripts/publish.py <publication.json> --brief <brief.json> --direction technical-journalism -o out/forge.pdf
python3 scripts/qa_publication.py out/forge.pdf --facts <facts.json>
python3 scripts/render.py out/forge.pptx          # PDF + PPTX renders, contact sheets, fonts-missing render
```
Requirements: Python 3 with python-pptx, Pillow, fontTools, numpy, pdfplumber, Playwright +
Chromium (PDF), LibreOffice (PPTX render), poppler (pdftoppm, pdffonts).

---

## 2. History (why the project looks like this)

1. **v1 skill (deck generator).** Built a PPTX case-study skill from the two reference decks
   (deck.pdf "System A": warm graph paper, pixel display type, window cards with hard shadows,
   yellow marker; xyz.pdf "System B": cobalt field, condensed caps, taped cream stickies, yellow
   hand-drawn arrows). Both tell the same 9-page "Loop Engineering" story.
2. **v2 redesign.** User said v1 looked templated. Rebuilt as a scene graph written twice (native
   PPTX shapes; SVG -> Chromium PDF), measured both references to within ~4 px, built a 9-slide
   benchmark in both systems, independent review, packaged.
3. **First real test: Forge** (github.com/mostlyunstable/forge). Deep source audit, evidence
   ledger, reproductions, a 15-slide deck. The deck used System A recoloured orange; a font-less
   PPTX preview showed headlines re-wrapping, fixed by turning wrap off for measured headlines and
   adding a fonts-missing render to QA.
4. **Current phase: "autonomous editorial publication engine."** User's brief: stop copying
   references; build reference-principle extraction, a creative-direction engine (three original
   directions with prototypes, then choose), a grid/baseline publication composer, PDF-first, multi
   format, multi-stage QA, and an original Forge publication with a before/after comparison.
   Most of it is built (section 4). The last steps were interrupted.

## 3. Forge: what the audit established (use `forge-work/facts.json`, ids F01-F36)

Forge is a "persistent engineering memory" system (README tagline "Memory is the product"):
FastAPI backend with clean architecture, code indexing (tree-sitter), vector + BM25 hybrid
retrieval, an SQLite dependency graph, conversation memory, an agent loop with tools, a Typer CLI,
a Textual dashboard, a Tauri desktop app, a VS Code extension. 58 commits from one author account,
19 Jun-20 Aug 2026; backend 309 Python files / 20,836 lines; 482 test functions. Audited at commit
1f0abf5.

**Credit (verified):** 4 layers with 15 dependency-rule tests (all pass when run); REST retriever:
intent weights, 1,500 nearest per collection, BM25 re-scores only those candidates, RRF k=60 x
intent weight, one entry per file top 30, one-hop graph expansion, 6,500-token budget at 4 chars/
token that stops at the first item that doesn't fit; retrieved text wrapped in labelled
delimiters with spoofed delimiters redacted; command policy (18 executables, shell=False, flag
denylist, path containment); indexing with content-hash parse cache, batched embeddings with
per-item fallback, incremental re-index by git diff, confidence-tiered memory candidates; 42 of 43
routes check a JWT per route (/metrics open; /health is outside the 43).

**The story (spine):** built as memory, shipped as an agent; the memory didn't come along. Three
interfaces, three pipelines: REST API -> ContextRetriever but no route passes the dependency graph
and nothing ever writes decisions/bugs to the vector store; `forge chat` CLI -> SQLite FTS5 over
Forge's *own* source (hard-coded roots), terms AND-joined; dashboard -> no retrieval, empty
history, fixed context string. The tool root (`set_tools_base_dir`) is set only in tests and the
eval harness, so in the shipped product file/shell/rule tools refuse while `run_python_code` runs
unchecked. Delegated sub-agents get no tools. PlanningEngine is never called.

**Reproduced by us:** Forge's CLI ingester + retriever (unmodified; stdlib sqlite3 shim for
aiosqlite) on its own 20 certification questions: 0 of 20 return anything (P@5 0, R@10 0). Our
OR-join variant: P@5 0.70, R@10 0.79, MRR 0.64 (MRR is our addition). Command-policy probes:
refuses ../ escapes, find -exec, git -C, bash; accepts `uv run`, `git -c`, and ../ hidden inside
a flag. Offline test subset: 56 passed (15 architecture + 41 security/agent), 8 failed (2 logic
failures in the red-team parser test, 6 missing packages/async plugin).

**Benchmark discrepancies (report, don't reconcile):** benchmark_v1 = mock retriever (reproduced);
benchmark_v2 (P@5 0.94, 25 queries) has no generating script and its dataset has 20 questions about
records absent from the repo; benchmark_v3 (P@5 0.92, 40 sessions) dataset has 2 sessions and the
script computes no P@5; qa_audit_report_v3 / certification_report_v3 = the scripts' built-in
placeholder data (reproduced exactly; "91.2% plan quality" = mean of hard-coded numbers);
certification_v2.json has no generating code and calls its performance figures simulated; v2/v3
result files were committed empty on 26 Jul and filled on 30 Jul. The only real retriever harness
(certification.py) has no committed results. Embedding model returns 1,024 dims, Qdrant
collections are created at 1,536 (Qdrant is off by default, USE_QDRANT=False).

Limit to state honestly: Forge's runtime deps could not be installed offline, so the full suite,
the API and the embedding harness were not run.

## 4. What exists in `skill/` now

| Piece | File | Status |
|---|---|---|
| Scene graph + writers | `scripts/deckkit/scene.py`, `pptx_writer.py`, `svg_writer.py` | done; any page size; headlines wrap-off in PPTX |
| Text metrics | `scripts/deckkit/textfit.py` | done; finds "X Italic" families |
| Canvas components | `scripts/deckkit/draw.py` | done; new card styles spec/rule/plain/block, hairline connector, true-italic highlights |
| Figure library | `scripts/deckkit/figures.py` | diagram router, process (with loops), timeline, table, chart, cycle, stack, code, image, chat |
| Reference principles | `scripts/analyze_reference.py` -> `references/principles/` | done; invariants become QA bands; reference fonts/palettes recorded for originality checks |
| Font library | `scripts/build_font_library.py`, `assets/fonts/` | Inter/Inter Display, Fira Sans, Bitter, Crimson Text, Lora, DM Sans, Anton + existing Space Grotesk, Archivo, Instrument Serif, JetBrains Mono; OFL licences |
| Creative direction | `scripts/deckkit/direction.py` | done; 6 archetypes, brief ranking, 3 distinct proposals, OKLCH palettes with contrast + originality/sibling hue walks, modular scale on half-baseline, 12-col grid, `to_theme()` |
| Composer | `scripts/deckkit/compose.py` | page kinds cover (masthead/plate/schematic), findings, opener, essay, figure (wide/side, portrait stacking), compare, closing; furniture (running head, folio, figure numbers, captions, evidence footer); widow control; column flow |
| Pipeline | `scripts/publish.py` | done; `--prototype` (3 directions + scored comparison sheet), `--direction`, `--format`; writes pdf/pptx/html/design.json/build.json (scene dump) |
| Publication QA | `scripts/qa_publication.py` | done; baseline/column grid, margins, glyph collisions, widows, min size, measure, size count, whitespace/accent bands, originality, embedded fonts, numbers vs ledger |
| Old deck engine | `build_deck.py`, `layouts.py`, `themes.py`, `qa.py`, `lint_copy.py`, `render.py` | kept for slide decks and as the reference calibration record; `render.py` also used for publication renders |
| Docs | `references/engine-audit.md`, `creative-direction.md`, `publication.md`, `principles/principles.md` | new; `SKILL.md` and `qa.md` still describe the old deck workflow |

Forge publication (current: `forge-outputs/forge-publication-v7.pdf/.pptx`): direction
technical-journalism chosen from three prototypes (industrial service manual: soot + ember,
expanded caps; magazine long-read: warm paper, Lora serif + Fira Sans + JetBrains Mono, petrol-teal
accent; schematic: Space Grotesk, olive). 17 pages, 1920x1080, QA 0 errors / 0 warnings, PDF vs
PPTX drift ~1%. `before-after.png` compares it with the old orange System-A deck.

## 5. Known issues not yet fixed

- **A4 portrait:** builds, but QA shows 1 error and ~60 warnings: meta value shrinks to 14.9 px
  (allow wrap or shorten), label/meta/folio/caption tops off the 7 px half-baseline (bottom/meta
  positions not snapped for this format), timeline node widows in narrow columns.
- `SKILL.md`, `references/qa.md`, `examples/README.md` need rewriting for the publication flow;
  skill not yet re-packaged with the new engine.
- Fonts-missing PPTX: italic lockups fall back to upright sans; ship a font-install note or embed.

## 6. Independent review of Forge v7: findings to apply

Blockers (accuracy):
1. p10 "Indexing is built to run twice / assumes it will be interrupted and re-run" overstates:
   the resume branch is unreachable (`get_latest_completed` filters completed jobs). Retitle
   ("Re-indexing touches only what changed") and say resume is unreachable.
2. p15 test numbers: say "41 pass, 2 fail on logic, 6 could not run here".

Should-fix:
3. p2 "42/43 routes" vs "/metrics and /health are open": /health is outside the 43; say so.
4. p4 "Five front doors" vs p12 "Three front doors": make p4 the client surfaces only (no "Hybrid
   retrieval" node; API and VS Code separate) and say on p12 "three still in use".
5. p9 must carry the as-shipped caveat (no tool root; run_python_code unchecked), not only p15.
6. p16 item 5 (1,024 vs 1,536) must appear in a finding earlier and note Qdrant is off by default.
7. p5 cut "more care than most projects of its age" (unsupported comparison).
8. p3 "a 43-route API" -> "an API (43 routes today)".
9. p8 explain that graph intent needs keywords like "depends", "imports" (show list) so row 02
   doesn't look wrong; fill the dead space under the table.
10. p13 draw a teal hairline at zero for "as shipped"; lighten counterfactual bars; explain MRR.
11. p17 methods caveat as a readable single-column box at body size, not small grey split text.
12. Gloss jargon on first use for recruiters/clients (JWT, BM25, FTS5, LIKE, MRR, rank fusion,
    ports/adapters, argv, red-team, embedding, sub-agents), e.g. a glossary strip.
13. p7 box copy: clearer box 1; box 8 "estimated at 4 characters per token"; box 6 "imports and
    dependents" and no lone "wired".
14. Don't start sentences with lowercase code; keep class names in their case (labels set
    uppercase mono destroy "ContextRetriever").
15. Grid: right-column rules and caption rules must end on column edges / the right margin;
    p10 teal rule needs a reason or goes; p2 last row cramped above folio.
16. Openers p3/p5/p11 are near-identical with 40% dead space: merge into first content page or
    anchor with a pull quote/key figure.
17. Rhythm: four similar diagram pages, three tile grids; add one framed product screenshot (e.g.
    the dashboard) and vary layouts.
18. Diagrams: half-empty boxes (p6 Presentation, p12), raise edge labels to 18-20 px, table
    captions "TABLE" not "FIG.".
19. p9 headline breaks into five ragged lines; shorten.
20. Cover: contents item 01 wraps; meta label "READ" -> "AUDITED".
21. Repetition: "wire/wired/wiring" and "front door" overused; keep each in 1-2 places.

## 7. Original requirement list from the user (condensed)

Investigate the existing engine and find real causes of poor quality; reverse-engineer the
references into principles (colour relationships, typography, grid, whitespace, hierarchy, rhythm,
storytelling) without copying; build a creative-direction engine that explores three original
directions with a cover + dense-page prototype each and chooses the strongest; a project
intelligence engine (repo source, architecture, workflows, tests, evaluation results; screenshots;
docs) with an evidence ledger; a journalist-grade writing engine; PDF-first authoring with formats
(landscape case study, explainer, editorial presentation, product-docs style, research report,
editable PPTX) and content-driven page counts; a coordinate-based typography and geometry engine
(margins, columns, baselines, measured widths, letter spacing, padding, safe areas, no accidental
wraps or isolated words, deliberate lockups); custom visuals (diagrams, schematics, charts,
composed screenshots; no stock icons or generic AI art); multi-stage QA (content, design,
typography, geometry, publication: full-res render, contact sheet, inspect every page, fix, re-render);
validate on Forge; deliver the upgraded skill, SKILL.md, reference-analysis docs, design-system
utilities, typography/layout utilities, diagram tools, rendering/QA scripts, the Forge PDF, an
editable PPTX and a before/after comparison, with dependencies and usage documented.
"Learn from the references. Do not copy them. Create something equally sophisticated, but original."

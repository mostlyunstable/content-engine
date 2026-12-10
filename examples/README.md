# Examples

## forge/
First real-world test: an engineering case study of github.com/mostlyunstable/forge, built from source
inspection, reproduced measurements and an independent review. Shows how to set out an evidence audit
fairly: credit what the code does, trace every reported number, and label which results were reproduced.
Pixel system with a project accent via `theme_overrides`.

## benchmark-loop/
The reference benchmark: a new nine-slide explainer on loop engineering, written from scratch to
the structure of the reference decks, built in both reference systems from one spec.
`facts.json` marks every number as an illustrative example. It passes lint_copy, qa and an
independent review.

```bash
python3 scripts/build_deck.py examples/benchmark-loop/deck.json -o out/a.pptx --theme pixel-brutalist
python3 scripts/build_deck.py examples/benchmark-loop/deck.json -o out/b.pptx --theme cobalt-editorial
```

## loop-engineering/
`deck.json` recreates the two reference decks (same spec, two themes):

```bash
python3 scripts/build_deck.py examples/loop-engineering/deck.json -o out/loop.pptx --theme pixel-brutalist
python3 scripts/build_deck.py examples/loop-engineering/deck.json -o out/loop.pptx --theme cobalt-editorial
```
Shows: cover/closing bookends, triad, split + chat / cycle / diagram (with group, loop-back lane,
group as edge target), full + process / table, steps.

## rivalry/
A complete case study built from a sample repo (an AI competitor-intelligence pipeline), the way the
skill is meant to run:

1. `inventory.md`: output of `scan_project.py` on the repo
2. `facts.json`: the ledger (verified / inferred / unavailable), every claim sourced to a file
3. `deck.json`: 13 slides, `swiss-minimal` with the product's orange as accent; uses statement,
   triad, showcase (framed screenshot + callouts), split + diagram, compare, full + process,
   split + code (mirrored), split + image, split + stack, full + table (honest status), steps, closing
4. `shots/`: the app screenshots supplied with the project

```bash
python3 scripts/build_deck.py examples/rivalry/deck.json -o out/rivalry.pptx
python3 scripts/render.py out/rivalry.pptx
python3 scripts/qa.py out/rivalry.pptx --spec examples/rivalry/deck.json --facts examples/rivalry/facts.json
```
Try `--theme noir-terminal` or `--theme paper-serif` to see the same story in other systems.

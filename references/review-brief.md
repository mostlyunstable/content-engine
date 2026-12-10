# Independent review brief

Give this file to a reviewer who did NOT build the deck (a fresh agent, or a person). The builder's
own review is necessary but not sufficient: builders grade their intentions, reviewers grade pages.

## Inputs
- the rendered PDF (`out/<name>.pdf`) and its PNGs (`out/render/pdf-NN.png`)
- the PPTX render (`out/render/pptx-NN.png`) and drift scores (`out/render/drift.json`)
- the spec (`work/deck.json`) and the facts ledger (`work/facts.json`)
- reference decks, if the deck claims to follow one
- the source material the deck is about (to check claims)

## What to judge, slide by slide (score 1-5, quote evidence)
1. **Claim**: does the headline state something specific and true, in ≤ 9 words? Would an engineer
   who knows the subject accept it? Topic labels ("Architecture") score 1.
2. **Mechanism**: does the body explain how or why (a mechanism, a decision, an observation), or
   does it describe in general terms? Generic description scores ≤ 2.
3. **Evidence**: does the figure carry information the text doesn't? A diagram must show real
   components and real relationships; decoration scores 1.
4. **Composition**: one focal point; nothing cramped or floating; consistent with the system's
   grid; no collisions; labels in clear space; arrows start and end on the right things.
5. **System fidelity**: type, colour, cards, connectors, chrome belong to the chosen system and to
   no other. (When matching a reference: compare against the corresponding reference page.)
6. **Voice**: reads like an editor wrote it. Flag filler, hype, tics ('not just X but Y'),
   empty kickers, sentences that could appear in any deck.
7. **Truth**: every number and named capability traceable to facts.json as verified; inferences
   hedged; illustrative content labelled.

## Deck-level
- Does the sequence build an argument (problem → reframe → definition → mechanism → operation →
  limits → path → close), adapted to the material, or is it a feature list?
- Rhythm: type-led and figure-led slides alternate; no run of look-alike slides.
- PPTX vs PDF: anything in the PPTX render that breaks (wraps, overflow, missing glyphs)?

## Output
A table: slide · scores (claim, mechanism, evidence, composition, fidelity, voice, truth) ·
the single most important fix. Then the three highest-leverage fixes for the deck. Be specific:
"slide 5: 'diff' label touches the rejects arrow" beats "tidy the diagram".

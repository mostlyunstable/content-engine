# Design principles (reverse-engineered from the two reference decks)

Read this before composing any deck. It explains *why* the engine does what it does, so you can make
the same calls on content the engine has never seen. The exact numbers (sizes, weights, colours,
positions) are in `measurements.md`; the editorial rules are in `writing.md`.

## Contents
1. The core finding: one structure, two skins
2. Shared grammar (what both decks do)
3. Where they differ (what makes each distinct)
4. Typography system
5. Colour system
6. Grid, spacing, recurring chrome
7. Diagram grammar
8. Narrative architecture
9. How complex ideas get simplified
10. Rules distilled for generation

---

## 1. The core finding: one structure, two skins

Both PDFs are the same 9-slide explainer ("Loop Engineering") with identical copy, identical slide
order and nearly identical element positions. Only the visual system changes: pixel-brutalist on cream
graph paper vs. condensed editorial on a cobalt field.

That is the most important lesson: **content structure and visual system are independent layers.**
A slide is (claim + evidence + takeaway) placed on a composition; the theme decides how cards, arrows,
highlights and type look. The engine mirrors this: a deck spec holds structure; a theme holds look.
Any spec renders in any theme.

## 2. Shared grammar

| Element | What it does | Why it works |
|---|---|---|
| Sentence headlines with a full stop ("A loop is a goal with a stop rule.") | States the slide's claim, not its topic | Audience gets the point even if they read nothing else |
| Hand-set line breaks ("RIGHT NOW, / YOU ARE THE / LOOP.") | Breaks at meaning, last line lands the punch | Rhythm; the final word carries the weight |
| One highlighted word per display headline | LOOP, YOU, the last word of a triad | Gives the eye one entry point |
| Kicker, bottom-right, handwriting | One-line takeaway or twist ("No stop rule, no loop. Just a costly while(true).") | The speaker's aside; the line people repeat |
| Section pill top-right ("04 // ANATOMY") | Numbered chapter with an evocative 1-3 word name | Orientation without a table of contents |
| Page counter bottom-left ("05 / 09") | Small, letterspaced | Pacing; quiet |
| Bookend cover + closing | Same meta block, same hero type treatment, no chrome | The deck feels closed and designed |
| Text column + evidence column | ~30-35 % text, ~55-60 % figure on content slides | Claim on the left, proof on the right |
| Labels in small caps, letterspaced (+12-16 %) | Card labels, table headers, pills | System voice: precise, structural |
| Handwritten body inside cards | "drafts the change", "fires every morning" | Human voice: what it means in plain words |
| Illustrative content is labelled ("fig. 01: an illustrative session") | Mock data is declared | Honesty. The engine keeps this habit for any mock-up |

**Three voices, three typefaces.** Display = the claim. Grotesk = the explanation. Handwriting = the aside
or the human reading of a technical part. Never mix their jobs.

## 3. Where they differ

| | A: Pixel Brutalist | B: Cobalt Editorial |
|---|---|---|
| Ground | Cream #EEEDE6 with 40 px graph-paper grid | Saturated cobalt #2443D0, flat |
| Display | Pixelify Sans 700, uppercase, leading 0.98 (0.90 on bookends) | Big Shoulders Display 900, uppercase, crushed leading 0.82-0.86 |
| Body / label | Hanken Grotesk 500 / 700 | Familjen Grotesk 400 / 700 |
| Hand | Patrick Hand, ink | Caveat 700, yellow (kickers) and cream (notes) |
| Cards | "Windows": ink border, yellow title bar with three traffic-light rings, hard 8 px offset shadow | Sticky notes: cream paper, translucent tape strip, slight random tilt, darker-blue drop strip |
| Emphasis node | Inverted (black card, yellow label) | Yellow sticky |
| Arrows | Dashed ink, solid triangular heads, mechanical right angles | Hand-drawn yellow strokes, wobble, rounded corners, open chevron heads |
| Highlight | Yellow block behind the word (marker) | Accent-coloured word, or a hand-drawn ellipse around it (cover/closing) |
| Pills | Solid ink capsule, yellow text | Cream outline capsule |
| Feel | Engineering zine, terminal, made by a builder | Magazine explainer, warm, made by a teacher |

Same information hierarchy; opposite material metaphors (digital artefact vs. paper on a desk).

## 4. Typography system

Measured on the 1092 × 612 pt source and mapped to the engine's 1920 × 1080 px canvas (1 px = 0.5 pt):

| Role | Reference size | Engine token | Notes |
|---|---|---|---|
| Hero (cover/closing) | cap height ≈ 20 % of slide height | `hero` 300 px, filled to width | Sized to fill its box, not to a fixed point size |
| H1 statement | 3-4 lines filling ~60 % of height | `h1` 150 px, fill mode | "BUILD IT / IN THIS / ORDER." |
| H2 slide headline | ≈ 7.5 % of height per line | `h2` 104 px | Same size on every content slide: consistency reads as confidence |
| Lead / body | ≈ 2.1 % of height | `body` 25 px (12.5 pt) | Short paragraphs, ≤ 60 words |
| Label | ≈ 1.4 % of height, +14 % tracking, caps | `label` 16 px | |
| Micro (pill, page no.) | ≈ 1.2 % | `micro` 14 px | |
| Hand (kicker, notes) | ≈ 2.8 % | `kicker` 34 px | |

Leading: pixel display 1.0; condensed display 0.86 (tight, lines nearly touch); body 1.42.
Ratio H2 : body ≈ 4 : 1. Hero : body ≈ 12 : 1. Big contrast is the point.

## 5. Colour system

Three colours plus tints. Ground, ink, one accent. Accent appears only on: the highlighted word, card
title bars / emphasis card, the "you" side of a conversation, the table header, number badges,
annotations (theme B). Body copy is never accent-coloured. One emphasised element per figure, max.

## 6. Grid, spacing, recurring chrome

- Side margins ≈ 5 % of width (96 px). Top chrome at ≈ 6 %, footer baseline at ≈ 93 %.
- Content band y = 120…930 px. Headline top ≈ 150 px. Body starts ≈ 55 px under the headline.
- Split slides: text column 520-700 px; figure 760-1180 px, aligned to the right margin.
- Full-width slides: headline top-left (≤ 1000 px wide), intro paragraph top-right (≈ 1240-1824),
  figure spans the margins below.
- Card internal padding 22 px; card label → body gap 10 px; diagram column gaps sized to the longest
  edge label (so labels sit in clear space).
- Chrome: section pill (top-right), page counter (bottom-left), kicker (bottom-right). Cover and closing
  carry the meta block (org + byline, top-right) instead.

## 7. Diagram grammar

1. **Cards, not boxes.** Every node is a themed card: LABEL (what it is) + handwritten line (what it does).
2. **Edges are verbs.** "kicks off", "logs it", "opens PR", "next run reads it". An unlabelled arrow is a missed explanation.
3. **Groups are boundaries.** A dashed rectangle with a caption ("Worktree · its own copy") says *these run together / in isolation*.
4. **The loop-back goes over the top.** Feedback edges detour around the whole diagram on a lane, so the main flow stays straight.
5. **One emphasised node** (inverted or accent) marks the thing the slide is about (the State file, the Stop rule, the inbox at the end).
6. **Cycles are drawn as a ring with a centre** (four stages around a "stop when" core); processes **snake** left-to-right then back (8 steps in 2 rows of 4) so the end lands near the start.
7. **Tables are editorial**: label column in caps, a middle "what happens" column in grotesk, a final "what you do" column in handwriting.

## 8. Narrative architecture

The nine slides follow a teaching arc that generalises to any project case study:

| # | Beat | Reference | Generic job |
|---|---|---|---|
| 1 | Cover | LOOP ENGINEERING | Name + one-line promise |
| 2 | The status quo hurts | "Right now, you are the loop." | Make the problem felt (concrete scene) |
| 3 | Reframe / context | "Prompt. Context. Loop." | Show the shift; position the idea |
| 4 | Definition | "A loop is a goal with a stop rule." | Define the core concept precisely |
| 5 | Anatomy | "Five parts and a memory." | How it is built (architecture) |
| 6 | Walkthrough | "A morning loop, step by step." | It in motion, end to end |
| 7 | Limits | "'Done' is a claim, not a proof." | What it doesn't do (credibility) |
| 8 | Action | "Build it in this order." | What to do next |
| 9 | Close | THANK YOU. + one-line CTA | Restate the thesis as an imperative |

Every slide earns its place by moving the argument one step. Visual weight alternates: type-led (1, 3, 8, 9)
↔ figure-led (2, 4, 5, 6, 7). Never three type-only slides in a row.

## 9. How complex ideas get simplified

- **Show the human cost before the system.** A fake-but-labelled chat transcript makes "you are the bottleneck" visible.
- **Name the parts, then show them working.** Anatomy (static) precedes walkthrough (dynamic).
- **Turn criteria into a contrast.** "make the site faster" (struck through) vs. "home page under 2s in the perf test".
- **Reduce to a count.** "Five parts and a memory", "These five stay yours", "in this order" (1-4).
- **Credit sources in the copy**, briefly ("as Osmani puts it"), instead of footnotes.

## 10. Rules distilled for generation

1. Headline = claim in ≤ 8 words, sentence case thinking, full stop.
2. One idea per slide; if you need "and", it's two slides.
3. Every content slide gets a figure unless it is a deliberate type-led beat.
4. Kicker = the sentence someone would quote. Not a summary of the body.
5. Body ≤ 60 words; card text ≤ 8 words; edge labels 1-3 words.
6. One accent, one emphasised element per slide.
7. Same H2 size on every content slide; only cover/statement/closing go big.
8. Vary compositions: no two consecutive slides with the same layout + figure.
9. Mock-ups and illustrative data are captioned as illustrative.
10. Every number on a slide traces to a verified fact.

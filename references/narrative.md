# Content engine: from raw material to a story

The deck is only as good as its argument. This file covers: intake → facts ledger → spine → arc →
slide plan. Do these in order; each step's output is the next step's input.

## Contents
1. Intake (what to read, in what order)
2. The facts ledger (verified / inferred / unavailable)
3. Finding the spine
4. Choosing an arc
5. Deciding slide count
6. Writing each slide
7. Deciding what becomes a visual
8. Words that signal confidence level

---

## 1. Intake

Read everything the user gave you before writing a single headline.

1. **Repos / folders**: run `scripts/scan_project.py <path or git URL> -o work/inventory`, read
   `inventory.md`, then open the files it points to: README, docs, entrypoints, the main modules,
   compose/CI files (schedules and services are architecture), `.env.example` (key *names* reveal
   integrations; never copy values). Read actual source for anything you plan to claim the product does.
2. **Screenshots**: look at every one (Read the image). Note what each proves: which screen, which
   feature, which data is visible. Screenshots are evidence of features *and* candidates for showcase slides.
3. **Architecture diagrams**: transcribe nodes and edges into notes; they become `diagram` figures.
4. **Docs / specs / PDFs**: extract goals, users, constraints, results. Note page/section for citing.
5. **A short description only**: that is allowed. The deck then leans on the problem, the approach and
   the design, and says plainly what is not yet known (no invented results).

Ask the user a question only if a missing fact would change the deck's *purpose* (e.g. pitch to
investors vs. internal engineering review) and nothing in the material hints at it. Otherwise infer the
most likely audience, state the assumption in your final message, and proceed.

## 2. The facts ledger

Write `work/facts.json` before the spec. Every claim that will appear on a slide must map to an entry.

```json
[
  {"id": "F1", "claim": "Scrapes competitor pricing pages on a schedule", "source": "src/collectors/pricing.py; docker-compose.yml (worker)", "status": "verified"},
  {"id": "F2", "claim": "Runs every 6 hours", "value": "6 hours", "source": ".github/workflows/collect.yml cron '0 */6 * * *'", "status": "verified"},
  {"id": "F3", "claim": "Built for product-marketing teams", "source": "README tone + Slack digest feature", "status": "inferred"},
  {"id": "F4", "claim": "Customer count / accuracy / time saved", "source": "not in materials", "status": "unavailable"}
]
```

- **verified**: directly stated in, or demonstrably true from, the material (code, config, docs, screenshot).
- **inferred**: a reasonable reading (audience, motivation, intended use). Allowed on slides only with
  hedged wording (see §8) and never as a number.
- **unavailable**: something a reader would expect (metrics, users, results) that the material does not
  contain. Never on a slide as fact. List these in the final message so the user can supply them.

`qa.py --facts` fails the build if a slide shows a number no verified fact contains, or cites an
`unavailable` fact. Put `"facts": ["F1","F2"]` on each slide; the ids go into speaker notes as sources.

Never invent: features, metrics, user counts, customer names, results, integrations, performance,
pricing, team size, dates. If the material says "planned" or "TODO", the slide says "planned".

## 3. Finding the spine

Write one sentence: **"[Project] [does what] for [whom] by [the key idea], which matters because [stakes]."**
Then the shortest version a person would repeat ("Stop prompting the agent. Design the loop that does.").
That line becomes the closing CTA; the key idea becomes the definition slide.

Find *the most compelling aspect*. Look for, in order:
1. A reframe: the project changes who/what does the work (the reference's "you are the loop").
2. A mechanism: a clever architecture choice (separate checker agent, state file, worker queue).
3. A visible artefact: a screenshot that explains itself.
4. A constraint honoured: privacy, cost, latency, offline.
Lead with one, support with the others.

## 4. Choosing an arc

Pick the arc that fits the material and audience; adapt beats freely.

**Explainer** (concept-heavy, the reference): Cover → Status quo pain → Reframe → Definition → Anatomy →
Walkthrough → Limits → Where to start → Close.

**Project case study** (most repos): Cover → Problem (the scene) → Who it's for / why now → The idea
(one sentence, big) → How it works (architecture) → It in action (screenshot showcase) → Key features
(cards, max 6) → Under the hood (stack / data flow / code) → Results or status (only verified;
otherwise "What's built / what's next") → Limits & decisions → Close.

**Product pitch** (non-technical audience): Cover → Pain (quantified only if verified) → Insight →
Product (screens) → How it works (3 steps) → Proof (verified only) → Roadmap → Ask → Close.

**Engineering review**: Cover → Goal & constraints → Architecture → Data flow → Key decisions & trade-offs
(compare) → Failure modes & limits (table) → Status (timeline, only if the material has dates; otherwise
drop it) → Open questions → Close. Open questions: `cards` with the question as title and *why it blocks*
as text when there are 2-4, `steps` when they must be settled in order, `statement` when there is one.
Gaps you found (unspecified links, missing numbers) belong here or in the final message, not invented.

## 5. Deciding slide count

Count *ideas*, not material. Roughly:
- short description only: 6-8 slides
- one repo, README + code: 9-12
- repo + screenshots + docs: 10-14
- never more than ~16 for a case study; split into appendix if needed.

Each slide must change what the audience knows. If two slides could swap without loss, merge them.

## 6. Writing each slide

For every slide decide, in this order:
1. **Claim** (headline): what is true, in ≤ 8 words, ending with a full stop. Not a topic label.
   Bad: "Architecture". Good: "Three workers and one source of truth."
2. **Evidence**: the figure or the 2-4 sentence body that proves the claim.
3. **Takeaway** (kicker): the quotable line, often a twist on the headline.
4. **Section name** for the pill: 1-3 evocative words ("Still typing", "Under the hood").
5. **Facts cited**.

Voice: plain, concrete, present tense, second person where natural. No marketing filler ("seamless",
"leverage", "revolutionary", "cutting-edge", "robust", "powerful"). Prefer the specific noun
("Slack digest at 9:00") to the abstract ("notifications").

## 7. Deciding what becomes a visual

| The content is... | Show it as | Layout / figure |
|---|---|---|
| Things connected to things | node-edge diagram | `split` or `full` + `diagram` |
| A repeating cycle with an exit condition | ring + centre | `split` + `cycle` |
| An ordered sequence of 4-10 steps | snake process | `full` + `process` |
| A conversation / interaction | transcript (captioned "illustrative" unless real) | `split` + `chat` |
| Layers (UI → API → workers → data) | stack | `split` + `stack` |
| A real UI | framed screenshot with numbered callouts | `showcase`, or `split` + `image` |
| 3-6 parallel features | card grid | `cards` |
| Before vs after / option A vs B | two columns | `compare` |
| Dated milestones | timeline | `full` + `timeline` |
| Verified numbers | big stats | `metrics` |
| Rows × attributes | editorial table | `full` + `table` |
| Real series of numbers | native chart | `full` / `split` + `chart` |
| A key snippet / config | code panel | `split` + `code` |
| One big claim | type | `statement`, `triad`, `section` |
| A metaphor no figure covers | custom drawing | `custom` (see layouts.md) |

Text-to-visual target: content slides ≈ 35 % text, 65 % visual by area. Body text ≤ 60 words.

## 8. Words that signal confidence level

- verified → state plainly: "Runs every six hours." "Posts a digest to Slack."
- inferred → "designed for", "built to", "aimed at", "likely", "appears to".
- unavailable → don't put it on a slide. If its absence matters, say "Not yet measured" on a
  status slide, or list it in the final message.
- illustrative mock-ups → caption: "fig. 02: illustrative data".

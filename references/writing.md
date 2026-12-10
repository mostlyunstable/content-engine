# Writing standard

The references read as if an editor wrote them. Generated decks fail here more often than on
design, because fluent text passes a casual read. This file is the standard; `lint_copy.py`
enforces the mechanical half, and the independent review (review-brief.md) judges the rest.

## The job of each text element

| Element | Job | Test |
|---|---|---|
| Headline | a claim a stranger understands without the body | ≤ 9 words, ends with a full stop, contains a verb or a verdict |
| Body | the mechanism: how or why, in concrete nouns | could an engineer check it? Is every sentence load-bearing? |
| Card text | what the part DOES, 2-6 words | a verb phrase, not a noun pile |
| Edge label | the verb that crosses the arrow | 1-3 words: "starts", "verdict", "if approved" |
| Kicker | the line people repeat, OR a fact the slide implies | must add something the headline and body did not say |
| Annotation | the human reading of the figure | points at something that is actually drawn |

## Rules that come from real failures

1. **Counts must match the picture.** "Five parts" over six cards, or "eight hand-offs" for eight
   steps (that's seven), is the first thing a technical audience catches. Count the cards and
   arrows before you finalise the headline.
2. **Mechanisms must be right, not just plausible.** Ask who writes, who reads, and when. For
   example, a state file should record the checker's verdict, not the maker's own claim of done,
   or the memory stores claims instead of results. Draw the retry path if the slide argues there
   is one.
3. **Slides must not contradict each other.** If slide 7 says "a green check is still only a
   claim", the walkthrough cannot end with "only what the check refused" reaching a person.
4. **Say each idea once per slide.** If the headline says the state file remembers, the kicker
   must say something else (who writes to it, what happens without it).
5. **Vary the kickers.** A two-beat aphorism ("Delegate the typing. Keep the verdict.") is
   strong once or twice per deck; on every slide it becomes a tic. Other forms: a consequence
   ("A person enters at step eight, and still decides."), a rule ("The checker writes to memory.
   The maker never does."), or no kicker.
6. **Ration the "X, not Y" pattern.** Allow one per deck. Rewrite the rest as a plain statement.
7. **Write concrete nouns.** `cart_total()`, "the currency branch", "02:00, cron fires",
   "p95 under 300 ms" beat "the function", "an edge case", "on a schedule", "fast".
8. **Hedge inference, label illustration.** "A plausible nightly run", "fig. 01: an illustrative
   session", "built for". Never hedge a verified fact, and never state an inference flatly.
9. **Use English idiom precisely.** "Stops with you" means *you are accountable*; "stops" means
   it stops. Read each sentence once more for what it literally says.
10. **Set type properly.** Use curly quotes and apostrophes (the engine converts them), real
    multiplication signs, en dashes in ranges, no double spaces, and full stops on sentence
    headlines.

## Banned or rationed (lint_copy.py)

- Filler: leverage, seamless, robust, powerful, cutting-edge, game-changing, unlock, empower,
  streamline, harness, delve, elevate, supercharge, next-generation, state-of-the-art,
  best-in-class, innovative, transformative, synergy, holistic, landscape, journey, effortless,
  comprehensive, paradigm, ecosystem, solution(s), frictionless.
- Hype: significantly, dramatically, incredibly, extremely, very, really, truly, highly. Say what
  changed and by how much, or cut.
- Tics: "not just X but Y", "it's not X, it's Y", "Here's the thing", "In today's…",
  "plays a key role", "a wide range of", exclamation marks, em-dash pileups.

## Before and after (from the benchmark)

| Draft | Edited | Why |
|---|---|---|
| "Five parts. One of them remembers." over 6 cards | "Six parts. Only one remembers." | the count matches the diagram |
| maker → state: "records" | checker → state: "verdict" | memory stores results, not claims |
| "One night, eight hand-offs." | "One night, eight steps." + a drawn retry loop | fencepost error; the mechanism is made visible |
| "Morning inbox: only what the check refused" | "Morning review: open PRs and abandoned items" | consistent with "a green check is still only a claim" |
| "Close the tab and all of that stops with you." | "…and all of that stops." | the idiom said the wrong thing |
| column "What stays with you" | "Your countermeasure" | the cells were actions, not things that stay |
| kicker "Same model. A different owner of the next turn." | "Each layer wraps the one before; none of them goes away." | breaks the aphorism rhythm and adds a fact |

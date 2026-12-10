#!/usr/bin/env python3
"""Copy linter for deck specs: catches the habits that make slides read as machine-written.

  python3 lint_copy.py deck.json

Checks
  filler       vocabulary that signals generic marketing or AI prose (leverage, seamless, robust...)
  hype         intensifiers standing in for evidence (significantly, dramatically, incredibly...)
  headline     missing, too long (> 9 words), topic-label instead of a claim, no end punctuation
  repeat       duplicate headlines; kicker that just restates the headline
  sentence     sentences over 30 words in body text; bodies over 70 words
  tics         'not just X but Y', 'it's not X, it's Y', rhetorical 'Here's the thing', em-dash pileups, '!'
Exit 1 if any error. Warnings are judgement calls: read them, fix most.
"""
import json, re, sys

FILLER = r"""leverag\w* seamless\w* robust powerful cutting[-\s]edge game[-\s]chang\w* revolutioni[sz]\w* unlock\w* empower\w*
streamlin\w* harnessing harness(?:es|ed)?\s(?:the|its|your|our|this|these|their) delv\w* elevat\w* supercharg\w* next[-\s]generation state[-\s]of[-\s]the[-\s]art best[-\s]in[-\s]class
world[-\s]class innovative transformative synerg\w* holistic fast[-\s]paced ever[-\s]evolving landscape journey
effortless\w* magical delightful comprehensive paradigm empower\w* reimagin\w* unleash\w* solution(?:s)? ecosystem
mission[-\s]critical turnkey bleeding[-\s]edge disrupt\w* frictionless""".split()
HYPE = r"significantly dramatically incredibly massively hugely extremely truly really very highly super".split()
PHRASES = [
    (r"\bin today'?s\b", "opener cliché"), (r"\bit'?s worth noting\b", "throat-clearing"),
    (r"\bin conclusion\b", "essay tic"), (r"\b(moreover|furthermore|additionally)\b", "essay connective"),
    (r"\bnot (just|only)\b[^.]{1,60}\b(but|it'?s)\b", "'not just X but Y' construction"),
    (r"\bit'?s not\b[^.]{1,40}[,;—-]\s*it'?s\b", "'it's not X, it's Y' construction"),
    (r"\bhere'?s the (thing|kicker|catch)\b", "rhetorical setup"),
    (r"\w+,\s+not\s+(just\s+)?\w+", "'X, not Y' contrast (fine once per deck, a tic if repeated)"), (r"\blet'?s dive\b", "AI tic"),
    (r"\bat the end of the day\b", "cliché"), (r"\bplays a (crucial|key|vital) role\b", "vague importance claim"),
    (r"\b(crucial|vital|essential|key) (role|part|component)\b", "vague importance claim"),
    (r"\bdesigned to help\b", "vague purpose"), (r"\ba (wide|broad) range of\b", "vague breadth"),
]
TEXT_KEYS = ("title", "subtitle", "body", "kicker", "annotation", "cta", "tag", "quote", "text", "note", "sub",
             "word", "label", "caption")


def strings(o, key=None, path=""):
    if isinstance(o, str):
        if key in TEXT_KEYS or key is None:
            yield path, key, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k not in ("notes", "facts", "path", "script", "layout", "type", "id", "from", "to", "via", "icon"):
                yield from strings(v, k, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from strings(v, key, f"{path}[{i}]")


def words(s):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", s)


def main():
    spec = json.load(open(sys.argv[1]))
    errs, warns = [], []
    heads = {}
    for i, s in enumerate(spec["slides"], 1):
        lay = s.get("layout")
        for path, key, text in strings(s):
            low = text.lower()
            for f in FILLER:
                if re.search(rf"\b{f}\b", low):
                    errs.append((i, "filler", f"'{re.search(rf'\b{f}\b', low).group(0)}' in {key}: \"{text[:70]}\""))
            for h in HYPE:
                if re.search(rf"\b{h}\b", low):
                    warns.append((i, "hype", f"'{h}' in {key}: say what changed, by how much, or cut"))
            for pat, why in PHRASES:
                if re.search(pat, low):
                    warns.append((i, "tics", f"{why} in {key}: \"{text[:70]}\""))
            if "!" in text:
                warns.append((i, "tics", f"exclamation mark in {key}"))
            if text.count("—") + text.count(" - ") > 1:
                warns.append((i, "tics", f"em-dash pileup in {key}"))
        t = s.get("title")
        if lay not in ("cover", "closing", "triad", "quote") and lay:
            if not t:
                errs.append((i, "headline", "no headline: every content slide states a claim"))
            else:
                flat = t.replace("\n", " ").strip()
                n = len(words(flat))
                if n > 9:
                    warns.append((i, "headline", f"{n} words: claims land in 9 or fewer ('{flat[:60]}')"))
                if n <= 2 and not flat.endswith("."):
                    errs.append((i, "headline", f"'{flat}' is a topic label, not a claim"))
                if not re.search(r"[.?]$|[.?][”\"]$", flat):
                    warns.append((i, "headline", f"'{flat[:50]}' has no end punctuation; sentence headlines end with a full stop"))
                key = flat.lower().rstrip(".")
                if key in heads:
                    errs.append((i, "repeat", f"same headline as slide {heads[key]}"))
                heads[key] = i
                k = s.get("kicker")
                if k:
                    hw, kw = set(w.lower() for w in words(flat) if len(w) > 3), set(w.lower() for w in words(k) if len(w) > 3)
                    if hw and len(hw & kw) / len(hw) > 0.6:
                        warns.append((i, "repeat", "kicker restates the headline; make it the line people repeat"))
        b = s.get("body") or ""
        if b:
            nb = len(words(b))
            if nb > 70:
                warns.append((i, "sentence", f"body is {nb} words; aim for 60 or fewer"))
            for sent in re.split(r"(?<=[.?!])\s+", b):
                if len(words(sent)) > 30:
                    warns.append((i, "sentence", f"{len(words(sent))}-word sentence: \"{sent[:60]}...\""))
    kick = [s.get("kicker", "") for s in spec["slides"] if s.get("kicker")]
    two_beat = [k for k in kick if re.fullmatch(r"[^.]{2,40}\.\s+[^.]{2,40}\.", k.strip())]
    if len(kick) >= 4 and len(two_beat) / len(kick) > 0.4:
        warns.append((0, "rhythm", f"{len(two_beat)}/{len(kick)} kickers are two-beat aphorisms ('X. Y.'): vary them; "
                                   "a kicker can state a fact the slide implies, or be left out"))
    tic = sum(1 for _, k, m in warns if k == "tics" and "not Y" in m)
    print(f"copy lint: {len(errs)} errors, {len(warns)} warnings")
    for s, k, m in errs:
        print(f"  ! slide {s} · {k}: {m}")
    for s, k, m in warns:
        print(f"  ~ slide {s} · {k}: {m}")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()

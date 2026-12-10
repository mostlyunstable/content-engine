# Layouts, figures and the deck spec

The deck spec is JSON: `meta` + `slides[]`. Each slide picks a **layout** (composition) and, where
the layout has one, a **figure** (the visual). Choose the layout for what the slide must say.

## Contents
1. Spec skeleton
2. Fields every slide can have
3. Layouts (13 + custom)
4. Figures (10)
5. Composition rules
6. Writing a custom slide

---

## 1. Spec skeleton

```json
{
  "meta": {"title": "Rivalry", "org": "Rivalry Labs", "byline": "Case study\nby A. Builder",
           "link": "github.com/acme/rivalry", "theme": "swiss-minimal"},
  "theme_overrides": {"colors": {"accent": "0A7CFF"}},
  "slides": [ {"layout": "cover", "title": "Rivalry", "subtitle": "..."} ]
}
```
Image and script paths are relative to the spec file. Text: `\n` forces a line break (use it in
display headlines to break on meaning).

## 2. Fields every slide can have

| field | purpose |
|---|---|
| `layout` | required, see §3 |
| `title` | the claim. Display headline |
| `highlight` | exact substring of `title` to emphasise (theme decides how: marker block, colour, italic, ellipse). May span a `\n` break; if it isn't found, build and qa warn |
| `section` | pill text; numbered automatically by chapter ("03 // UNDER THE HOOD"). The count is chapters, not pages, as in the references (pill 01 sits on page 02) |
| `kicker` | one-line takeaway, bottom-right, hand voice |
| `body` | 1-4 sentences |
| `notes` | speaker notes |
| `facts` | ids from facts.json (appended to notes as sources; checked by qa.py) |

## 3. Layouts

| layout | use for | specific fields |
|---|---|---|
| `cover` | opening | `title` (`\n` between lines), `highlight` (default first word; `null` for none), `tag` ("an explainer"), `subtitle`, `scale` (>1 to set a short title larger than the system's hero size). Uses `meta.org`/`byline` |
| `closing` | last slide | `title` (default "Thank\nyou."), `highlight`, `cta` (thesis as imperative), `link` |
| `statement` | one huge claim; turning points | `title`, `body` (lead), `width` |
| `section` | chapter divider in long decks | `number` ("02"), `title`, `body` |
| `triad` | 2-4 stacked words that build to a point, with margin notes | `items: [{word, note, sub}]`, `highlight_index`, `body` |
| `split` | claim + evidence side by side. The workhorse | `figure`, `figure_region: [x, y, w, h]` (defaults per figure type, measured from the references), `text_width`, `body_top`, `body_width`, `mirror`, `annotation` (hand note with an arrow into the figure; it must point at something drawn), `contrast: [{tag, text, strike, emphasis}]` |
| `full` | headline top-left, intro top-right, wide figure below | `figure`, `title_width`, `figure_top`, `figure_bottom` |
| `steps` | big imperative + short ordered list with rules | `items: ["..."]` or `[{title, text}]`, `body` |
| `metrics` | verified numbers, 2-4 | `stats: [{value, label, note, emphasis}]`, `body`. Values share one size: keep them short ("400", "~40") and put units in `label` |
| `compare` | before/after, A vs B | `columns: [{label, title, points: [], emphasis}]` (right column = answer), `body` (intro top-right), `figure_top` |
| `cards` | 3-6 parallel features/principles | `items: [{label, title, text, number, emphasis}]`, `body` |
| `showcase` | a real screenshot with numbered callouts explained beside it | `figure: {path, frame, url, focus, mode, callouts: [{x, y, title, text}]}` (x/y = 0..1 position on the image), `mirror`, `body` |
| `quote` | a verified quote from a user/doc | `quote`, `attribution`, `highlight` |
| `custom` | bespoke visual / metaphor | `script` (python file), any fields your script reads |

Cover/closing have no page chrome. Everything else gets page counter, optional pill and kicker.

## 4. Figures

All figure types work in `split`, and the wide ones in `full`.

**diagram**: architecture / flow on a cell grid. The engine does geometry, routing, label clearance, card sizing.
```json
{"type": "diagram", "cols": 4, "rows": 3, "col_widths": [1.0, 0.8, 0.8, 1.0], "node_h": 140,
 "nodes": [{"id": "api", "label": "API", "icon": "server", "text": "FastAPI, /v1/scan", "col": 1, "row": 1, "colspan": 2, "emphasis": false}],
 "groups": [{"id": "workers", "label": "Worker pool · Celery", "icon": "queue", "members": ["a", "b"]}],
 "edges": [{"from": "api", "to": "workers", "label": "enqueues"},
           {"from": "db", "to": "api", "label": "next run reads it", "via": "top"}]}
```
Edges: `"uncertain": true` draws a faint dotted link labelled with "?" for a connection the material
implies but doesn't specify (say so in notes too). Auto side selection (same row → horizontal, same column → vertical, else elbow); `via`:
`top|bottom|left|right` routes a feedback edge around everything; `from_side`/`to_side` force ports;
`elbow: "vh"` flips elbow order. Edges may target a group id. Keep ≤ 8 nodes; labels are verbs.
Icons (architecture diagrams only, as in the references): `clock book pencil check file plug branch
database chat user bolt search lock queue server terminal cloud calendar mail link eye shield chart
refresh inbox flag alert play target stop` (+ aliases schedule, skills, maker, checker, state,
connectors, worktree). Pick the one that names the part's job, or none. Leave cycle and process
cards without icons. Two edges in opposite directions between the same cards get their labels on
opposite sides automatically. `via: "bottom"` lanes are labelled under the lane, and the layout
reserves room above the kicker.
Prefer `via: "top"`/`"bottom"` for feedback loops; `left`/`right` lanes squeeze against the slide edge
in `split` layouts (labels are clamped to the safe area, but the result is cramped).

**cycle**: `{"type": "cycle", "nodes": [{label, text}] (3-6), "center": {label, text}}`. Four nodes draw
as the reference's ring with elbow arrows; other counts go on an ellipse.

**process**: `{"type": "process", "steps": [{label, text, emphasis}], "per_row": 4, "loops": [[6, 5, "rejects, within budget"]]}`.
Snakes back on row 2. `loops` draws retry arcs under the cards (from step, to step, label): use them
whenever the process has a feedback path, or the slide quietly misstates the mechanism.

**chat**: `{"type": "chat", "title": "...", "caption": "fig. 01: illustrative", "messages": [{"who": "you"|"agent"|..., "label": "...", "text": "..."}]}`

**image**: `{"type": "image", "path": "shots/home.png", "frame": "browser|window|phone|plain|bleed", "url": "app.example.com", "mode": "cover|fit", "focus": [0.5, 0.0], "caption": "...", "callouts": [...]}`.
`cover` crops to fill (focus picks what to keep: [x, y] 0..1); use `fit` to never crop. Phone frame for tall screenshots.

**code**: `{"type": "code", "title": "collect.yml", "code": "..."}`. ≤ 14 lines. Comments are dimmed.

**chart**: drawn from shapes in the system's colours (bars, values on the marks, no gridline clutter), editable as shapes. `{"type": "chart", "categories": [...], "series": [{"name": "...", "values": [...]}], "format": "{:.0f}%"}`. Only real data.

**table**: `{"type": "table", "columns": [...], "rows": [[...]], "widths": [0.2, 0.4, 0.4], "hand_col": 2}`. ≤ 6 rows. First column is set as labels.

**stack**: `{"type": "stack", "layers": [{label, text, items: ["chip", ...], emphasis}]}`. Top = user-facing.

**timeline**: `{"type": "timeline", "events": [{when, title, text, emphasis}]}`. 3-6 events, alternating above/below.

## 5. Composition rules

- Never the same `layout+figure` on consecutive slides; no composition on > 40 % of content slides.
- Alternate type-led and figure-led beats. Max two type-only slides in a row.
- Use `mirror: true` on a second `split` to flip the axis.
- `split` text column holds ≤ 60 words of body. More text → it is two slides.
- Diagrams ≤ 8 nodes; processes ≤ 10 steps; cards ≤ 6; table rows ≤ 6; stats ≤ 4.
- Exactly one `emphasis` per figure: the node/step/card the slide is about.
- `highlight` exactly one word or short phrase per headline, and not on every slide (roughly half).

## 6. Writing a custom slide

When no layout expresses the idea (a metaphor, an illustration), write `work/slides/funnel.py`:

```python
def draw(cv, s, deck):
    C, S = cv.C, cv.S                                     # theme colours / type scale
    cv.headline(96, 150, 700, 400, s["title"], role="h2", highlight=s.get("highlight"))
    for i, label in enumerate(s["stages"]):               # a funnel from stacked, narrowing bars
        w = 900 - i * 160
        cv.rect(1824 - 900 + i * 80, 200 + i * 150, w, 110, fill=C["accent"] if i == len(s["stages"]) - 1 else C["paper"],
                line=C["ink"], lw=3)
        cv.text(1824 - 900 + i * 80 + 30, 236 + i * 150, w - 60, 40, label, "strong", color=C["paper_text"])
```
and use `{"layout": "custom", "script": "slides/funnel.py", "title": "...", "stages": [...]}`.
Primitives: `rect, oval, polyline, text, headline, card, connector, hand_arrow, scribble_ellipse, image,
pill, measure, width_of`. Use theme tokens only (no hard-coded colours or fonts) so the slide re-themes.
The QA still applies (fonts, overflow, bounds, overlap).

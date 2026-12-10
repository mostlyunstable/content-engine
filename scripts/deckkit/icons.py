"""Small line icons drawn from primitives (native shapes in PPTX, vectors in PDF).

The references put a 16-20 px line glyph before card labels (book = skills, clock = schedule,
pencil = maker, check = checker, file = state, plug = connectors, branch = worktree). These are
labels' companions, never decoration: pick the one that names the component's job, or none.
Signature: fn(cv, x, y, s, color, lw) draws inside the s x s box at (x, y).
"""
import math


def _arc(cx, cy, r, a0, a1, n=18):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def clock(cv, x, y, s, c, lw):
    cv.oval(x + lw / 2, y + lw / 2, s - lw, s - lw, line=c, lw=lw)
    cx, cy = x + s / 2, y + s / 2
    cv.path([(cx, cy - s * 0.28), (cx, cy), (cx + s * 0.22, cy + s * 0.12)], c, lw)


def book(cv, x, y, s, c, lw):
    cv.path([(x + s / 2, y + s * 0.18), (x + s * 0.08, y + s * 0.12), (x + s * 0.08, y + s * 0.86), (x + s / 2, y + s * 0.92),
             (x + s * 0.92, y + s * 0.86), (x + s * 0.92, y + s * 0.12), (x + s / 2, y + s * 0.18), (x + s / 2, y + s * 0.92)], c, lw)


def pencil(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.12, y + s * 0.88), (x + s * 0.18, y + s * 0.64), (x + s * 0.7, y + s * 0.12), (x + s * 0.88, y + s * 0.3),
             (x + s * 0.36, y + s * 0.82), (x + s * 0.12, y + s * 0.88)], c, lw, closed=True)
    cv.path([(x + s * 0.58, y + s * 0.24), (x + s * 0.76, y + s * 0.42)], c, lw)


def check(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.1, y + s * 0.52), (x + s * 0.38, y + s * 0.8), (x + s * 0.92, y + s * 0.2)], c, lw * 1.1)


def file(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.2, y + s * 0.06), (x + s * 0.6, y + s * 0.06), (x + s * 0.84, y + s * 0.3), (x + s * 0.84, y + s * 0.94),
             (x + s * 0.2, y + s * 0.94)], c, lw, closed=True)
    for k in (0.5, 0.68):
        cv.path([(x + s * 0.34, y + s * k), (x + s * 0.7, y + s * k)], c, lw * 0.9)


def plug(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.36, y + s * 0.06), (x + s * 0.36, y + s * 0.3)], c, lw)
    cv.path([(x + s * 0.64, y + s * 0.06), (x + s * 0.64, y + s * 0.3)], c, lw)
    cv.path([(x + s * 0.18, y + s * 0.3), (x + s * 0.82, y + s * 0.3), (x + s * 0.82, y + s * 0.5)] + _arc(x + s / 2, y + s * 0.5, s * 0.32, 0, 180)[1:]
            + [(x + s * 0.18, y + s * 0.3)], c, lw)
    cv.path([(x + s / 2, y + s * 0.82), (x + s / 2, y + s * 0.98)], c, lw)


def branch(cv, x, y, s, c, lw):
    r = s * 0.13
    for (px, py) in ((0.28, 0.16), (0.28, 0.84), (0.74, 0.3)):
        cv.oval(x + s * px - r, y + s * py - r, 2 * r, 2 * r, line=c, lw=lw)
    cv.path([(x + s * 0.28, y + s * 0.29), (x + s * 0.28, y + s * 0.71)], c, lw)
    cv.path([(x + s * 0.74, y + s * 0.43), (x + s * 0.74, y + s * 0.52), (x + s * 0.52, y + s * 0.66), (x + s * 0.34, y + s * 0.74)], c, lw)


def database(cv, x, y, s, c, lw):
    cv.oval(x + s * 0.12, y + s * 0.06, s * 0.76, s * 0.26, line=c, lw=lw)
    for yy in (0.48, 0.8):
        pts = [(x + s * 0.12 + s * 0.76 * k / 16, y + s * yy + s * 0.13 * math.sin(math.pi * k / 16)) for k in range(17)]
        cv.path(pts, c, lw)
    cv.path([(x + s * 0.12, y + s * 0.19), (x + s * 0.12, y + s * 0.8)], c, lw)
    cv.path([(x + s * 0.88, y + s * 0.19), (x + s * 0.88, y + s * 0.8)], c, lw)


def chat(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.08, y + s * 0.12), (x + s * 0.92, y + s * 0.12), (x + s * 0.92, y + s * 0.7), (x + s * 0.46, y + s * 0.7),
             (x + s * 0.24, y + s * 0.9), (x + s * 0.26, y + s * 0.7), (x + s * 0.08, y + s * 0.7)], c, lw, closed=True)


def user(cv, x, y, s, c, lw):
    cv.oval(x + s * 0.32, y + s * 0.06, s * 0.36, s * 0.36, line=c, lw=lw)
    cv.path(_arc(x + s / 2, y + s * 0.98, s * 0.4, 180, 360), c, lw)


def bolt(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.58, y + s * 0.04), (x + s * 0.2, y + s * 0.56), (x + s * 0.5, y + s * 0.56), (x + s * 0.4, y + s * 0.96),
             (x + s * 0.8, y + s * 0.42), (x + s * 0.5, y + s * 0.42)], c, lw, closed=True)


def search(cv, x, y, s, c, lw):
    cv.oval(x + s * 0.08, y + s * 0.08, s * 0.58, s * 0.58, line=c, lw=lw)
    cv.path([(x + s * 0.58, y + s * 0.58), (x + s * 0.92, y + s * 0.92)], c, lw * 1.1)


def lock(cv, x, y, s, c, lw):
    cv.rect(x + s * 0.16, y + s * 0.44, s * 0.68, s * 0.5, line=c, lw=lw)
    cv.path(_arc(x + s / 2, y + s * 0.44, s * 0.22, 180, 360), c, lw)


def queue(cv, x, y, s, c, lw):
    for k in range(3):
        cv.rect(x + s * 0.1, y + s * (0.1 + k * 0.3), s * 0.8, s * 0.2, line=c, lw=lw)


def server(cv, x, y, s, c, lw):
    for k in range(2):
        cv.rect(x + s * 0.08, y + s * (0.12 + k * 0.42), s * 0.84, s * 0.32, line=c, lw=lw)
        cv.oval(x + s * 0.2, y + s * (0.24 + k * 0.42), s * 0.08, s * 0.08, fill=c)


def terminal(cv, x, y, s, c, lw):
    cv.rect(x + s * 0.06, y + s * 0.14, s * 0.88, s * 0.72, line=c, lw=lw)
    cv.path([(x + s * 0.22, y + s * 0.36), (x + s * 0.38, y + s * 0.5), (x + s * 0.22, y + s * 0.64)], c, lw)
    cv.path([(x + s * 0.46, y + s * 0.66), (x + s * 0.7, y + s * 0.66)], c, lw)


def cloud(cv, x, y, s, c, lw):
    pts = _arc(x + s * 0.3, y + s * 0.6, s * 0.2, 90, 270, 10) + _arc(x + s * 0.52, y + s * 0.42, s * 0.24, 190, 340, 12) \
        + _arc(x + s * 0.74, y + s * 0.62, s * 0.18, 270, 450, 10)
    cv.path(pts + [pts[0]], c, lw)


def calendar(cv, x, y, s, c, lw):
    cv.rect(x + s * 0.08, y + s * 0.16, s * 0.84, s * 0.76, line=c, lw=lw)
    cv.path([(x + s * 0.08, y + s * 0.4), (x + s * 0.92, y + s * 0.4)], c, lw)
    for px in (0.3, 0.7):
        cv.path([(x + s * px, y + s * 0.04), (x + s * px, y + s * 0.26)], c, lw)


def mail(cv, x, y, s, c, lw):
    cv.rect(x + s * 0.06, y + s * 0.2, s * 0.88, s * 0.62, line=c, lw=lw)
    cv.path([(x + s * 0.06, y + s * 0.22), (x + s / 2, y + s * 0.56), (x + s * 0.94, y + s * 0.22)], c, lw)


def link(cv, x, y, s, c, lw):
    for (ox, oy) in ((0.06, 0.38), (0.46, 0.38)):
        cv.rect(x + s * ox, y + s * oy, s * 0.48, s * 0.26, line=c, lw=lw, radius=s * 0.13)


def eye(cv, x, y, s, c, lw):
    cv.path(_arc(x + s / 2, y + s * 0.95, s * 0.62, 225, 315) + _arc(x + s / 2, y + s * 0.05, s * 0.62, 45, 135), c, lw)
    cv.oval(x + s * 0.38, y + s * 0.38, s * 0.24, s * 0.24, line=c, lw=lw)


def shield(cv, x, y, s, c, lw):
    cv.path([(x + s / 2, y + s * 0.04), (x + s * 0.88, y + s * 0.18), (x + s * 0.84, y + s * 0.56), (x + s / 2, y + s * 0.96),
             (x + s * 0.16, y + s * 0.56), (x + s * 0.12, y + s * 0.18)], c, lw, closed=True)


def chart(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.08, y + s * 0.08), (x + s * 0.08, y + s * 0.92), (x + s * 0.92, y + s * 0.92)], c, lw)
    for k, hh in enumerate((0.3, 0.55, 0.42)):
        cv.path([(x + s * (0.3 + k * 0.22), y + s * 0.82), (x + s * (0.3 + k * 0.22), y + s * (0.82 - hh))], c, lw * 1.3)


def refresh(cv, x, y, s, c, lw):
    pts = _arc(x + s / 2, y + s / 2, s * 0.36, 200, 520, 30)
    cv.path(pts, c, lw)
    t = pts[-1]
    cv.path([(t[0] - s * 0.2, t[1] - s * 0.02), t, (t[0] + s * 0.02, t[1] + s * 0.2)], c, lw)


def inbox(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.06, y + s * 0.5), (x + s * 0.22, y + s * 0.12), (x + s * 0.78, y + s * 0.12), (x + s * 0.94, y + s * 0.5),
             (x + s * 0.94, y + s * 0.9), (x + s * 0.06, y + s * 0.9), (x + s * 0.06, y + s * 0.5), (x + s * 0.34, y + s * 0.5),
             (x + s * 0.4, y + s * 0.64), (x + s * 0.6, y + s * 0.64), (x + s * 0.66, y + s * 0.5), (x + s * 0.94, y + s * 0.5)], c, lw)


def flag(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.16, y + s * 0.96), (x + s * 0.16, y + s * 0.06)], c, lw)
    cv.path([(x + s * 0.16, y + s * 0.1), (x + s * 0.86, y + s * 0.1), (x + s * 0.7, y + s * 0.32), (x + s * 0.86, y + s * 0.54),
             (x + s * 0.16, y + s * 0.54)], c, lw)


def alert(cv, x, y, s, c, lw):
    cv.path([(x + s / 2, y + s * 0.06), (x + s * 0.96, y + s * 0.9), (x + s * 0.04, y + s * 0.9)], c, lw, closed=True)
    cv.path([(x + s / 2, y + s * 0.36), (x + s / 2, y + s * 0.62)], c, lw)
    cv.oval(x + s * 0.46, y + s * 0.72, s * 0.08, s * 0.08, fill=c)


def play(cv, x, y, s, c, lw):
    cv.path([(x + s * 0.2, y + s * 0.08), (x + s * 0.88, y + s / 2), (x + s * 0.2, y + s * 0.92)], c, lw, closed=True)


def target(cv, x, y, s, c, lw):
    for r in (0.44, 0.26):
        cv.oval(x + s * (0.5 - r), y + s * (0.5 - r), s * 2 * r, s * 2 * r, line=c, lw=lw)
    cv.oval(x + s * 0.44, y + s * 0.44, s * 0.12, s * 0.12, fill=c)


def stop(cv, x, y, s, c, lw):
    k = s * 0.29
    pts = [(x + s / 2 + s * 0.46 * math.cos(math.radians(22.5 + 45 * i)), y + s / 2 + s * 0.46 * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]
    cv.path(pts, c, lw, closed=True)
    cv.path([(x + s * 0.32, y + s / 2), (x + s * 0.68, y + s / 2)], c, lw)


ICONS = {f.__name__: f for f in (clock, book, pencil, check, file, plug, branch, database, chat, user, bolt, search, lock,
                                  queue, server, terminal, cloud, calendar, mail, link, eye, shield, chart, refresh, inbox,
                                  flag, alert, play, target, stop)}
ALIASES = {"schedule": "clock", "skills": "book", "maker": "pencil", "checker": "check", "state": "file", "doc": "file",
           "connectors": "plug", "worktree": "branch", "git": "branch", "db": "database", "message": "chat", "person": "user",
           "event": "bolt", "trigger": "bolt", "loop": "refresh", "goal": "target", "metric": "chart"}
for a, b in ALIASES.items():
    ICONS[a] = ICONS[b]

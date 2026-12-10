# Project inventory

Facts below are observations with their source file. Cite them in facts.json.

## rivalry (sample repo)

- manifest `pyproject.toml`: name=rivalry, description=Competitor intelligence that reads the web so your team doesn't have to.
- manifest `dashboard/package.json`: name=rivalry-dashboard
- languages: Python (14 files, 297 lines)
- tech/ai: Anthropic API (`pyproject.toml`)
- tech/backend: FastAPI (`pyproject.toml`), Pydantic (`pyproject.toml`)
- tech/data: Redis (`pyproject.toml`), SQLAlchemy (`pyproject.toml`), PostgreSQL (`pyproject.toml`)
- tech/frontend: Next.js (`dashboard/package.json`), React (`dashboard/package.json`), Tailwind CSS (`dashboard/package.json`)
- tech/integration: Slack (`pyproject.toml`)
- tech/jobs: Celery (`pyproject.toml`)
- tech/net: httpx (`pyproject.toml`)
- tech/scraping: Playwright (`pyproject.toml`), BeautifulSoup (`pyproject.toml`), feedparser (`pyproject.toml`)
- tech/testing: pytest (`pyproject.toml`)
- compose services: api, worker, beat, dashboard, db, redis (`docker-compose.yml`)
- schedules: `crontab(minute=0, hour="*/6")` in `src/rivalry/tasks.py`, `crontab(minute=0, hour=9, day_of_week="1-5")` in `src/rivalry/tasks.py`, `0 */6 * * *` in `src/rivalry/tasks.py`
- routes (4): GET /competitors, GET /signals, GET /battlecards/{competitor_id}, POST /competitors
- env keys (integration hints, names only): ANTHROPIC_API_KEY, SLACK_BOT_TOKEN, SLACK_CHANNEL, DATABASE_URL, REDIS_URL
- CI workflows: `.github/workflows/ci.yml`
- test files: 2 · TODO/FIXME: 2
- git: 4 commits, 2026-08-03 → 2026-12-08, 1 contributors
- images (candidate screenshots): `docs/screenshots/slack-digest.png` 760x940, `docs/screenshots/dashboard.png` 1600x1000
- docs: `docs/notes.md`, `docs/architecture.md`

### Tree (depth ≤ 2)
```
.env.example
.github/workflows/ci.yml
README.md
dashboard/package.json
docker-compose.yml
docs/architecture.md
docs/notes.md
docs/screenshots/dashboard.png
docs/screenshots/slack-digest.png
pyproject.toml
src/rivalry/analyst.py
src/rivalry/api.py
src/rivalry/config.py
src/rivalry/differ.py
src/rivalry/digest.py
src/rivalry/models.py
src/rivalry/tasks.py
tests/test_differ.py
tests/test_digest.py
```

### README.md

# Rivalry

**Competitor intelligence that reads the web so your team doesn't have to.**

Rivalry watches the public surfaces of the companies you compete with (pricing pages, changelogs,
job boards and news) and turns raw changes into short, sourced briefs. Every morning it tells your
product-marketing and sales teams *what changed, why it matters, and what to do about it*, and keeps
a living battlecard for each competitor up to date.

## What it does

- **Watches four sources per competitor**: pricing pages (rendered with Playwright), product changelogs
  (RSS or HTML), job postings, and news mentions.
- **Diffs snapshots, not pages**: each run stores a normalised snapshot and only meaningful changes
  (prices, plan names, features, role counts) become *signals*; cosmetic edits are dropped.
- **Explains the change**: Claude classifies each signal (pricing, product, hiring, positioning) and writes
  a two-sentence "so what" with a link to the exact source.
- **Keeps battlecards current**: signals are merged into a per-competitor battlecard (strengths, weaknesses,
  recent moves, talk track) with a full revision history.
- **Delivers where you work**: a daily Slack digest to `#competitive`, plus a dashboard to browse signals.

## How it works

```
beat (schedule) -> collectors -> snapshots (Postgres) -> differ -> signals
                                                                -> analyst (Claude) -> battlecards
                                                                -> digest -> Slack
api (FastAPI) + dashboard read from Postgres
```

Collection runs every 6 hours; the Slack digest goes out at 09:00 on weekdays. See `docs/architecture.md`.

## Stack

Python 3.12 · FastAPI · Celery + Redis · PostgreSQL (SQLAlchemy) · Playwright · Anthropic API · Slack SDK ·
Next.js dashboard.

## Run it

```bash
cp .env.example .env      # add ANTHROPIC_API_KEY, SLACK_BOT_TOKEN
docker compose up
open http://localhost:3000
```

## Status

Early. Collectors for pricing and changelogs are stable; job-board collection supports Greenhouse and Lever only.
News collection is experimental. Battlecard export to Notion is planned, not built.


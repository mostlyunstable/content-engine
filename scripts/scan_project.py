#!/usr/bin/env python3
"""Inventory a project (folder, repo URL, or loose files) so the story is built from evidence.

  python3 scan_project.py <path-or-git-url> [more paths...] -o work/inventory

Writes inventory.json + inventory.md. Every finding carries the file it came from, so it can be
cited in facts.json. Nothing here guesses: it reports what exists. Interpretation is the agent's
job, recorded separately and labelled 'inferred'.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from collections import Counter

SKIP = {".git", "node_modules", "venv", ".venv", "env", "dist", "build", ".next", "__pycache__", ".tox",
        "target", "vendor", ".idea", ".vscode", "coverage", ".pytest_cache", ".mypy_cache", "out"}
LANG = {".py": "Python", ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
        ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
        ".cs": "C#", ".php": "PHP", ".cpp": "C++", ".c": "C", ".sql": "SQL", ".vue": "Vue", ".svelte": "Svelte",
        ".dart": "Dart", ".scala": "Scala", ".ex": "Elixir", ".sh": "Shell"}
IMG = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
DOC = {".md", ".mdx", ".rst", ".txt", ".pdf", ".docx"}
# dependency name fragment -> (category, label)
TECH = {
    "openai": ("ai", "OpenAI API"), "anthropic": ("ai", "Anthropic API"), "langchain": ("ai", "LangChain"),
    "llama": ("ai", "LlamaIndex/Llama"), "transformers": ("ai", "Hugging Face Transformers"),
    "sentence-transformers": ("ai", "Sentence Transformers"), "pinecone": ("data", "Pinecone"),
    "chromadb": ("data", "Chroma"), "qdrant": ("data", "Qdrant"), "weaviate": ("data", "Weaviate"),
    "pgvector": ("data", "pgvector"), "fastapi": ("backend", "FastAPI"), "flask": ("backend", "Flask"),
    "django": ("backend", "Django"), "express": ("backend", "Express"), "nestjs": ("backend", "NestJS"),
    "next": ("frontend", "Next.js"), "react": ("frontend", "React"), "vue": ("frontend", "Vue"),
    "svelte": ("frontend", "Svelte"), "tailwindcss": ("frontend", "Tailwind CSS"), "streamlit": ("frontend", "Streamlit"),
    "celery": ("jobs", "Celery"), "rq": ("jobs", "RQ"), "apscheduler": ("jobs", "APScheduler"), "bullmq": ("jobs", "BullMQ"),
    "temporal": ("jobs", "Temporal"), "airflow": ("jobs", "Airflow"), "prefect": ("jobs", "Prefect"),
    "redis": ("data", "Redis"), "psycopg": ("data", "PostgreSQL"), "sqlalchemy": ("data", "SQLAlchemy"),
    "prisma": ("data", "Prisma"), "mongoose": ("data", "MongoDB"), "pymongo": ("data", "MongoDB"),
    "supabase": ("data", "Supabase"), "duckdb": ("data", "DuckDB"), "sqlite": ("data", "SQLite"),
    "playwright": ("scraping", "Playwright"), "puppeteer": ("scraping", "Puppeteer"), "selenium": ("scraping", "Selenium"),
    "beautifulsoup4": ("scraping", "BeautifulSoup"), "scrapy": ("scraping", "Scrapy"), "httpx": ("net", "httpx"),
    "requests": ("net", "requests"), "feedparser": ("scraping", "feedparser"), "slack": ("integration", "Slack"),
    "stripe": ("integration", "Stripe"), "twilio": ("integration", "Twilio"), "sendgrid": ("integration", "SendGrid"),
    "notion": ("integration", "Notion"), "hubspot": ("integration", "HubSpot"), "salesforce": ("integration", "Salesforce"),
    "boto3": ("cloud", "AWS SDK"), "google-cloud": ("cloud", "Google Cloud"), "azure": ("cloud", "Azure"),
    "pydantic": ("backend", "Pydantic"), "pytest": ("testing", "pytest"), "jest": ("testing", "Jest"),
    "vitest": ("testing", "Vitest"), "docker": ("infra", "Docker"), "pandas": ("data", "pandas"),
    "plotly": ("frontend", "Plotly"), "d3": ("frontend", "D3"), "trpc": ("backend", "tRPC"), "graphql": ("backend", "GraphQL"),
}


def run(cmd, cwd=None):
    try:
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60).stdout
    except Exception:
        return ""


def read(p, limit=200_000):
    try:
        with open(p, encoding="utf-8", errors="ignore") as f:
            return f.read(limit)
    except Exception:
        return ""


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP and not x.startswith(".") or x in (".github",)]
        for f in files:
            yield os.path.join(d, f)


def deps_from(root, rel):
    out = {}
    p = os.path.join(root, rel)
    name = os.path.basename(rel)
    txt = read(p)
    if name == "package.json":
        try:
            j = json.loads(txt)
        except Exception:
            return out, {}
        meta = {k: j.get(k) for k in ("name", "description", "version", "license") if j.get(k)}
        meta["scripts"] = j.get("scripts", {})
        for sec in ("dependencies", "devDependencies"):
            for k, v in (j.get(sec) or {}).items():
                out[k] = rel
        return out, meta
    if name in ("requirements.txt", "requirements-dev.txt"):
        for line in txt.splitlines():
            m = re.match(r"\s*([A-Za-z0-9_.\-\[\]]+)", line)
            if m and not line.strip().startswith("#"):
                out[m.group(1).split("[")[0].lower()] = rel
    if name == "pyproject.toml":
        meta = {}
        m = re.search(r'^name\s*=\s*"([^"]+)"', txt, re.M)
        if m:
            meta["name"] = m.group(1)
        m = re.search(r'^description\s*=\s*"([^"]+)"', txt, re.M)
        if m:
            meta["description"] = m.group(1)
        for d in re.findall(r'"([A-Za-z0-9_.\-]+)\s*[<>=~!\[;"]', txt):
            out[d.lower()] = rel
        for d in re.findall(r'^([A-Za-z0-9_.\-]+)\s*=\s*["{]', txt, re.M):
            if d not in ("name", "version", "description", "python", "readme", "license", "requires-python"):
                out[d.lower()] = rel
        return out, meta
    if name == "go.mod":
        for d in re.findall(r"^\s*([\w./\-]+)\s+v[\d.]+", txt, re.M):
            out[d] = rel
    if name == "Cargo.toml":
        for d in re.findall(r'^([A-Za-z0-9_\-]+)\s*=', txt.split("[dependencies]")[-1], re.M):
            out[d] = rel
    if name == "Gemfile":
        for d in re.findall(r"gem ['\"]([\w\-]+)", txt):
            out[d] = rel
    return out, {}


def scan(root):
    inv = {"root": root, "readme": [], "docs": [], "images": [], "languages": {}, "manifests": {}, "deps": {},
           "tech": {}, "routes": [], "entrypoints": [], "env_keys": [], "schedules": [], "services": [],
           "ci": [], "tests": 0, "todos": 0, "git": {}, "tree": [], "notable_files": []}
    lang = Counter()
    loc = Counter()
    for p in walk(root):
        rel = os.path.relpath(p, root)
        ext = os.path.splitext(p)[1].lower()
        base = os.path.basename(p)
        depth = rel.count(os.sep)
        if depth <= 2:
            inv["tree"].append(rel)
        if ext in LANG:
            lang[LANG[ext]] += 1
            txt = read(p, 400_000)
            loc[LANG[ext]] += txt.count("\n")
            inv["todos"] += len(re.findall(r"\b(TODO|FIXME|HACK)\b", txt))
            if re.search(r"(^|/)(tests?|__tests__|spec)/|(_test|\.test|\.spec|test_)\w*\.", rel):
                inv["tests"] += 1
            for m in re.finditer(r"@(?:app|router|api|bp|blueprint)\.(get|post|put|patch|delete|route)\(\s*['\"]([^'\"]+)", txt):
                inv["routes"].append({"method": m.group(1).upper(), "path": m.group(2), "file": rel})
            for m in re.finditer(r"(?<!@)\b(?:app|router)\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)", txt):
                inv["routes"].append({"method": m.group(1).upper(), "path": m.group(2), "file": rel})
            for m in re.finditer(r"crontab\(([^)]*)\)", txt):
                inv["schedules"].append({"cron": "crontab(" + m.group(1) + ")", "file": rel})
            for m in re.finditer(r"['\"]((?:[\d*/,\-]+\s+){4}[\d*/,\-]+)['\"]", txt):
                inv["schedules"].append({"cron": m.group(1), "file": rel})
            if re.search(r"if __name__ == ['\"]__main__['\"]|^def main\(|createServer|app\.listen\(|uvicorn\.run", txt, re.M):
                inv["entrypoints"].append(rel)
        if base.lower().startswith("readme"):
            inv["readme"].append({"file": rel, "text": read(p, 30_000)})
        elif ext in DOC and ("doc" in rel.lower() or depth == 0 or base.upper() in ("ARCHITECTURE.MD", "DESIGN.MD", "SPEC.MD")):
            inv["docs"].append({"file": rel, "chars": os.path.getsize(p)})
        if ext in IMG and os.path.getsize(p) > 15_000:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    inv["images"].append({"file": rel, "size": im.size, "bytes": os.path.getsize(p)})
            except Exception:
                pass
        if base in ("package.json", "requirements.txt", "pyproject.toml", "go.mod", "Cargo.toml", "Gemfile", "requirements-dev.txt"):
            d, meta = deps_from(root, rel)
            inv["deps"].update(d)
            if meta:
                inv["manifests"][rel] = meta
        if base in (".env.example", ".env.sample", ".env.template", "env.example") or base.endswith(".env.example"):
            for line in read(p).splitlines():
                m = re.match(r"\s*([A-Z][A-Z0-9_]+)\s*=", line)
                if m:
                    inv["env_keys"].append({"key": m.group(1), "file": rel})  # names only, never values
        if base in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"):
            txt = read(p)
            sect = txt.split("services:", 1)[-1]
            for m in re.finditer(r"^  ([A-Za-z0-9_\-]+):\s*$", sect, re.M):
                inv["services"].append({"name": m.group(1), "file": rel})
        if rel.startswith(os.path.join(".github", "workflows")):
            txt = read(p)
            inv["ci"].append({"file": rel, "cron": re.findall(r"cron:\s*['\"]([^'\"]+)", txt)})
            for c in re.findall(r"cron:\s*['\"]([^'\"]+)", txt):
                inv["schedules"].append({"cron": c, "file": rel})
        if base in ("Dockerfile", "vercel.json", "netlify.toml", "fly.toml", "render.yaml", "serverless.yml", "main.tf",
                    "Procfile", "app.json", "manifest.json", "openapi.yaml", "openapi.json", "schema.prisma"):
            inv["notable_files"].append(rel)
    inv["languages"] = {k: {"files": v, "lines": loc[k]} for k, v in lang.most_common()}
    for dep, src in inv["deps"].items():
        dl = dep.lower()
        for frag, (cat, label) in TECH.items():
            if frag == dl or dl.startswith(frag + "-") or dl.startswith(frag + "_") or dl.startswith("@" + frag) \
                    or (len(frag) > 4 and frag in dl):
                inv["tech"].setdefault(cat, {})[label] = src
    if os.path.isdir(os.path.join(root, ".git")):
        inv["git"] = {
            "commits": run(["git", "rev-list", "--count", "HEAD"], root).strip(),
            "first": (run(["git", "log", "--reverse", "--format=%as"], root).split() or [""])[0],
            "last": run(["git", "log", "-1", "--format=%as"], root).strip(),
            "contributors": len(set(run(["git", "log", "--format=%ae"], root).split())),
            "recent": run(["git", "log", "-15", "--format=%as %s"], root).strip().splitlines(),
        }
    inv["tree"] = sorted(inv["tree"])[:250]
    return inv


def to_md(invs, loose):
    L = ["# Project inventory", "", "Facts below are observations with their source file. Cite them in facts.json.", ""]
    for inv in invs:
        L += [f"## {inv['root']}", ""]
        for rel, meta in inv["manifests"].items():
            L.append(f"- manifest `{rel}`: " + ", ".join(f"{k}={v}" for k, v in meta.items() if k != "scripts"))
            if meta.get("scripts"):
                L.append(f"  - scripts: {', '.join(list(meta['scripts'])[:12])}")
        if inv["languages"]:
            L.append("- languages: " + ", ".join(f"{k} ({v['files']} files, {v['lines']} lines)" for k, v in inv["languages"].items()))
        for cat, items in sorted(inv["tech"].items()):
            L.append(f"- tech/{cat}: " + ", ".join(f"{k} (`{v}`)" for k, v in items.items()))
        if inv["services"]:
            L.append("- compose services: " + ", ".join(f"{s['name']}" for s in inv["services"]) + f" (`{inv['services'][0]['file']}`)")
        if inv["schedules"]:
            L.append("- schedules: " + ", ".join(f"`{s['cron']}` in `{s['file']}`" for s in inv["schedules"][:8]))
        if inv["routes"]:
            L.append(f"- routes ({len(inv['routes'])}): " + ", ".join(f"{r['method']} {r['path']}" for r in inv["routes"][:20]))
        if inv["entrypoints"]:
            L.append("- entrypoints: " + ", ".join(f"`{e}`" for e in inv["entrypoints"][:10]))
        if inv["env_keys"]:
            L.append("- env keys (integration hints, names only): " + ", ".join(e["key"] for e in inv["env_keys"][:30]))
        if inv["ci"]:
            L.append("- CI workflows: " + ", ".join(f"`{c['file']}`" for c in inv["ci"]))
        L.append(f"- test files: {inv['tests']} · TODO/FIXME: {inv['todos']}")
        if inv["git"]:
            g = inv["git"]
            L.append(f"- git: {g['commits']} commits, {g['first']} → {g['last']}, {g['contributors']} contributors")
        if inv["images"]:
            L.append("- images (candidate screenshots): " + ", ".join(f"`{i['file']}` {i['size'][0]}x{i['size'][1]}" for i in inv["images"][:20]))
        if inv["docs"]:
            L.append("- docs: " + ", ".join(f"`{d['file']}`" for d in inv["docs"][:20]))
        if inv["notable_files"]:
            L.append("- notable: " + ", ".join(f"`{n}`" for n in inv["notable_files"]))
        L += ["", "### Tree (depth ≤ 2)", "```", *inv["tree"][:120], "```", ""]
        for r in inv["readme"]:
            L += [f"### {r['file']}", "", r["text"][:12000], ""]
    if loose:
        L += ["## Loose inputs", ""]
        for p in loose:
            L.append(f"- `{p}` ({os.path.getsize(p)} bytes)")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    invs, loose = [], []
    for item in a.inputs:
        if re.match(r"^(https?://|git@)", item):
            dest = tempfile.mkdtemp(prefix="repo-")
            r = subprocess.run(["git", "clone", "--depth", "50", item, dest], capture_output=True, text=True)
            if r.returncode:
                print(f"could not clone {item}: {r.stderr.strip()[:200]}", file=sys.stderr)
                continue
            invs.append(scan(dest))
            invs[-1]["source_url"] = item
        elif os.path.isdir(item):
            invs.append(scan(os.path.abspath(item)))
        elif os.path.isfile(item):
            loose.append(os.path.abspath(item))
    json.dump({"projects": invs, "loose": loose}, open(os.path.join(a.out, "inventory.json"), "w"), indent=1, default=str)
    open(os.path.join(a.out, "inventory.md"), "w").write(to_md(invs, loose))
    print(f"inventory: {os.path.join(a.out, 'inventory.md')}")
    for inv in invs:
        print(f"  {inv['root']}: {sum(v['files'] for v in inv['languages'].values())} source files, "
              f"{len(inv['deps'])} deps, {len(inv['images'])} images, {len(inv['routes'])} routes")


if __name__ == "__main__":
    main()

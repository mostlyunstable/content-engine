"""Independent reproduction: Forge's CLI retrieval path (KnowledgeIngester -> FTS5 -> SqliteRetriever),
unmodified Forge code, scored with the metric from forge/backend/evaluation/certification.py."""
import asyncio, json, sqlite3, sys, os, re
REPO = sys.argv[1]; DB = sys.argv[2]
sys.path[:0] = [os.path.join(os.path.dirname(__file__), "shim"), os.path.join(REPO, "forge/backend/src")]
from forge.application.training.knowledge_ingester import KnowledgeIngester
from forge.infrastructure.search.sqlite_retriever import SqliteRetriever
EV = os.path.join(REPO, "forge/backend/evaluation")
questions = json.load(open(os.path.join(EV, "questions.json")))
truth = json.load(open(os.path.join(EV, "ground_truth.json")))

def score(paths, expected):
    exp = [e.replace("src/forge/", "") for e in expected]
    top5, top10 = paths[:5], paths[:10]
    hits5 = sum(1 for p in top5 if any(e in p for e in exp))
    p5 = hits5 / min(len(top5), len(exp)) if top5 and exp else 0.0
    r10 = sum(1 for e in exp if any(e in p for p in top10)) / len(exp)
    mrr = next((1 / (i + 1) for i, p in enumerate(paths) if any(e in p for e in exp)), 0.0)
    return p5, r10, mrr

async def main():
    if os.path.exists(DB): os.remove(DB)
    con = sqlite3.connect(DB)
    con.execute("""CREATE TABLE code_entries (id TEXT PRIMARY KEY, project_id TEXT, file_path TEXT, entry_type TEXT,
        name TEXT, content TEXT, language TEXT, start_line INT, end_line INT, metadata TEXT, created_at TEXT)""")
    con.commit(); con.close()
    stats = await KnowledgeIngester(db_path=DB).ingest()
    out = {"ingest": stats, "runs": {}}
    r = SqliteRetriever(db_path=DB)
    # counterfactual retriever: identical except FTS terms OR-joined (our change, not Forge's)
    class OrRetriever(SqliteRetriever):
        async def retrieve(self, query, top_k=8):
            words = [w for w in re.sub(r"[^\w\s]", " ", query).split() if len(w) > 2]
            con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
            rows = con.execute("""SELECT c.file_path, c.name, rank FROM code_entries_fts f JOIN code_entries c ON c.id=f.id
                WHERE code_entries_fts MATCH ? ORDER BY rank LIMIT ?""", (" OR ".join(words), top_k)).fetchall()
            return [{"file_path": x["file_path"], "name": x["name"]} for x in rows]
    for label, ret, k in [("forge_cli_default_top8", r, 8), ("forge_cli_top10", r, 10), ("counterfactual_OR_top10", OrRetriever(DB), 10)]:
        per = []
        for q in questions:
            res = await ret.retrieve(q["question"], top_k=k)
            paths = []
            for x in res:
                if x["file_path"] not in paths: paths.append(x["file_path"])
            p5, r10, mrr = score(paths, truth.get(q["id"], []))
            per.append({"id": q["id"], "n_results": len(res), "p5": p5, "r10": r10, "mrr": mrr, "top3": paths[:3]})
        n = len(per)
        out["runs"][label] = {"P@5": sum(x["p5"] for x in per) / n, "R@10": sum(x["r10"] for x in per) / n,
            "MRR": sum(x["mrr"] for x in per) / n, "zero_result_queries": sum(1 for x in per if x["n_results"] == 0), "per_query": per}
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "per_query"} for k, v in out["runs"].items()}, indent=1))
    print("ingest:", stats)
    json.dump(out, open(os.path.join(os.path.dirname(DB), "cli_retrieval_results.json"), "w"), indent=1)
asyncio.run(main())

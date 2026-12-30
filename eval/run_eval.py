"""Run eval cases against the seeded DB. READ-ONLY: calls retrieve + answer_question directly
(no /chat, so no chats/messages/traces are written).

    LLM_MODEL=gpt-6-luna uv run python eval/run_eval.py --split tuning
    uv run python eval/run_eval.py --ids F-01 V-01

    uv run python eval/run_eval.py --split tuning --no-judge     # auto checks only, cheaper

Auto checks (eval/RUBRIC.md section 4): status, Hit@5 (code+version, page ignored),
forbidden facts/sources. Then the LLM judge (eval/judge.py, fixed model, default
gpt-6.1-terra) scores correctness and groundedness 0-2 for functional_* cases, and
final_pass applies the per-group rules of RUBRIC section 3.
Types handled: chat, upload (ingest only, in memory). http/fault cases are covered by pytest.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path

from judge import JUDGE_MODEL, JUDGED_GROUPS, final_pass, judge

from app.auth import repo as users
from app.config import get_settings
from app.db import get_conn
from app.documents.service import INGEST_MESSAGES
from app.permissions import Principal, to_access_filter
from app.providers import get_embedder, get_llm
from rag_core.answer import answer_question
from rag_core.ingest.loaders import IngestError
from rag_core.ingest.pipeline import prepare
from rag_core.interfaces import LLMClient, RagCoreError
from rag_core.providers.openai import OpenAILLM
from rag_core.retrieval import CANDIDATES, RRF_C, retrieve

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "eval" / "cases.json"
TOP_K = 5
CHUNK = {"max_words": 450, "overlap_words": 55}  # rag_core.ingest.chunker defaults (seeded DB)


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip()


def principal(username: str) -> Principal:
    row = users.get_user_by_email(f"{username}@saomai.vn")
    if row is None:
        sys.exit(f"user {username} not found: run data/seed.py")
    return Principal(row.id, row.department, row.role)


def run_chat(case: dict, as_of: date) -> dict:
    user = principal(case["user"])
    t0 = time.monotonic()
    with get_conn() as conn:
        hits = retrieve(conn, get_embedder(), case["input"], access=to_access_filter(user),
                        as_of=as_of, k=TOP_K, mode=get_settings().retrieval_mode)
    res = answer_question(case["input"], hits, get_llm())
    ms = int((time.monotonic() - t0) * 1000)

    retrieved = [(h.code, h.version) for h in hits]
    cited = [(c.code, c.version) for c in res.citations]
    expected = [(s["code"], s["version"]) for s in case.get("expected_sources") or []]
    hit5 = any(e in retrieved for e in expected) if expected else None
    text = norm(res.text)
    facts = case.get("expected_facts") or []
    found = [f for f in facts if norm(f) in text]
    leaked_facts = [f for f in case.get("forbidden_facts") or [] if norm(f) in text]
    leaked_src = [
        s for s in case.get("forbidden_sources") or []
        if any(code == s["code"] and ("version" not in s or v == s["version"])
               for code, v in retrieved + cited)
    ]
    by_chunk = {h.chunk_id: h for h in hits}
    cited_full = [{"n": c.n, "code": c.code, "version": c.version,
                   "snippet": by_chunk[c.chunk_id].content if c.chunk_id in by_chunk else c.snippet}
                  for c in res.citations]  # the judge needs the whole chunk, not the preview
    status_ok = res.status == case["expected_status"]
    auto_pass = status_ok and hit5 is not False and not leaked_facts and not leaked_src
    return {
        "status": res.status, "status_ok": status_ok, "hit5": hit5,
        "facts_found": f"{len(found)}/{len(facts)}" if facts else None,
        "missing_facts": [f for f in facts if f not in found],
        "leaked": leaked_facts + [s["code"] for s in leaked_src],
        "auto_pass": auto_pass, "answer": res.text,
        "citations": [f"[{c.n}] {c.code} v{c.version} " + (f"tr.{c.page}" if c.page else (c.section or ""))
                      for c in res.citations],
        "retrieved": [f"{c} v{v}" for c, v in retrieved],
        "model": res.model, "tokens": [res.prompt_tokens, res.completion_tokens],
        "latency_ms": ms, "reason": res.reason, "_cited_full": cited_full,
    }


def run_upload(case: dict) -> dict:
    """Ingest the file in memory (no DB row): the same code path as the background task."""
    req = case["request"][0]
    try:
        prepare(ROOT / req["file"], req["metadata"]["title"], get_embedder())
        status, message = "ready", None
    except IngestError as exc:
        status, message = "failed", INGEST_MESSAGES.get(exc.code)
    ok = status == case["expected_doc_status"] and bool(message)
    return {"status": status, "error_message": message, "auto_pass": ok}


def get_judge(s, model: str) -> LLMClient | None:
    if s.llm_mode == "mock":
        return None  # mock answers are canned: nothing meaningful to judge
    return OpenAILLM(api_key=s.openai_api_key, model=model)


def pct(values: list[int], q: float) -> int | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    return int(statistics.quantiles(values, n=100, method="inclusive")[int(q) - 1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["tuning", "test", "all"], default="tuning")
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--no-judge", action="store_true", help="skip the LLM judge (auto checks only)")
    ap.add_argument("--judge-model", default=JUDGE_MODEL)
    args = ap.parse_args()

    s = get_settings()
    if s.llm_mode == "real" and not s.openai_api_key:
        sys.exit("OPENAI_API_KEY is empty")
    as_of = date.fromisoformat(s.as_of_date)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    cases = [c for c in cases if (c["id"] in args.ids if args.ids
                                  else args.split == "all" or c["split"] == args.split)]
    judge_llm = None if args.no_judge else get_judge(s, args.judge_model)
    judge_tokens = [0, 0]

    results = []
    for c in cases:
        if c["type"] == "chat":
            r = run_chat(c, as_of)
        elif c["type"] == "upload":
            r = run_upload(c)
        else:
            r = {"auto_pass": None, "note": "covered by pytest"}
        cited = r.pop("_cited_full", [])
        verdict = None
        if judge_llm and c["type"] == "chat" and c["group"] in JUDGED_GROUPS:
            try:
                verdict, pin, pout = judge(c, r["answer"], r["status"], cited, judge_llm)
                judge_tokens[0] += pin
                judge_tokens[1] += pout
            except RagCoreError as exc:  # judge outage: recorded, counted as not passed
                r["judge_error"] = type(exc).__name__
        if verdict:
            r["judge"] = verdict.model_dump()
        r["pass"] = final_pass(c["group"], r, verdict) if judge_llm else r["auto_pass"]
        results.append({"id": c["id"], "group": c["group"], "user": c["user"], **r})
        mark = {True: "PASS", False: "FAIL", None: "----"}[r["pass"]]
        score = f" C{verdict.correctness}G{verdict.groundedness}" if verdict else ""
        extra = (f"status={r.get('status')} hit5={r.get('hit5')}{score}"
                 f" leaked={r.get('leaked') or '-'} {r.get('latency_ms', '')}ms")
        print(f"{mark}  {c['id']:5} {c['user']:11} {extra}")
        if verdict and r["pass"] is False:
            print(f"        judge: {verdict.reason}")

    scored = [r for r in results if r["pass"] is not None]
    passed = sum(r["pass"] for r in scored)
    chats = [r for r in results if "tokens" in r]
    tokens = [sum(r["tokens"][0] for r in chats), sum(r["tokens"][1] for r in chats)]
    lat = [r["latency_ms"] for r in chats]
    groups: dict[str, list[int]] = {}
    for r in scored:
        g = groups.setdefault(r["group"], [0, 0])
        g[0] += r["pass"]
        g[1] += 1
    hit_cases = [r for r in chats if r["hit5"] is not None]
    summary = {
        "passed": passed, "total": len(scored),
        "by_group": {g: f"{p}/{t}" for g, (p, t) in sorted(groups.items())},
        "hit5": f"{sum(r['hit5'] for r in hit_cases)}/{len(hit_cases)}",
        "latency_ms": {"p50": pct(lat, 50), "p95": pct(lat, 95)},
        "tokens_answer": tokens, "tokens_judge": judge_tokens,
    }
    label = "pass" if judge_llm else "auto pass"
    print(f"\n{label} {passed}/{len(scored)}  {summary['by_group']}  hit@5 {summary['hit5']}")
    print(f"model={s.llm_model} mode={s.retrieval_mode} judge={args.judge_model if judge_llm else '-'}"
          f"  latency p50/p95={summary['latency_ms']['p50']}/{summary['latency_ms']['p95']}ms"
          f"  tokens answer={tokens} judge={judge_tokens}")

    config = {
        "model": s.llm_model, "judge_model": args.judge_model if judge_llm else None,
        "embedding_model": s.embedding_model, "retrieval_mode": s.retrieval_mode,
        "top_k": TOP_K, "rrf": {"c": RRF_C, "candidates": CANDIDATES}, "chunk": CHUNK,
        "as_of": s.as_of_date, "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "split": args.split if not args.ids else args.ids,
    }
    out = ROOT / "eval" / "results" / (
        f"{args.split if not args.ids else 'ids'}-{s.llm_model}-{s.retrieval_mode}"
        f"-{datetime.now(UTC):%Y%m%d-%H%M}.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"config": config, "summary": summary, "results": results},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

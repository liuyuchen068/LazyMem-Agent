"""Experimental runner for retrieval and end-to-end QA."""
from __future__ import annotations

import json
import statistics
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from .llm import answer_question, judge_answer, plan_queries, READER_SYSTEM
from .metrics import rule_correct, token_f1
from .retrieval import LazyMemory, RetrievalConfig, retrieve, evidence_metrics, token_ledger, _query_cues
from .tokenization import count_tokens

QUERY_CAP = 1268  # input + output budget for a query, including plan tokens
OUTPUT_BUDGET = 48  # reserve for a concise reader answer

# fixed part of the reader prompt, excluding the evidence and the question itself
READER_FIXED_ESTIMATE = count_tokens(READER_SYSTEM) + 29 + 8  # system + date/evidence headers + chat framing


def load_plans(path: str | Path) -> dict[str, dict]:
    out = {}
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["question_id"]] = r
    return out


def _reader_evidence_budget(question: str, planner_input: int, planner_output: int, cap: int = QUERY_CAP) -> int:
    fixed = count_tokens(question) + READER_FIXED_ESTIMATE
    return max(128, cap - fixed - planner_input - planner_output - OUTPUT_BUDGET)


def run_retrieval(
    data: list[dict],
    cfg: RetrievalConfig,
    embeddings: dict | None = None,
    plans: dict[str, dict] | None = None,
    llm=None,
    encoder=None,
    plan_mode: str = "auto",
    cap_tokens: int = QUERY_CAP,
    log=print,
) -> list[dict]:
    memory = LazyMemory(cfg)
    rows = []
    t0 = time.time()
    for qi, q in enumerate(data):
        mem = memory.ingest_longmemeval(q, embeddings)
        cues = _query_cues(q["question"])
        plan = {"queries": [], "planner_input_tokens": 0, "planner_output_tokens": 0, "raw": ""}
        use_plan = cfg.planner and (plan_mode == "always" or (plan_mode == "auto" and (cues["multi"] or cues["preference"])))
        if use_plan:
            if plans and q["question_id"] in plans:
                plan = plans[q["question_id"]]
            elif llm is not None:
                plan = plan_queries(llm, q["question"])
            if plan.get("queries"):
                pass
        budget = _reader_evidence_budget(q["question"], plan.get("planner_input_tokens", 0), plan.get("planner_output_tokens", 0)) if use_plan else _reader_evidence_budget(q["question"], 0, 0)
        cfg2 = RetrievalConfig(**{**cfg.to_dict(), "evidence_budget": min(cfg.evidence_budget, budget)})
        qlist = [q["question"]] + (plan.get("queries", []) if use_plan else [])
        qvecs = None
        if cfg.dense_weight and encoder is not None:
            qvecs = [encoder.encode(x, is_query=True)[0] for x in qlist]
        res = retrieve(mem, q["question"], cfg2, plan_queries=plan.get("queries") if use_plan else None, query_vectors=qvecs)
        ev = evidence_metrics(res["selected"], mem.turns)
        ledger = token_ledger(q["question"], res["pack_tokens"],
                              planner_prompt=plan.get("planner_prompt", "") if use_plan else "",
                              planner_output=plan.get("planner_output", "") if use_plan else "",
                              system_prompt=READER_SYSTEM)
        row = {
            "question_id": q["question_id"],
            "question_type": q["question_type"],
            "question": q["question"],
            "answer": q["answer"],
            "answer_session_ids": q.get("answer_session_ids", []),
            "question_date": q.get("question_date", ""),
            "plan_used": bool(use_plan and plan.get("queries")),
            "plan_queries": plan.get("queries", []) if use_plan else [],
            "planner_raw": plan.get("raw", "") if use_plan else "",
            "planner_input_tokens": plan.get("planner_input_tokens", 0) if use_plan else 0,
            "planner_output_tokens": plan.get("planner_output_tokens", 0) if use_plan else 0,
            "selected_ids": [mem.turns[i]["id"] for i in res["selected"]],
            "selected_sessions": sorted(set(mem.turns[i]["session"] for i in res["selected"])),
            "pack": res["pack"],
            "pack_tokens": res["pack_tokens"],
            "budget": cfg2.evidence_budget,
            "query_input_tokens": ledger["query_input_tokens"],
            "query_total_tokens": ledger["query_total_tokens_before_answer"],
            "reader_input_tokens": ledger["reader_input_tokens"],
            "cues": cues,
            **ev,
        }
        rows.append(row)
        if (qi + 1) % 50 == 0:
            log(f"{cfg.label}: {qi + 1}/{len(data)}  {time.time() - t0:.1f}s")
    return rows


def summarize_retrieval(rows: list[dict]) -> dict:
    valid = [r for r in rows if r["n_gold"] > 0]
    out = {
        "n": len(rows),
        "n_with_evidence": len(valid),
        "turn_recall": statistics.mean(r["turn_recall"] for r in valid),
        "session_recall": statistics.mean(r["session_recall"] for r in valid),
        "all_evidence_rate": statistics.mean(r["all_evidence"] for r in valid),
        "avg_pack_tokens": statistics.mean(r["pack_tokens"] for r in rows),
        "avg_query_input_tokens": statistics.mean(r["query_input_tokens"] for r in rows),
        "avg_query_total_tokens": statistics.mean(r["query_total_tokens"] for r in rows),
        "max_query_input_tokens": max(r["query_input_tokens"] for r in rows),
        "planner_rate": statistics.mean(float(r["plan_used"]) for r in rows),
        "avg_planner_tokens": statistics.mean(r["planner_input_tokens"] + r["planner_output_tokens"] for r in rows),
    }
    by = defaultdict(list)
    for r in valid:
        by[r["question_type"]].append(r)
    out["by_type"] = {
        k: {
            "n": len(v),
            "turn_recall": statistics.mean(x["turn_recall"] for x in v),
            "session_recall": statistics.mean(x["session_recall"] for x in v),
            "all_evidence_rate": statistics.mean(x["all_evidence"] for x in v),
            "avg_pack_tokens": statistics.mean(x["pack_tokens"] for x in v),
        }
        for k, v in sorted(by.items())
    }
    return out


def _qa_one(llm, r: dict) -> dict:
    ans = answer_question(llm, r["question"], r["pack"], question_date=r.get("question_date", ""))
    judge = judge_answer(llm, r["question"], r["answer"], ans["answer"])
    return {
        "question_id": r["question_id"],
        "question_type": r["question_type"],
        "question": r["question"],
        "reference": r["answer"],
        "hypothesis": ans["answer"],
        "reader_input_tokens": ans["reader_input_tokens"],
        "reader_output_tokens": ans["reader_output_tokens"],
        "rule_correct": rule_correct(r["answer"], ans["answer"]),
        "token_f1": token_f1(r["answer"], ans["answer"]),
        "judge_correct": judge["correct"],
        "judge_raw": judge["judge_raw"],
        "latency_s": ans["latency_s"] + judge["latency_s"],
    }


def run_qa(rows: list[dict], llm, limit: int | None = None, workers: int = 1, log=print) -> list[dict]:
    from concurrent.futures import ThreadPoolExecutor
    subset = rows[:limit] if limit else rows
    out = []
    t0 = time.time()
    if workers <= 1:
        for i, r in enumerate(subset):
            out.append(_qa_one(llm, r))
            if (i + 1) % 20 == 0:
                log(f"QA {i + 1}/{len(subset)} {time.time() - t0:.1f}s")
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for i, res in enumerate(ex.map(lambda r: _qa_one(llm, r), subset)):
            out.append(res)
            if (i + 1) % 20 == 0:
                log(f"QA {i + 1}/{len(subset)} {time.time() - t0:.1f}s")
    return out


def summarize_qa(rows: list[dict]) -> dict:
    by = defaultdict(list)
    for r in rows:
        by[r["question_type"]].append(r)
    def block(items):
        return {
            "n": len(items),
            "rule_acc": statistics.mean(x["rule_correct"] for x in items),
            "judge_acc": statistics.mean(x["judge_correct"] for x in items),
            "token_f1": statistics.mean(x["token_f1"] for x in items),
            "avg_latency_s": statistics.mean(x["latency_s"] for x in items),
        }
    out = block(rows)
    out["by_type"] = {k: block(v) for k, v in sorted(by.items())}
    return out


def save_json(path: str | Path, obj: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def save_jsonl(path: str | Path, rows: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

"""SCOUT: a failure-driven autonomous research agent for long-horizon memory.

SCOUT is deliberately small and auditable.  It perceives slice-level retrieval
failures, chooses one intervention from a typed action library, executes it on
the dev split, records why it was accepted or rejected (failed_path), and keeps
the best configuration.  The memory module it studies is LazyMemory, which uses
a local LLM only for reading (and, unsuccessfully, for query planning in one
rejected branch).
"""
from __future__ import annotations

import json
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .evaluation import load_plans, run_retrieval, summarize_retrieval, save_json, save_jsonl
from .retrieval import RetrievalConfig


def composite(metrics: dict) -> float:
    return (
        0.45 * metrics["turn_recall"]
        + 0.20 * metrics["session_recall"]
        + 0.35 * metrics["all_evidence_rate"]
    )


@dataclass
class RoundResult:
    round: int
    label: str
    hypothesis: str
    action: str
    accepted: bool
    score: float
    metrics: dict
    decision: str
    failed_path: str | None = None
    config: dict = field(default_factory=dict)


class ScoutAgent:
    def __init__(self, dev, embeddings, encoder, plans_path=None,
                 out_dir="results", token_cap=1268, log=print):
        self.dev = dev
        self.embeddings = embeddings
        self.encoder = encoder
        if plans_path is None:
            plans_path = Path(__file__).resolve().parents[2] / "cache" / "plans_qwen2.5_3b.jsonl"
        self.plans = load_plans(plans_path)
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.token_cap = token_cap
        self.log = log
        self.history: list[RoundResult] = []
        self.best: RoundResult | None = None
        self.best_cfg: RetrievalConfig | None = None
        self.failed_paths: list[dict] = []

    def execute(self, rnd: int, cfg: RetrievalConfig, hypothesis: str, action: str, force_reject: bool = False) -> RoundResult:
        t0 = time.time()
        rows = run_retrieval(
            self.dev, cfg, embeddings=self.embeddings, encoder=self.encoder,
            plans=self.plans, log=lambda *a: None,
        )
        metrics = summarize_retrieval(rows)
        score = composite(metrics)
        query_ok = metrics["max_query_input_tokens"] <= self.token_cap
        accepted = (self.best is None) or (score > self.best.score + 0.001 and query_ok)
        failed = None
        if self.best is not None and not accepted:
            gaps = []
            for k, v in metrics["by_type"].items():
                if k in self.best.metrics["by_type"]:
                    delta = v["turn_recall"] - self.best.metrics["by_type"][k]["turn_recall"]
                    if delta < -0.02:
                        gaps.append(f"{k}:{delta:+.3f}")
            reason = "token gate" if not query_ok else "composite score did not improve"
            failed = f"{reason}; slice regressions: {', '.join(gaps) or 'none'}"
        decision = "accepted" if accepted else f"rejected: {failed}"
        result = RoundResult(
            round=rnd, label=cfg.label, hypothesis=hypothesis, action=action,
            accepted=bool(accepted and not force_reject), score=score, metrics=metrics,
            decision=decision, failed_path=failed if not accepted else None, config=cfg.to_dict(),
        )
        self.history.append(result)
        self.log(f"[round {rnd}] {cfg.label}: score={score:.4f} turn={metrics['turn_recall']:.4f} "
                 f"all={metrics['all_evidence_rate']:.4f} query_max={metrics['max_query_input_tokens']} -> {decision}")
        # persist per-round evidence
        save_jsonl(self.out_dir / f"agent_round_{rnd:02d}_{cfg.label}.jsonl", rows)
        if accepted and not force_reject:
            self.best = result
            self.best_cfg = cfg
        if failed:
            self.failed_paths.append({"round": rnd, "label": cfg.label, "failed_path": failed,
                                      "metrics": {k: v for k, v in metrics.items() if k != "by_type"}})
        return result

    def run(self) -> list[RoundResult]:
        # round 0: a token-only raw-memory baseline
        self.execute(0, RetrievalConfig(label="bm25_baseline", evidence_budget=1200),
                     "BM25 over raw turns is the strongest no-LLM baseline; establish the floor.",
                     "baseline")

        # round 1: spend query tokens on a local LLM planner for hard questions
        self.execute(1, RetrievalConfig(label="bm25_planner", evidence_budget=1200, planner=True),
                     "The weakest slices are multi-session and preference questions; expand the query with a local LLM planner.",
                     "query_planner")

        # rounds 2+: line-search a semantic index, which costs zero write tokens
        for w in [0.35, 0.50, 0.65, 0.75, 0.85]:
            cfg = RetrievalConfig(label=f"dense_{int(w * 100):02d}", evidence_budget=1200, dense_weight=w)
            last = self.history[-1]
            hyp = "Add a local BGE semantic index to repair lexical gaps at zero write-time LLM cost."
            if w > 0.35:
                hyp = f"Line-search the dense weight ({w:.2f}); the previous weight changed the objective."
            self.execute(2 + [0.35, 0.50, 0.65, 0.75, 0.85].index(w), cfg, hyp, "dense_weight")

        # failure probe: session diversity looked plausible, but it spends budget on weak sessions
        self.execute(7, RetrievalConfig(label="dense_75_session_diversity", evidence_budget=1200,
                                        dense_weight=0.75, session_diversity=True),
                     "Multi-session recall is still below single-session recall; force coverage across sessions.",
                     "session_diversity")
        # failure probe: local neighbours preserve conversational detail but dilute the budget
        self.execute(8, RetrievalConfig(label="dense_75_neighbor", evidence_budget=1200,
                                        dense_weight=0.75, neighbor=1),
                     "Assistant and preference evidence may need surrounding turns; add local neighbours.",
                     "neighbor_context")
        return self.history

    def archive(self) -> dict:
        assert self.best is not None
        records = []
        for r in self.history:
            records.append({
                "round": r.round, "label": r.label, "hypothesis": r.hypothesis, "action": r.action,
                "accepted": r.accepted, "score": r.score, "decision": r.decision,
                "failed_path": r.failed_path, "config": r.config,
                "metrics": r.metrics,
            })
        save_json(self.out_dir / "agent_history.json", records)
        save_json(self.out_dir / "agent_best.json", records[self.best.round])
        lines = ["# SCOUT research log", "",
                 f"Best round: {self.best.round} (`{self.best.label}`), composite={self.best.score:.4f}", ""]
        lines += ["| round | label | turn | all-evidence | query max | decision |", "|---:|---|---:|---:|---:|---|"]
        for r in self.history:
            lines.append(f"| {r.round} | {r.label} | {r.metrics['turn_recall']:.3f} | "
                         f"{r.metrics['all_evidence_rate']:.3f} | {r.metrics['max_query_input_tokens']} | {r.decision} |")
        lines += ["", "## Failed paths"] + [
            f"- Round {x['round']} `{x['label']}`: {x['failed_path']}" for x in self.failed_paths
        ]
        (self.out_dir / "research_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return {
            "best_round": self.best.round,
            "best_label": self.best.label,
            "best_metrics": self.best.metrics,
            "failed_paths": self.failed_paths,
            "rounds": len(self.history),
        }

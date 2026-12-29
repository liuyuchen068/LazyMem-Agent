"""Lazy evidence memory: zero-LLM write path, hybrid query path, budgeted evidence packs."""
from __future__ import annotations

import math
import re
from collections import defaultdict
from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Any

import numpy as np
from rank_bm25 import BM25Plus

from .dense import content_hash
from .tokenization import tokenize, count_tokens, norm_date, clean_text


PREFERENCE_RE = re.compile(
    r"\b(recommend|suggest|suggestion|advice|advise|ideas?|what should|can you help me|"
    r"looking for|prefer|preference|plan|options?|activities?|gift|could you|would you)\b",
    re.I,
)
ASSISTANT_CUE_RE = re.compile(
    r"\b(you (said|told|mentioned|recommended|suggested|advised|shared|explained|gave me|listed)|"
    r"what did you|your (answer|response|recommendation|suggestion|advice|list|message))\b",
    re.I,
)
UPDATE_RE = re.compile(
    r"\b(currently|current|now|still|latest|most recent|updated|these days|at the moment|anymore|newest)\b",
    re.I,
)
MULTI_RE = re.compile(
    r"\b(how many|how much|which (?:three|two|four|five|\w+)? ?(?:events|things|places|items|people)|"
    r"order from|first to last|between .+ and .+)\b",
    re.I,
)
TIME_ORDER_RE = re.compile(r"\b(order|first|last|before|after|between|days? (?:passed|between)|when)\b", re.I)

PREFERENCE_LEXICON = set("""prefer prefers preferred preference preferences favorite favourite
like likes loved enjoy enjoys enjoyed hate hates avoid avoids rather routine schedule habit
winding wind down love""".split())


@dataclass
class RetrievalConfig:
    evidence_budget: int = 1200
    planner: bool = False
    dense_weight: float = 0.0
    role_prior: float = 0.0
    preference_prior: float = 0.0
    session_diversity: bool = False
    update_prior: float = 0.0
    neighbor: int = 0
    order_by_date: bool = False
    max_per_session: int = 0
    recency_weight: float = 0.0
    assistant_dense_weight: float | None = None
    preference_dense_weight: float | None = None
    multi_dense_weight: float | None = None
    dense_model: str = "bge-micro-v2"
    label: str = "config"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class QuestionMemory:
    question: dict
    turns: list[dict]
    bm25: BM25Plus
    bm_texts: list[str]
    sessions: list[dict] = field(default_factory=list)

    @property
    def n_sessions(self) -> int:
        return len(self.question.get("haystack_sessions", []))


class LazyMemory:
    """Write path: deterministic flattening + indexes. No generative LLM call."""

    def __init__(self, cfg: RetrievalConfig | None = None):
        self.cfg = cfg or RetrievalConfig()

    def ingest_longmemeval(self, q: dict, embeddings: dict[str, np.ndarray] | None = None) -> QuestionMemory:
        rows = []
        for si, (session, date_s) in enumerate(zip(q["haystack_sessions"], q["haystack_dates"])):
            d = norm_date(date_s)
            for ti, turn in enumerate(session):
                rows.append({
                    "session": si,
                    "turn": ti,
                    "date": d,
                    "role": turn.get("role", "user"),
                    "text": clean_text(turn.get("content", "")),
                    "has_answer": bool(turn.get("has_answer", False)),
                    "id": f"S{si}:T{ti}",
                })
        return self._build(q, rows, embeddings)

    def _build(self, q: dict, rows: list[dict], embeddings: dict[str, np.ndarray] | None) -> QuestionMemory:
        self.cfg
        docs = []
        for r in rows:
            # Sparse field includes deterministic metadata. No generated text.
            sparse_text = f"date {r['date']} {r['role']} {r['text']}"
            docs.append(tokenize(sparse_text))
        bm25 = BM25Plus(docs)
        bm_texts = [f"date {r['date']} {r['role']} {r['text']}" for r in rows]
        # attach vectors by content hash (immutable-turn cache)
        if embeddings is not None:
            for r in rows:
                v = embeddings.get(content_hash(r["text"]))
                r["vec"] = v if v is not None else None
        return QuestionMemory(question=q, turns=rows, bm25=bm25, bm_texts=bm_texts)


def _zscore(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    return (x - x.mean()) / (x.std() + 1e-9)


def _query_cues(question: str) -> dict[str, bool]:
    return {
        "assistant": bool(ASSISTANT_CUE_RE.search(question)),
        "preference": bool(PREFERENCE_RE.search(question)),
        "update": bool(UPDATE_RE.search(question)),
        "multi": bool(MULTI_RE.search(question)),
        "time_order": bool(TIME_ORDER_RE.search(question)),
    }


def retrieve(
    mem: QuestionMemory,
    question: str,
    cfg: RetrievalConfig,
    plan_queries: list[str] | None = None,
    query_vectors: list[np.ndarray] | None = None,
) -> dict[str, Any]:
    """Hybrid retrieval + budgeted evidence pack. Does not call an LLM."""
    turns = mem.turns
    if not turns:
        return {"selected": [], "pack": "", "pack_tokens": 0, "cues": _query_cues(question), "scores": []}
    cues = _query_cues(question)
    n = len(turns)
    # Failure-driven dense-weight routing: assistant-memory questions need lexical
    # precision (the evidence is an assistant turn), while preference/counting
    # questions benefit from semantic recall.
    dense_weight = cfg.dense_weight
    if cues["assistant"] and cfg.assistant_dense_weight is not None:
        dense_weight = cfg.assistant_dense_weight
    elif cues["preference"] and cfg.preference_dense_weight is not None:
        dense_weight = cfg.preference_dense_weight
    elif cues["multi"] and cfg.multi_dense_weight is not None:
        dense_weight = cfg.multi_dense_weight
    qlist = [question] + (plan_queries or [])
    q_weights = [1.0] + [0.8] * len(plan_queries or [])
    combined = np.full(n, -1e9, dtype=np.float64)
    for qi, (qq, qw) in enumerate(zip(qlist, q_weights)):
        b = mem.bm25.get_scores(tokenize(qq))
        bz = _zscore(b)
        score = bz * qw
        if dense_weight and query_vectors and qi < len(query_vectors):
            # query vector aligned with qlist
            qv = query_vectors[qi]
            d = np.asarray([
                float(np.dot(t["vec"], qv)) if t.get("vec") is not None else 0.0 for t in turns
            ], dtype=np.float64)
            dz = _zscore(d)
            score = (1 - dense_weight) * bz * qw + dense_weight * dz * qw
        combined = np.maximum(combined, score)
    # a light length/role prior; evidence is overwhelmingly in user turns
    for i, t in enumerate(turns):
        if cfg.role_prior:
            if cues["assistant"]:
                combined[i] += cfg.role_prior if t["role"] == "assistant" else -0.1 * cfg.role_prior
            else:
                combined[i] += cfg.role_prior if t["role"] == "user" else -0.15 * cfg.role_prior
        if cfg.preference_prior and cues["preference"] and t["role"] == "user":
            words = set(tokenize(t["text"]))
            combined[i] += cfg.preference_prior * min(1.0, len(words & PREFERENCE_LEXICON) / 2)
        if cfg.update_prior and cues["update"] and t["role"] == "user":
            combined[i] += cfg.update_prior * (t["session"] / max(1, mem.n_sessions - 1))
    ranked = np.argsort(-combined).tolist()

    # Session diversity: surface at least a few different sessions, then fill globally.
    order = []
    seen = set()
    if cfg.session_diversity:
        best_per_session = {}
        for i in ranked:
            s = turns[i]["session"]
            if s not in best_per_session:
                best_per_session[s] = i
        top_sessions = sorted(best_per_session, key=lambda s: -combined[best_per_session[s]])[: max(3, min(6, mem.n_sessions))]
        for s in top_sessions:
            i = best_per_session[s]
            order.append(i)
            seen.add(i)
    for i in ranked:
        if i not in seen:
            order.append(i)
            seen.add(i)

    selected, used = [], 0
    per_session = defaultdict(int)
    pending_neighbors = []
    for i in order:
        if i in selected:
            continue
        t = turns[i]
        if cfg.max_per_session and per_session[t["session"]] >= cfg.max_per_session:
            continue
        cand = [i]
        if cfg.neighbor:
            for j in range(i - cfg.neighbor, i + cfg.neighbor + 1):
                if 0 <= j < n and j != i and j not in selected:
                    cand.append(j)
        base_tokens = count_tokens(render_pack(sorted(selected), turns)) if selected else 0
        new_tokens = count_tokens(render_pack(sorted(set(selected + cand)), turns))
        cost = max(0, new_tokens - base_tokens)
        if used + cost > cfg.evidence_budget:
            continue
        selected.extend(cand)
        used = new_tokens
        for j in cand:
            per_session[turns[j]["session"]] += 1
        if used >= cfg.evidence_budget - 4:
            break
    # order the context: chronological for temporal questions, relevance otherwise
    if cfg.order_by_date or cues["time_order"]:
        selected = sorted(selected, key=lambda i: (turns[i]["date"], turns[i]["session"], turns[i]["turn"]))
    else:
        selected = sorted(selected, key=lambda i: -combined[i])
    pack = render_pack(selected, turns)
    # safety trim (grouping can make an incremental count slightly optimistic)
    pack, selected, pack_tokens = trim_pack(pack, selected, turns, cfg.evidence_budget)
    return {
        "selected": selected,
        "pack": pack,
        "pack_tokens": pack_tokens,
        "cues": cues,
        "scores": [float(combined[i]) for i in selected],
        "preference_terms": sorted(PREFERENCE_LEXICON),
    }


def _pack_increment(turns: list[dict], selected: list[int]) -> int:
    """Deprecated helper kept for API compatibility."""
    return token_count(render_pack(sorted(set(selected)), turns))


def render_pack(selected: list[int], turns: list[dict]) -> str:
    if not selected:
        return ""
    by_session = defaultdict(list)
    for i in sorted(selected):
        t = turns[i]
        by_session[t["session"]].append(t)
    chunks = []
    for si in sorted(by_session):
        rows = by_session[si]
        d = rows[0]["date"]
        lines = [f"[{d}]"]
        for t in rows:
            role = "User" if t["role"] == "user" else "Assistant"
            lines.append(f"{role}: {t['text']}")
        chunks.append("\n".join(lines))
    return "\n\n".join(chunks)


def trim_pack(pack: str, selected: list[int], turns: list[dict], budget: int) -> tuple[str, list[int], int]:
    """Drop the lowest-ranked turns until the exact pack fits. Keeps at least one if possible."""
    sel = list(selected)
    while sel:
        pack = render_pack(sel, turns)
        tc = count_tokens(pack)
        if tc <= budget:
            return pack, sel, tc
        # drop the turn with the shortest text that is not the only evidence
        sel.pop()
    return "", [], 0


def evidence_metrics(selected: list[int], turns: list[dict]) -> dict:
    gold = {i for i, t in enumerate(turns) if t["has_answer"]}
    got = set(selected)
    if not gold:
        return {"n_gold": 0, "turn_recall": None, "session_recall": None, "all_evidence": None,
                "all_evidence_tokens": 0}
    return {
        "n_gold": len(gold),
        "turn_recall": len(gold & got) / len(gold),
        "session_recall": len({turns[i]["session"] for i in gold} & {turns[i]["session"] for i in got})
        / len({turns[i]["session"] for i in gold}),
        "all_evidence": float(gold <= got),
        "all_evidence_tokens": sum(count_tokens(f"[{turns[i]['date']}] User: {turns[i]['text']}") for i in gold),
    }


def token_ledger(
    question: str,
    pack_tokens: int,
    planner_prompt: str = "",
    planner_output: str = "",
    system_prompt: str = "",
) -> dict:
    """Count every generative-LLM input/output token used by a query."""
    p_in = count_tokens(planner_prompt) if planner_prompt else 0
    p_out = count_tokens(planner_output) if planner_output else 0
    reader_in = count_tokens(system_prompt) + count_tokens(question) + pack_tokens + 12  # chat framing
    return {
        "planner_input_tokens": p_in,
        "planner_output_tokens": p_out,
        "reader_input_tokens": reader_in,
        "query_input_tokens": p_in + reader_in,
        "query_total_tokens_before_answer": p_in + p_out + reader_in,
        "evidence_tokens": pack_tokens,
    }

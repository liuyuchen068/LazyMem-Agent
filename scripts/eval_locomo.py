"""Secondary validation on LoCoMo: retrieval recall under the same token budget."""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.data import load_locomo
from lazymem.dense import DenseEncoder, build_embedding_cache, load_embedding_cache, content_hash
from lazymem.retrieval import LazyMemory, RetrievalConfig, retrieve
from lazymem.llm import READER_SYSTEM
from lazymem.tokenization import count_tokens

CAT = {1: "multi-hop", 2: "temporal", 3: "open-domain", 4: "single-hop", 5: "adversarial"}


def prepare(samples):
    out = []
    for s in samples:
        sessions, dates, idmap = [], [], {}
        for si, sess in enumerate(s["sessions"]):
            rows = []
            date = s["dates"][si] if si < len(s["dates"]) else ""
            if isinstance(date, list):
                date = " | ".join(map(str, date))
            for ti, t in enumerate(sess):
                text = f"{t.get('speaker')}: {t.get('content', '')}"
                rows.append({"role": t["role"], "content": text, "has_answer": False,
                             "dia_id": t.get("dia_id")})
                idmap[t.get("dia_id")] = f"S{si}:T{ti}"
            sessions.append(rows)
            dates.append(date)
        out.append({"sample": s, "sessions": sessions, "dates": dates, "idmap": idmap})
    return out


def sample_questions(prepared, n=300, seed=2027):
    allq = []
    for p in prepared:
        for qi, qa in enumerate(p["sample"]["qa"]):
            allq.append((p["sample"]["sample_id"], qi, qa))
    rng = random.Random(seed)
    by = defaultdict(list)
    for item in allq:
        by[item[2]["category"]].append(item)
    out = []
    for cat in sorted(by):
        arr = list(by[cat]); rng.shuffle(arr)
        take = max(1, round(n * len(arr) / len(allq)))
        out += arr[:take]
    rng.shuffle(out)
    return out[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/locomo10.json")
    ap.add_argument("--cache", default="cache/locomo_bge_micro.npz")
    ap.add_argument("--model", default="models/bge_micro/model_quantized.onnx")
    ap.add_argument("--vocab", default="models/bge_micro/vocab.txt")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--out", default="results/locomo")
    args = ap.parse_args()
    samples = load_locomo(args.data)
    prepared = prepare(samples)
    texts = [t["content"] for p in prepared for s in p["sessions"] for t in s]
    if not Path(args.cache).exists():
        enc = DenseEncoder(args.model, args.vocab, max_len=128)
        build_embedding_cache(texts, enc, args.cache)
    emb = load_embedding_cache(args.cache)
    enc = DenseEncoder(args.model, args.vocab, max_len=128)
    selected_qs = sample_questions(prepared, args.n)
    by_sample = defaultdict(list)
    for sid, qi, qa in selected_qs:
        by_sample[sid].append((qi, qa))
    configs = [
        RetrievalConfig(label="bm25_baseline", evidence_budget=1150),
        RetrievalConfig(label="lazymem_dense75", evidence_budget=1150, dense_weight=0.75),
        RetrievalConfig(label="lazymem_dense75_div", evidence_budget=1150, dense_weight=0.75, session_diversity=True),
    ]
    memory = LazyMemory()
    rows = []
    t0 = time.time()
    for p in prepared:
        sid = p["sample"]["sample_id"]
        if sid not in by_sample:
            continue
        q = {
            "question_id": sid,
            "haystack_sessions": p["sessions"],
            "haystack_dates": p["dates"],
        }
        mem = memory.ingest_longmemeval(q, emb)
        for qi, qa in by_sample[sid]:
            gold = {p["idmap"][d] for d in (qa.get("evidence") or []) if d in p["idmap"]}
            for cfg in configs:
                qlist = [qa["question"]]
                qv = [enc.encode(qlist, is_query=True)[0]] if cfg.dense_weight else None
                res = retrieve(mem, qa["question"], cfg, query_vectors=qv)
                ids = [mem.turns[i]["id"] for i in res["selected"]]
                gold_sessions = {x.split(":")[0] for x in gold}
                got_sessions = {x.split(":")[0] for x in ids}
                rows.append({
                    "sample_id": sid, "q_index": qi, "category": CAT.get(qa["category"], str(qa["category"])),
                    "config": cfg.label, "question": qa["question"], "answer": qa.get("answer"),
                    "n_gold": len(gold),
                    "turn_recall": len(gold & set(ids)) / len(gold) if gold else None,
                    "session_recall": len(gold_sessions & got_sessions) / len(gold_sessions) if gold_sessions else None,
                    "all_evidence": float(gold <= set(ids)) if gold else None,
                    "pack_tokens": res["pack_tokens"],
                    "query_input_tokens": count_tokens(READER_SYSTEM) + count_tokens(qa["question"]) + res["pack_tokens"] + 32,
                })
        print("sample", sid, "elapsed", round(time.time() - t0, 1), flush=True)
    # aggregate
    summary = {}
    for cfg in configs:
        rs = [r for r in rows if r["config"] == cfg.label]
        valid = [r for r in rs if r["n_gold"] > 0]
        summary[cfg.label] = {
            "n": len(rs), "n_with_evidence": len(valid),
            "turn_recall": sum(r["turn_recall"] for r in valid) / len(valid),
            "session_recall": sum(r["session_recall"] for r in valid) / len(valid),
            "all_evidence_rate": sum(r["all_evidence"] for r in valid) / len(valid),
            "avg_pack_tokens": sum(r["pack_tokens"] for r in rs) / len(rs),
            "avg_query_input_tokens": sum(r["query_input_tokens"] for r in rs) / len(rs),
            "by_category": {
                cat: {
                    "n": len([r for r in valid if r["category"] == cat]),
                    "turn_recall": sum(r["turn_recall"] for r in valid if r["category"] == cat) / max(1, len([r for r in valid if r["category"] == cat])),
                } for cat in sorted({r["category"] for r in valid})
            },
        }
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / "retrieval_rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    (Path(args.out) / "retrieval_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

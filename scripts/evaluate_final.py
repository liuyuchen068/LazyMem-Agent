"""Frozen final evaluation: baseline vs LazyMem on a held-out split."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.data import load_longmemeval, stratified_split
from lazymem.dense import DenseEncoder, load_embedding_cache
from lazymem.evaluation import run_qa, run_retrieval, save_json, save_jsonl, summarize_qa, summarize_retrieval
from lazymem.llm import LocalChat
from lazymem.retrieval import RetrievalConfig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "longmemeval_s_cleaned.json"))
    ap.add_argument("--embeddings", default=str(ROOT / "cache" / "longmemeval_bge_micro.npz"))
    ap.add_argument("--model", default=str(ROOT / "models" / "bge_micro" / "model_quantized.onnx"))
    ap.add_argument("--vocab", default=str(ROOT / "models" / "bge_micro" / "vocab.txt"))
    ap.add_argument("--base-url", default="http://127.0.0.1:8082")
    ap.add_argument("--out", default=str(ROOT / "results" / "final"))
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--no-qa", action="store_true")
    args = ap.parse_args()
    data = load_longmemeval(args.data)
    dev, test = stratified_split(data, 100)
    emb = load_embedding_cache(args.embeddings)
    enc = DenseEncoder(args.model, args.vocab, max_len=128)
    llm = LocalChat(base_url=args.base_url)
    configs = [
        RetrievalConfig(label="bm25_baseline", evidence_budget=1200),
        RetrievalConfig(label="lazymem_final", evidence_budget=1200, dense_weight=0.75, session_diversity=True),
    ]
    Path(args.out).mkdir(parents=True, exist_ok=True)
    for split_name, split in [("dev", dev), ("test", test)]:
        for cfg in configs:
            rows = run_retrieval(split, cfg, embeddings=emb, encoder=enc)
            save_jsonl(Path(args.out) / f"{split_name}_{cfg.label}_retrieval.jsonl", rows)
            save_json(Path(args.out) / f"{split_name}_{cfg.label}_retrieval_summary.json", summarize_retrieval(rows))
            if not args.no_qa:
                qa = run_qa(rows, llm, workers=args.workers)
                save_jsonl(Path(args.out) / f"{split_name}_{cfg.label}_qa.jsonl", qa)
                save_json(Path(args.out) / f"{split_name}_{cfg.label}_qa_summary.json", summarize_qa(qa))


if __name__ == "__main__":
    main()

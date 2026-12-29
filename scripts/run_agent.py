"""Run the SCOUT research loop on the dev split and archive its history."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.agent import ScoutAgent
from lazymem.data import load_longmemeval, stratified_split
from lazymem.dense import DenseEncoder, load_embedding_cache


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data" / "longmemeval_s_cleaned.json"))
    ap.add_argument("--embeddings", default=str(ROOT / "cache" / "longmemeval_bge_micro.npz"))
    ap.add_argument("--model", default=str(ROOT / "models" / "bge_micro" / "model_quantized.onnx"))
    ap.add_argument("--vocab", default=str(ROOT / "models" / "bge_micro" / "vocab.txt"))
    ap.add_argument("--plans", default=str(ROOT / "cache" / "plans_qwen2.5_3b.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "results" / "agent"))
    ap.add_argument("--dev-size", type=int, default=100)
    args = ap.parse_args()
    data = load_longmemeval(args.data)
    dev, _ = stratified_split(data, args.dev_size)
    emb = load_embedding_cache(args.embeddings)
    enc = DenseEncoder(args.model, args.vocab, max_len=128)
    agent = ScoutAgent(dev, emb, enc, plans_path=args.plans, out_dir=args.out)
    agent.run()
    print(json.dumps(agent.archive(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

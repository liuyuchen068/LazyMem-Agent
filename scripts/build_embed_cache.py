"""Build the content-addressed embedding cache for all LongMemEval turns."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.data import load_longmemeval, turn_records
from lazymem.dense import DenseEncoder, build_embedding_cache, cache_stats
from lazymem.tokenization import count_tokens


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/longmemeval_s_cleaned.json")
    ap.add_argument("--model", default="models/bge_micro/model_quantized.onnx")
    ap.add_argument("--vocab", default="models/bge_micro/vocab.txt")
    ap.add_argument("--out", default="cache/longmemeval_bge_micro.npz")
    ap.add_argument("--max-len", type=int, default=128)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    data = load_longmemeval(args.data)
    if args.limit:
        data = data[: args.limit]
    texts = [t["text"] for q in data for t in turn_records(q)]
    print("turns:", len(texts), "unique contents:", len(set(texts)))
    enc = DenseEncoder(args.model, args.vocab, max_len=args.max_len)
    build_embedding_cache(texts, enc, args.out)
    stats = cache_stats(args.out)
    stats["n_turns"] = len(texts)
    stats["unique_texts"] = len(set(texts))
    stats["approx_embedding_tokens"] = sum(count_tokens(t) for t in texts)
    Path(args.out).with_suffix(".json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()

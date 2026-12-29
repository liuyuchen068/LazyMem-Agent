"""Cache local-LLM search plans for every LongMemEval question."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.data import load_longmemeval
from lazymem.llm import LocalChat, plan_queries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/longmemeval_s_cleaned.json")
    ap.add_argument("--out", default="cache/plans_qwen2.5_3b.jsonl")
    ap.add_argument("--base", default="http://127.0.0.1:8081")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    data = load_longmemeval(args.data)
    if args.limit:
        data = data[: args.limit]
    path = Path(args.out)
    done = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done[r["question_id"]] = r
    llm = LocalChat(base_url=args.base)
    with open(path, "a", encoding="utf-8") as f:
        for i, q in enumerate(data):
            if q["question_id"] in done:
                continue
            p = plan_queries(llm, q["question"])
            rec = {"question_id": q["question_id"], **p}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if (i + 1) % 25 == 0:
                print(i + 1, len(data), flush=True)
    print("done", len(data))


if __name__ == "__main__":
    main()

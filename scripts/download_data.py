"""Download the two public benchmarks used in this study."""
from __future__ import annotations

import argparse
import ssl
import urllib.request
from pathlib import Path

URLS = {
    "longmemeval_s_cleaned.json": "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_s_cleaned.json",
    "longmemeval_oracle.json": "https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned/resolve/main/longmemeval_oracle.json",
    "locomo10.json": "https://raw.githubusercontent.com/snap-research/locomo/main/data/locomo10.json",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    ctx = ssl.create_default_context()
    for name, url in URLS.items():
        if args.only and args.only not in name:
            continue
        dest = out / name
        if dest.exists() and dest.stat().st_size > 1000:
            print("exists", dest, dest.stat().st_size)
            continue
        print("downloading", name)
        req = urllib.request.Request(url, headers={"User-Agent": "lazymem-research/1.0"})
        with urllib.request.urlopen(req, timeout=120, context=ctx) as r, open(dest, "wb") as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
        print("saved", dest, dest.stat().st_size)


if __name__ == "__main__":
    main()

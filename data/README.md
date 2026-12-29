# Data

This directory is intentionally empty of benchmark data in the git repository.

Run:

```bash
python scripts/download_data.py --out data
```

Expected files:

- `longmemeval_s_cleaned.json` — LongMemEval-S, 500 questions (about 277 MB)
- `longmemeval_oracle.json` — oracle evidence subset (about 15 MB)
- `locomo10.json` — LoCoMo 10 conversations (about 2.8 MB)

LongMemEval: https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned  
LoCoMo: https://github.com/snap-research/locomo

Both are used here for non-commercial research; cite the original papers.

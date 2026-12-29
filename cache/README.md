# Cache

Large generated caches are not committed (`.npz`). They can be rebuilt with
`scripts/build_embed_cache.py` and `scripts/build_plan_cache.py`.

The small `splits.json` (dev/test/held-out QA question ids) and the planner
cache are included so the reported split is reproducible.

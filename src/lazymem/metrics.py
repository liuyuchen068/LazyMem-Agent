"""Retrieval and answer metrics, bootstrap confidence intervals and paired tests."""
from __future__ import annotations

import math
import re
import statistics
from collections import Counter
from typing import Iterable

from scipy import stats

from .tokenization import STOP, tokenize

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "hundred": 100,
    "once": 1, "twice": 2,
}
ABSTAIN_RE = re.compile(
    r"(not mentioned|did not mention|does not mention|no information|not enough|insufficient|"
    r"cannot (?:find|answer)|don't know|do not know|unknown|never (?:mentioned|said)|no record|none provided)",
    re.I,
)


def normalize(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[\u2018\u2019\u201c\u201d]", "'", s)
    s = re.sub(r"[^a-z0-9:'\s]", " ", s)
    return " ".join(s.split())


def numbers(s: str) -> set[int]:
    out = set()
    for tok in re.findall(r"\d+(?:[.,]\d+)?", s):
        try:
            out.add(int(float(tok.replace(",", ""))))
        except Exception:
            pass
    for w in normalize(s).split():
        if w in NUMBER_WORDS:
            out.add(NUMBER_WORDS[w])
    return out


def content_tokens(s: str) -> set[str]:
    return set(t for t in tokenize(s) if t not in {"not", "no"} and len(t) > 1)


def rule_correct(reference: str, hypothesis: str) -> bool:
    reference, hypothesis = str(reference), str(hypothesis)
    ref, hyp = normalize(reference), normalize(hypothesis)
    if ABSTAIN_RE.search(reference):
        return bool(ABSTAIN_RE.search(hypothesis))
    if not hyp:
        return False
    if hyp in ref or ref in hyp:
        return True
    rn, hn = numbers(reference), numbers(hypothesis)
    if rn and rn != hn:
        # a superset is acceptable for multi-part answers
        if not rn.issubset(hn):
            return False
    if rn and rn == hn:
        # numeric/time answers (e.g. 25 minutes 50 seconds vs 25:50)
        return True
    rt, ht = content_tokens(reference), content_tokens(hypothesis)
    if rt and ht:
        overlap = len(rt & ht)
        if overlap / max(1, len(rt)) >= 0.75:
            return True
        f1 = 2 * overlap / max(1, len(rt) + len(ht))
        if f1 >= 0.72:
            return True
    return False


def token_f1(reference: str, hypothesis: str) -> float:
    reference, hypothesis = str(reference), str(hypothesis)
    ref, hyp = Counter(tokenize(reference)), Counter(tokenize(hypothesis))
    if not ref or not hyp:
        return float(ref == hyp)
    common = sum((ref & hyp).values())
    p = common / sum(hyp.values())
    r = common / sum(ref.values())
    return 0.0 if p + r == 0 else 2 * p * r / (p + r)


def bootstrap_ci(values: Iterable[float], n_boot: int = 2000, seed: int = 2026, alpha: float = 0.05):
    vals = [float(v) for v in values if v is not None]
    if not vals:
        return (None, None, None)
    rng = __import__("random").Random(seed)
    means = []
    for _ in range(n_boot):
        means.append(sum(vals[rng.randrange(len(vals))] for _ in range(len(vals))) / len(vals))
    means.sort()
    lo = means[int(alpha / 2 * n_boot)]
    hi = means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return statistics.mean(vals), lo, hi


def paired_permutation(before: list[float], after: list[float], n_perm: int = 5000, seed: int = 2026):
    diffs = [b - a for a, b in zip(before, after) if a is not None and b is not None]
    if not diffs:
        return {"n": 0, "mean_delta": None, "p_two_sided": None}
    rng = __import__("random").Random(seed)
    obs = statistics.mean(diffs)
    extreme = 0
    for _ in range(n_perm):
        total = 0
        for d in diffs:
            total += d if rng.random() < 0.5 else -d
        if abs(total / len(diffs)) >= abs(obs) - 1e-12:
            extreme += 1
    return {"n": len(diffs), "mean_delta": obs, "p_two_sided": (extreme + 1) / (n_perm + 1)}


def mcnemar_exact(a: list[bool], b: list[bool]) -> dict:
    """Exact two-sided McNemar for paired binary correctness."""
    n01 = sum((not x) and y for x, y in zip(a, b))
    n10 = sum(x and (not y) for x, y in zip(a, b))
    if n01 + n10 == 0:
        return {"n01": n01, "n10": n10, "p": 1.0}
    p = min(1.0, 2 * stats.binom.cdf(min(n01, n10), n01 + n10, 0.5))
    return {"n01": n01, "n10": n10, "p": float(p)}


def summarize(rows: list[dict], fields: list[str]) -> dict:
    out = {}
    for f in fields:
        vals = [r[f] for r in rows if r.get(f) is not None]
        if not vals:
            out[f] = None
            continue
        out[f] = statistics.mean(vals)
        out[f + "_ci"] = bootstrap_ci(vals)[1:]
    return out

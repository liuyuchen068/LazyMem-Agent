"""Dataset adapters and deterministic train/test splits."""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from .tokenization import norm_date


def load_longmemeval(path: str | Path) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def stratified_split(data: list[dict], dev_size: int = 100, seed: int = 2026) -> tuple[list[dict], list[dict]]:
    """Question-type-stratified split, deterministic for a fixed seed."""
    rng = random.Random(seed)
    by = defaultdict(list)
    for q in data:
        by[q["question_type"]].append(q)
    dev, test = [], []
    for k in sorted(by):
        arr = list(by[k])
        rng.shuffle(arr)
        take = max(1, round(dev_size * len(arr) / len(data)))
        dev.extend(arr[:take])
        test.extend(arr[take:])
    # trim/borrow deterministically to exact dev_size
    all_items = sorted(dev + test, key=lambda x: x["question_id"])
    # use a stable random order only to adjust the count
    rng2 = random.Random(seed + 1)
    rng2.shuffle(all_items)
    if len(dev) > dev_size:
        keep = set(x["question_id"] for x in dev[:dev_size])
        dev = [x for x in data if x["question_id"] in keep]
    elif len(dev) < dev_size:
        need = dev_size - len(dev)
        add = [x for x in test if x["question_id"] not in {y["question_id"] for y in dev}]
        rng2.shuffle(add)
        extra = set(x["question_id"] for x in add[:need])
        dev = [x for x in data if x["question_id"] in ({y["question_id"] for y in dev} | extra)]
    dev_ids = {x["question_id"] for x in dev}
    test = [x for x in data if x["question_id"] not in dev_ids]
    return dev, test


def turn_records(q: dict) -> list[dict]:
    """Flatten one LongMemEval history into immutable turn records."""
    rows = []
    for si, (session, date) in enumerate(zip(q["haystack_sessions"], q["haystack_dates"])):
        d = norm_date(date)
        for ti, turn in enumerate(session):
            rows.append({
                "session": si,
                "turn": ti,
                "date": d,
                "role": turn.get("role", "user"),
                "text": turn.get("content", ""),
                "has_answer": bool(turn.get("has_answer", False)),
                "id": f"S{si}:T{ti}",
            })
    return rows


def load_locomo(path: str | Path, max_examples: int | None = None) -> list[dict]:
    """Normalize LoCoMo into the same session/turn schema as LongMemEval."""
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    out = []
    for sample in raw:
        conv = sample["conversation"]
        sessions, dates = [], []
        keys = sorted(
            [k for k in conv if k.startswith("session_") and k[8:].isdigit()],
            key=lambda k: int(k.split("_")[1]),
        )
        for k in keys:
            sess = []
            for turn in conv[k]:
                sess.append({
                    "role": "user" if turn.get("speaker") == conv.get("speaker_a") else "assistant",
                    "speaker": turn.get("speaker"),
                    "content": turn.get("text", ""),
                    "dia_id": turn.get("dia_id"),
                })
            sessions.append(sess)
            dates.append(conv.get(k + "_date_time", ""))
        qa = []
        for item in sample.get("qa", []):
            ev = item.get("evidence") or []
            if isinstance(ev, str):
                ev = [ev]
            qa.append({
                "question": item.get("question", ""),
                "answer": item.get("answer", ""),
                "evidence": ev,
                "category": int(item.get("category", 0)),
            })
        out.append({
            "sample_id": sample.get("sample_id"),
            "sessions": sessions,
            "dates": dates,
            "qa": qa,
            "speaker_a": conv.get("speaker_a"),
            "speaker_b": conv.get("speaker_b"),
        })
    if max_examples:
        out = out[:max_examples]
    return out

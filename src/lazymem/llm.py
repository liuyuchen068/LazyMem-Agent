"""Small local-LLM client used for query planning, answering and judging.

This is an OpenAI-compatible client pointed at a local llama.cpp server.  The
memory construction path never calls it.  Every call is logged so the token
ledger can include planner overhead.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

import requests

from .tokenization import count_tokens


class LLMError(RuntimeError):
    pass


class LocalChat:
    def __init__(self, base_url: str | None = None, model: str = "qwen2.5-3b-instruct-q4_k_m", timeout: int = 180):
        self.base_url = (base_url or os.environ.get("LAZYMEM_LLM_BASE", "http://127.0.0.1:8081")).rstrip("/")
        self.model = model
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]], max_tokens: int = 80, temperature: float = 0.0,
             stop: list[str] | None = None) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": 0.9 if temperature else 1.0,
            "seed": 2026,
            "stream": False,
        }
        if stop:
            payload["stop"] = stop
        t0 = time.time()
        last_err = None
        for attempt in range(3):
            try:
                r = requests.post(self.base_url + "/v1/chat/completions", json=payload, timeout=self.timeout)
                r.raise_for_status()
                obj = r.json()
                return {
                    "content": obj["choices"][0]["message"]["content"],
                    "usage": obj.get("usage", {}),
                    "latency_s": time.time() - t0,
                    "raw": obj,
                }
            except Exception as e:  # pragma: no cover - transport retry
                last_err = e
                time.sleep(1.5 * (attempt + 1))
        raise LLMError(str(last_err))


PLANNER_SYSTEM = """You are a search-query planner for a long-term memory agent.
Rewrite the user's question into at most 4 short, distinct search queries that would find every relevant fact in the conversation history.
Rules:
- Use synonyms, concrete objects, dates, names and quantities.
- For counting questions, write one query for each kind of mention.
- For preference questions, search for the underlying preference.
- Never answer, invent facts, or number the output. One query per line. No duplicates.
Question: How many musical instruments do I own?
Queries:
musical instruments I own
guitar piano violin instruments purchased
instrument collection and music hobby
Question: Can you recommend a restaurant for tonight?
Queries:
restaurant recommendation
favorite cuisine and disliked food
dietary restrictions and dining preferences
Question: How many days passed between my museum visit and the tennis match?
Queries:
museum visit date
tennis match date
"""

READER_SYSTEM = """You are a careful long-term memory assistant. Answer the question using ONLY the evidence below. The evidence is a timestamped raw conversation; use dates for temporal reasoning and include exact names, numbers and units. If the evidence does not contain the answer, reply exactly: Not mentioned. Answer in at most two sentences."""


def parse_plan(text: str, max_queries: int = 4) -> list[str]:
    out, seen = [], set()
    for line in text.splitlines():
        line = line.strip().strip("-*•").strip()
        line = line.replace("Queries:", "").strip()
        if not line or line.endswith(":") and len(line) < 30:
            continue
        if line.lower().startswith("question:"):
            continue
        if len(line.split()) < 2:
            continue
        key = line.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(line[:220])
        if len(out) >= max_queries:
            break
    return out


def plan_queries(llm: LocalChat, question: str, max_queries: int = 4, max_new_tokens: int = 72) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM},
        {"role": "user", "content": question},
    ]
    res = llm.chat(messages, max_tokens=max_new_tokens, temperature=0.15)
    prompt_text = PLANNER_SYSTEM + "\n" + question
    return {
        "queries": parse_plan(res["content"], max_queries),
        "raw": res["content"],
        "planner_prompt": prompt_text,
        "planner_output": res["content"],
        "planner_input_tokens": count_tokens(prompt_text),
        "planner_output_tokens": count_tokens(res["content"]),
        "latency_s": res["latency_s"],
    }


def answer_question(llm: LocalChat, question: str, pack: str, question_date: str = "", max_new_tokens: int = 48) -> dict[str, Any]:
    evidence = pack if pack.strip() else "(no evidence retrieved)"
    user = (
        f"Question date: {question_date or 'unknown'}\n\n"
        f"Evidence:\n{evidence}\n\n"
        f"Question: {question}\n"
        "Answer:"
    )
    messages = [
        {"role": "system", "content": READER_SYSTEM},
        {"role": "user", "content": user},
    ]
    res = llm.chat(messages, max_tokens=max_new_tokens, temperature=0.0)
    input_text = READER_SYSTEM + "\n" + user
    return {
        "answer": res["content"].strip(),
        "reader_input_tokens": count_tokens(input_text),
        "reader_output_tokens": count_tokens(res["content"]),
        "latency_s": res["latency_s"],
        "raw": res["content"],
    }


JUDGE_SYSTEM = """You are a strict grader. Compare the hypothesis with the reference answer for the question.
Rules:
1. If the reference states a factual answer and the hypothesis says "not mentioned", "unknown", or "no information", output NO.
2. If the reference says the information was not mentioned, output YES only if the hypothesis also says it was not mentioned.
3. Names, numbers, dates and directions must match. A hypothesis that adds a wrong extra fact is incorrect.
4. Otherwise accept a paraphrase or a more verbose statement that contains the reference fact.
Output only YES or NO."""


def judge_answer(llm: LocalChat, question: str, reference: str, hypothesis: str) -> dict[str, Any]:
    from .metrics import ABSTAIN_RE
    user = f"Question: {question}\nReference: {reference}\nHypothesis: {hypothesis}\nOutput YES or NO only."
    res = llm.chat([
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": user},
    ], max_tokens=4, temperature=0.0)
    txt = res["content"].strip().lower()
    yes = txt.startswith("yes") or " yes" in txt
    ref_abstain = bool(ABSTAIN_RE.search(str(reference)))
    hyp_abstain = bool(ABSTAIN_RE.search(str(hypothesis)))
    if ref_abstain:
        yes = yes and hyp_abstain
    elif hyp_abstain:
        yes = False
    return {"correct": bool(yes), "judge_raw": res["content"].strip(), "judge_input_tokens": count_tokens(JUDGE_SYSTEM + user), "latency_s": res["latency_s"]}

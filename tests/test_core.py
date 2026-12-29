import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.metrics import rule_correct, mcnemar_exact, token_f1
from lazymem.llm import parse_plan
from lazymem.retrieval import _query_cues, render_pack
from lazymem.tokenization import count_tokens, norm_date, tokenize


def test_rule_correct_basic():
    assert rule_correct("Johnson", "Your last name was Johnson.")
    assert rule_correct("4 hours", "It took 4 hours.")
    assert not rule_correct("Target", "You redeemed it last Sunday.")
    assert rule_correct("You did not mention this information.", "Not mentioned.")


def test_numeric_guard():
    assert not rule_correct("8 days", "It took 5 days.")
    assert rule_correct("25 minutes and 50 seconds", "25:50")


def test_tokenizer_and_dates():
    assert tokenize("What is my cat's name?") == ["cat's", "name"]
    assert norm_date("2023/5/9 (Tue) 12:00") == "2023-05-09"
    assert count_tokens("hello") >= 1


def test_cues():
    assert _query_cues("How many projects have I led?")["multi"]
    assert _query_cues("Can you recommend a restaurant?")["preference"]
    assert _query_cues("What did you say about my bike?")["assistant"]


def test_plan_parse_dedup():
    txt = "a b\nA b\n\nc d\n- e f"
    assert parse_plan(txt) == ["a b", "c d", "e f"]


def test_mcnemar():
    r = mcnemar_exact([False, False, True, True], [True, False, True, True])
    assert r["n01"] == 1 and r["n10"] == 0
    assert 0 < r["p"] <= 1


def test_render_pack_grouping():
    turns = [
        {"session": 0, "turn": 0, "date": "2023-01-01", "role": "user", "text": "a"},
        {"session": 0, "turn": 1, "date": "2023-01-01", "role": "assistant", "text": "b"},
    ]
    pack = render_pack([0, 1], turns)
    assert pack == "[2023-01-01]\nUser: a\nAssistant: b"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)

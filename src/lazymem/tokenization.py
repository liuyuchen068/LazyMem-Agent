"""Tokenization, normalization and exact token accounting utilities."""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

import tiktoken

DATE_RE = re.compile(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})")
TOK_RE = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")

STOP = set("""a an the and or but if then else of to in on at for with without from by
about as into through during before after above below between out off over under again
further once here there when where why how all any both each few more most other some
such no nor not only own same so than too very s t can will just don should now i me my
mine myself we our ours ourselves you your yours yourself yourselves he him his himself
she her hers herself it its itself they them their theirs themselves what which who whom
this that these those am is are was were be been being have has had having do does did
doing would could ought i'm i've i'll i'd you're you've you'll you'd he's she's it's
we're we've they're""".split())


@lru_cache(maxsize=1)
def _enc():
    return tiktoken.get_encoding("o200k_base")


def count_tokens(text: str) -> int:
    """Exact o200k_base count (GPT-4.1 / GPT-4o family tokenizer)."""
    return len(_enc().encode(text, disallowed_special=()))


def norm_date(s: str) -> str:
    m = DATE_RE.search(s or "")
    if not m:
        return s or ""
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


def tokenize(text: str, drop_stop: bool = True) -> list[str]:
    ws = TOK_RE.findall(text.lower())
    if drop_stop:
        ws = [w for w in ws if w not in STOP and len(w) > 1]
    return ws


def clean_text(text: str) -> str:
    return " ".join(str(text).split())


def bert_clean(text: str) -> list[str]:
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"[\u0000-\u0008\u000b\u000c\u000e-\u001f]", " ", text)
    out = []
    for ch in text:
        if ch.isspace():
            out.append(" ")
        elif ch.isalnum():
            out.append(ch)
        else:
            out.append(" " + ch + " ")
    return "".join(out).split()

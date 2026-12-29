"""Local, non-generative dense indexing (bge-micro-v2 / ONNX) with a content-addressed cache.

The cache is keyed by SHA-1 of the immutable turn text.  Duplicate turns across
LongMemEval histories therefore share one vector.  No hosted LLM or embedding
API is used.
"""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Iterable

import numpy as np

from .tokenization import bert_clean

try:
    import onnxruntime as ort
except Exception:  # pragma: no cover
    ort = None


class BertTokenizer:
    def __init__(self, vocab_path: str | Path, max_len: int = 128):
        self.vocab: dict[str, int] = {}
        with open(vocab_path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                self.vocab[line.rstrip("\n")] = i
        self.max_len = max_len
        self.cls = self.vocab.get("[CLS]", 101)
        self.sep = self.vocab.get("[SEP]", 102)
        self.pad = self.vocab.get("[PAD]", 0)
        self.unk = self.vocab.get("[UNK]", 100)

    def _wordpiece(self, tok: str) -> list[int]:
        if tok in self.vocab:
            return [self.vocab[tok]]
        sub = []
        start = 0
        while start < len(tok):
            end = len(tok)
            found = None
            while start < end:
                piece = tok[start:end]
                if start > 0:
                    piece = "##" + piece
                if piece in self.vocab:
                    found = self.vocab[piece]
                    break
                end -= 1
            if found is None:
                return [self.unk]
            sub.append(found)
            start = end
        return sub

    def token_ids(self, text: str, max_len: int | None = None, head_tail: bool = False) -> list[int]:
        ids = [self.cls]
        for tok in bert_clean(text):
            ids.extend(self._wordpiece(tok))
        ids = ids[: max_len - 1] if max_len else ids
        if head_tail and max_len and len(ids) > max_len - 2:
            half = (max_len - 2) // 2
            ids = ids[:half] + ids[-(max_len - 2 - half):]
        ids.append(self.sep)
        return ids

    def encode(self, text: str, max_len: int | None = None, head_tail: bool = False):
        max_len = max_len or self.max_len
        ids = self.token_ids(text, max_len, head_tail=head_tail)
        mask = [1] * len(ids)
        tt = [0] * len(ids)
        pad = max_len - len(ids)
        return ids + [self.pad] * pad, mask + [0] * pad, tt + [0] * pad


class DenseEncoder:
    def __init__(
        self,
        model_path: str | Path,
        vocab_path: str | Path,
        max_len: int = 128,
        query_instruction: str = "Represent this sentence for searching relevant passages: ",
        threads: int = 10,
    ):
        if ort is None:
            raise ImportError("onnxruntime is required for dense retrieval")
        self.tok = BertTokenizer(vocab_path, max_len)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = threads
        opts.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(str(model_path), sess_options=opts, providers=["CPUExecutionProvider"])
        self.max_len = max_len
        self.query_instruction = query_instruction

    def encode(self, texts: Iterable[str], batch_size: int = 64, is_query: bool = False) -> np.ndarray:
        texts = [texts] if isinstance(texts, str) else list(texts)
        if is_query:
            texts = [self.query_instruction + t for t in texts]
        out = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            arr = [self.tok.encode(t, self.max_len, head_tail=not is_query) for t in batch]
            ids = np.asarray([a[0] for a in arr], dtype=np.int64)
            mask = np.asarray([a[1] for a in arr], dtype=np.int64)
            tt = np.asarray([a[2] for a in arr], dtype=np.int64)
            h = self.sess.run(None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": tt})[0]
            cls = h[:, 0, :]
            cls = cls / np.maximum(np.linalg.norm(cls, axis=1, keepdims=True), 1e-12)
            out.append(cls.astype(np.float32))
        return np.vstack(out)


def content_hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def build_embedding_cache(
    texts: Iterable[str],
    encoder: DenseEncoder,
    out_path: str | Path,
    log=print,
) -> dict[str, np.ndarray]:
    """Embed unique texts only and store an uncompressed .npz cache."""
    uniq: dict[str, str] = {}
    for t in texts:
        h = content_hash(t)
        if h not in uniq:
            uniq[h] = t
    log(f"unique texts: {len(uniq)}")
    hashes = list(uniq)
    start = time.time()
    vectors = []
    batch, bs = [], 128
    for i, h in enumerate(hashes):
        batch.append(uniq[h])
        if len(batch) == bs:
            vectors.append(encoder.encode(batch, batch_size=32))
            batch = []
            if (i + 1) % 4096 == 0:
                log(f"embedded {i + 1}/{len(hashes)}  {time.time() - start:.1f}s")
    if batch:
        vectors.append(encoder.encode(batch, batch_size=32))
    mat = np.vstack(vectors).astype(np.float32)
    arr_hashes = np.asarray(hashes)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    np.savez(out_path, hashes=arr_hashes, vectors=mat)
    log(f"saved cache {out_path}: {mat.shape} in {time.time() - start:.1f}s")
    return dict(zip(hashes, mat))


def load_embedding_cache(path: str | Path) -> dict[str, np.ndarray]:
    z = np.load(path, allow_pickle=False)
    return dict(zip(z["hashes"].tolist(), z["vectors"]))


def cache_stats(path: str | Path) -> dict:
    z = np.load(path)
    return {"n_vectors": int(z["vectors"].shape[0]), "dim": int(z["vectors"].shape[1])}

"""Read-only comparison of the root and docs deck/speech copies."""
from __future__ import annotations

import hashlib
from pathlib import Path

from docx import Document
from pptx import Presentation

ROOT = Path(r"D:\deepseek")
DOCS = ROOT / "LazyMem-Agent" / "docs"
PPT_NAME = "汇报_LazyMem-SCOUT.pptx"
DOCX_NAME = "汇报讲稿_LazyMem-SCOUT.docx"


def summarize_ppt(label: str, path: Path) -> list[str]:
    prs = Presentation(path)
    print(f"== {label}: {path} ({path.stat().st_size} bytes, {len(prs.slides)} slides)")
    texts = []
    for i, slide in enumerate(prs.slides, 1):
        shape_texts = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        joined = "\n".join(shape_texts)
        texts.append(joined)
        compact = " / ".join(t.replace("\n", " | ")[:60] for t in shape_texts[:4])
        pics = sum(1 for sh in slide.shapes if sh.shape_type == 13)
        charts = sum(1 for sh in slide.shapes if sh.has_chart)
        print(f"{i:02d} shapes={len(slide.shapes):2d} pics={pics} charts={charts} notes={len(slide.notes_slide.notes_text_frame.text):4d} :: {compact}")
    return texts


def summarize_docx(label: str, path: Path) -> list[str]:
    doc = Document(path)
    print(f"== {label}: {path} ({path.stat().st_size} bytes, {len(doc.paragraphs)} paragraphs)")
    texts = [p.text for p in doc.paragraphs if p.text.strip()]
    for t in texts[:8]:
        print("   ", t[:120])
    return texts


def main() -> None:
    root_texts = summarize_ppt("root", ROOT / PPT_NAME)
    doc_texts = summarize_ppt("docs", DOCS / PPT_NAME)
    print("slide count root/docs:", len(root_texts), len(doc_texts))
    for i, (a, b) in enumerate(zip(root_texts, doc_texts), 1):
        if a != b:
            ah = hashlib.sha256(a.encode("utf-8")).hexdigest()[:10]
            bh = hashlib.sha256(b.encode("utf-8")).hexdigest()[:10]
            print(f"DIFF slide {i}: root={ah} docs={bh}")
    root_doc = summarize_docx("root", ROOT / DOCX_NAME)
    doc_doc = summarize_docx("docs", DOCS / DOCX_NAME)
    print("docx text equal:", root_doc == doc_doc, "paras", len(root_doc), len(doc_doc))


if __name__ == "__main__":
    main()

"""Compare root and docs decks slide-by-slide, ignoring footer page numbers."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pptx import Presentation

ROOT = Path(r"D:\deepseek")
DOCS = ROOT / "LazyMem-Agent" / "docs"
PPT_NAME = "汇报_LazyMem-SCOUT.pptx"
OUT = ROOT / "LazyMem-Agent" / "results" / "root_docs_diff.txt"


def norm_slide(slide) -> list[str]:
    out = []
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        text = sh.text_frame.text.strip()
        if not text:
            continue
        if text.isdigit():
            continue
        out.append(text)
    return out


def main() -> None:
    root = Presentation(ROOT / PPT_NAME)
    docs = Presentation(DOCS / PPT_NAME)
    rslides = [norm_slide(s) for s in root.slides]
    dslides = [norm_slide(s) for s in docs.slides]
    lines = []
    for i, r in enumerate(rslides, 1):
        rset = set(r)
        best = max(range(len(dslides)), key=lambda j: len(rset & set(dslides[j])))
        d = dslides[best]
        overlap = len(rset & set(d))
        union = len(rset | set(d))
        lines.append(
            f"root slide {i} ~ docs slide {best + 1}: jaccard={overlap / max(1, union):.3f} "
            f"root_shapes={len(r)} docs_shapes={len(d)}"
        )
        lines.append(f"  root title: {r[0][:80] if r else ''}")
        lines.append(f"  docs title: {d[0][:80] if d else ''}")
        only_r = [x for x in r if x not in set(d)]
        only_d = [x for x in d if x not in rset]
        if only_r:
            lines.append("  only root: " + " || ".join(x.replace("\n", " / ")[:160] for x in only_r[:4]))
        if only_d:
            lines.append("  only docs: " + " || ".join(x.replace("\n", " / ")[:160] for x in only_d[:4]))
    lines.append("")
    lines.append("root notes lengths: " + ", ".join(str(len(s.notes_slide.notes_text_frame.text)) for s in root.slides))
    lines.append("docs notes lengths: " + ", ".join(str(len(s.notes_slide.notes_text_frame.text)) for s in docs.slides))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

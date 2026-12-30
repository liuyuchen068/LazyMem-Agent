"""Rebuild the hand-edited root deck for the 18-page version.

The root presentation keeps its first seven slides (cover with real name, task
statement image, AI problem, customized 解题要求, math, LazyMem, SCOUT).  The
remaining slides are taken from the regenerated docs deck, which now contains
the nine-round detail and evaluation-metric pages and the plain-language
"why this design" page.  Speaker notes and page footers are re-applied from
the canonical speech script.
"""
from __future__ import annotations

import copy
import shutil
import sys
from datetime import datetime
from pathlib import Path

from pptx import Presentation

ROOT = Path(r"D:\deepseek")
PROJECT = ROOT / "LazyMem-Agent"
ROOT_PPT = ROOT / "汇报_LazyMem-SCOUT.pptx"
DOCS_PPT = PROJECT / "docs" / "汇报_LazyMem-SCOUT.pptx"
BACKUP_DIR = PROJECT / "backup"

sys.path.insert(0, str(PROJECT / "scripts"))
from speech_content import SLIDES  # noqa: E402


def body_texts(slide) -> list[str]:
    out = []
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        text = shape.text_frame.text.strip()
        if not text or text.isdigit():
            continue
        out.append(text)
    return out


def add_slide_from(src_slide, prs):
    target = prs.slides.add_slide(prs.slide_layouts[6])
    for shape in src_slide.shapes:
        target.shapes._spTree.append(copy.deepcopy(shape.element))
    return target


def set_footer_number(slide, number: int) -> None:
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        text = shape.text_frame.text.strip()
        if not text.isdigit() or shape.top is None or shape.top < 6.9 * 914400:
            continue
        if shape.left is None or shape.left < 10.0 * 914400:
            continue
        tf = shape.text_frame
        runs = [run for par in tf.paragraphs for run in par.runs]
        if runs:
            runs[0].text = str(number)
            for run in runs[1:]:
                run.text = ""
        else:
            tf.text = str(number)
        return
    raise AssertionError("footer page-number box not found")


def set_note(slide, item: dict) -> None:
    slide.notes_slide.notes_text_frame.text = (
        f"【约 {item['seconds']} 秒】\n{item['text']}\n\n动作提示：{item['action']}"
    )


def main() -> None:
    assert len(SLIDES) == 18, len(SLIDES)
    docs = Presentation(DOCS_PPT)
    assert len(docs.slides) == 18, len(docs.slides)
    docs_text = [body_texts(slide) for slide in docs.slides]
    assert "9 轮迭代：每一轮改了什么" in "\n".join(docs_text[6])
    assert "怎么评价：三个指标，和迭代的进展" in "\n".join(docs_text[7])
    assert "模型分工：不同任务，用不同模型" in "\n".join(docs_text[8])
    assert "检索怎么工作：写入全存，查询两路找" in "\n".join(docs_text[9])
    assert "为什么这样设计：三句人话" in "\n".join(docs_text[15])

    prs = Presentation(ROOT_PPT)
    assert len(prs.slides) in (17, 19), len(prs.slides)
    before_first = [body_texts(slide) for slide in list(prs.slides)[:7]]
    assert any(shape.shape_type == 13 for shape in prs.slides[1].shapes)
    assert "刘昱辰" in "\n".join(before_first[0])
    assert "解题要求" in "\n".join(before_first[3])

    # Keep the hand-edited first seven slides; replace everything after SCOUT.
    sld_id_lst = prs.slides._sldIdLst
    for sld_id in list(sld_id_lst)[7:]:
        rel_id = sld_id.rId
        sld_id_lst.remove(sld_id)
        prs.part.drop_rel(rel_id)
    assert len(prs.slides) == 7, len(prs.slides)

    for src_slide in list(docs.slides)[6:]:
        add_slide_from(src_slide, prs)
    assert len(prs.slides) == 19, len(prs.slides)

    texts = [body_texts(slide) for slide in prs.slides]
    assert texts[:7] == before_first
    assert texts[7:] == docs_text[6:]
    assert any(shape.shape_type == 13 for shape in prs.slides[1].shapes)
    assert "9 轮迭代：每一轮改了什么" in "\n".join(texts[7])
    assert "怎么评价：三个指标，和迭代的进展" in "\n".join(texts[8])
    assert "为什么这样设计：三句人话" in "\n".join(texts[16])

    for idx, slide in enumerate(prs.slides):
        if 2 <= idx <= 17:
            set_footer_number(slide, idx)
        if idx == 1:
            continue
        item = SLIDES[0] if idx == 0 else SLIDES[idx - 1]
        set_note(slide, item)

    BACKUP_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_ppt = BACKUP_DIR / f"汇报_LazyMem-SCOUT_before_iteration_pages_{stamp}.pptx"
    shutil.copy2(ROOT_PPT, backup_ppt)
    prs.save(ROOT_PPT)

    print("updated", ROOT_PPT, "slides", 19)
    print("backup", backup_ppt)


if __name__ == "__main__":
    main()

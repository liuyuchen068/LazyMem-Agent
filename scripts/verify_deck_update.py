"""Verify the expanded docs deck and speaking script."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[1]
PPT = ROOT / "docs" / "汇报_LazyMem-SCOUT.pptx"
DOCX = ROOT / "docs" / "汇报讲稿_LazyMem-SCOUT.docx"


def slide_text(slide) -> str:
    return "\n".join(
        shape.text_frame.text
        for shape in slide.shapes
        if shape.has_text_frame and shape.text_frame.text.strip()
    )


def main() -> None:
    prs = Presentation(PPT)
    assert len(prs.slides) == 18, len(prs.slides)
    texts = [slide_text(slide) for slide in prs.slides]
    notes = [slide.notes_slide.notes_text_frame.text for slide in prs.slides]

    assert "全部 turn 原样保存" in texts[4]
    assert "9 轮迭代：每一轮改了什么" in texts[6]
    assert "LLM Planner" in texts[6] and "Dense 0.85" in texts[6] and "Neighbor=1" in texts[6]
    assert "怎么评价：三个指标，和迭代的进展" in texts[7]
    assert "规则 QA 准确率" in texts[7] and "held-out 100" in texts[7]
    assert "61.9% → 52.9%" in texts[7]
    assert "模型分工" in texts[8] and "为什么用千问" in texts[8]
    assert "检索怎么工作：写入全存，查询两路找" in texts[9]
    assert "全量保存 ≠ 全量输入" in texts[9]
    assert "turn recall" not in texts[9]
    assert "为什么这样设计：三句人话" in texts[15]
    assert "不写摘要" in texts[15] and "f 不是单射" not in texts[15]
    assert "三条命题，把算法选择讲清楚" not in "\n".join(texts)

    assert "9 轮迭代" in notes[6] and "完整九轮" in notes[6]
    assert "规则 QA" in notes[7] and "held-out 100" in notes[7]
    assert "为什么用千问" in notes[8]
    assert "全量保存不等于全量输入" in notes[9]
    assert "不用公式" in notes[15]
    assert all(n.strip() for n in notes)

    for idx in range(1, 17):
        page = str(idx + 1)
        shape_texts = [sh.text_frame.text for sh in prs.slides[idx].shapes if sh.has_text_frame]
        assert page in shape_texts, (idx + 1, page)

    doc = Document(DOCX)
    paras = "\n".join(p.text for p in doc.paragraphs)
    assert "共 18 页" in paras
    assert "第 7 页｜9 轮迭代：每一轮改了什么" in paras
    assert "第 8 页｜怎么评价：三个指标，和迭代的进展" in paras
    assert "第 9 页｜模型分工：不同任务，用不同模型" in paras
    assert "第 10 页｜检索怎么工作：写入全存，查询两路找" in paras
    assert "第 16 页｜为什么这样设计：三句人话" in paras
    assert "附：可能被追问的 13 个问题" in paras
    assert "规则 QA 准确率怎么判" in paras

    print(
        "OK docs slides=", len(prs.slides),
        "notes=", len(notes),
        "docx_paragraphs=", len(doc.paragraphs),
        "pptx_bytes=", PPT.stat().st_size,
        "docx_bytes=", DOCX.stat().st_size,
    )


if __name__ == "__main__":
    main()

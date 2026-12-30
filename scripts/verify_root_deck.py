"""Reopen and verify the hand-edited root deck plus its speech DOCX."""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

ROOT = Path(r"D:\deepseek")
ROOT_PPT = ROOT / "汇报_LazyMem-SCOUT.pptx"


def slide_text(slide) -> str:
    return "\n".join(
        shape.text_frame.text
        for shape in slide.shapes
        if shape.has_text_frame and shape.text_frame.text.strip()
    )


def footer_number(slide) -> str | None:
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        text = shape.text_frame.text.strip()
        if (
            text.isdigit()
            and shape.top is not None
            and shape.top > Inches(6.9)
            and shape.left is not None
            and shape.left > Inches(10.0)
        ):
            return text
    return None


def main() -> None:
    prs = Presentation(ROOT_PPT)
    assert len(prs.slides) == 19, len(prs.slides)
    texts = [slide_text(slide) for slide in prs.slides]
    notes = [slide.notes_slide.notes_text_frame.text for slide in prs.slides]

    assert any(shape.shape_type == 13 for shape in prs.slides[1].shapes)
    assert "刘昱辰" in texts[0]
    assert "解题要求" in texts[3]
    assert "9 轮迭代：每一轮改了什么" in texts[7]
    assert "LLM Planner" in texts[7] and "Dense 0.75" in texts[7] and "Neighbor=1" in texts[7]
    assert "怎么评价：三个指标，和迭代的进展" in texts[8]
    assert "规则 QA 准确率" in texts[8] and "held-out 100" in texts[8]
    assert "模型分工" in texts[9] and "为什么用千问" in texts[9]
    assert "检索怎么工作：写入全存，查询两路找" in texts[10]
    assert "全量保存 ≠ 全量输入" in texts[10]
    assert "turn recall" not in texts[10]
    assert "为什么这样设计：三句人话" in texts[16]
    assert "三条命题，把算法选择讲清楚" not in "\n".join(texts)

    assert "完整九轮" in notes[7]
    assert "规则 QA" in notes[8] and "held-out 100" in notes[8]
    assert "为什么用千问" in notes[9]
    assert "全量保存不等于全量输入" in notes[10]
    assert "不用公式" in notes[16]
    assert all(n.strip() for i, n in enumerate(notes) if i != 1)

    for idx in range(2, 18):
        assert footer_number(prs.slides[idx]) == str(idx), (idx, footer_number(prs.slides[idx]))
    for idx in (0, 1, 18):
        assert footer_number(prs.slides[idx]) is None

    print(
        "OK root slides=", len(prs.slides),
        "pptx_bytes=", ROOT_PPT.stat().st_size,
    )


if __name__ == "__main__":
    main()

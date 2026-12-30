"""Build the presentation speaking script (DOCX)."""
from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_word_report import BLUE, DARK, FONT, GRAY, RED, p, page_number_footer, pct
from speech_content import QA, SLIDES

ROOT = Path(__file__).resolve().parents[1]


def set_font(run, size=11, bold=False, color=DARK, italic=False):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size); run.font.bold = bold; run.font.italic = italic; run.font.color.rgb = color


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(1.9)
    sec.left_margin = Cm(2.3); sec.right_margin = Cm(2.3)
    page_number_footer(sec)
    styles = doc.styles
    styles["Normal"].font.name = FONT
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    styles["Normal"].font.size = Pt(11)

    total = sum(x["seconds"] for x in SLIDES)
    p(doc, "LazyMem-SCOUT", size=16, bold=True, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=4)
    p(doc, "汇报讲稿", size=28, bold=True, color=DARK, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    p(doc, "长期运行 LLM Agent 的高效记忆构建和查询", size=14, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    p(doc, f"共 {len(SLIDES)} 页  ·  预计 {total//60} 分 {total%60} 秒  ·  不含提问", size=12, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=24)
    p(doc, "使用说明：正文可以直接照读；【动作】是演讲时的手势或停顿提示，不用念出来。"
           "建议先在每页开头用一两秒看图，再开口；数字不要抢，宁可慢半拍。", size=10.5, color=GRAY, space_after=20)

    for i, slide in enumerate(SLIDES, start=1):
        title = doc.add_paragraph()
        title.paragraph_format.space_before = Pt(12 if i > 1 else 0)
        title.paragraph_format.space_after = Pt(1)
        r = title.add_run(f"第 {i} 页｜{slide['title']}")
        set_font(r, 14, True, BLUE)
        timep = doc.add_paragraph(); timep.paragraph_format.space_after = Pt(3)
        rr = timep.add_run(f"约 {slide['seconds']} 秒")
        set_font(rr, 9, color=GRAY, italic=True)
        body = p(doc, "", space_after=4)
        body.paragraph_format.line_spacing = 1.5
        rr = body.add_run(slide["text"]); set_font(rr, 11, color=DARK)
        note = doc.add_paragraph(); note.paragraph_format.space_after = Pt(6)
        rr = note.add_run("【动作】" + slide["action"]); set_font(rr, 9, color=GRAY, italic=True)

    doc.add_page_break()
    h = doc.add_paragraph(); r = h.add_run(f"附：可能被追问的 {len(QA)} 个问题")
    set_font(r, 15, True, BLUE)
    p(doc, "遇到不会的问题，先承认边界，再说明下一步。下面给的是回答要点，不必逐字背。", size=10, color=GRAY)
    for j, (q, a) in enumerate(QA, start=1):
        qp = doc.add_paragraph(); qp.paragraph_format.space_before = Pt(8); qp.paragraph_format.space_after = Pt(1)
        rr = qp.add_run(f"Q{j}  {q}"); set_font(rr, 11, True, RED)
        ap = p(doc, a, size=10.5, space_after=2)
        ap.paragraph_format.line_spacing = 1.35

    out = ROOT / "docs" / "汇报讲稿_LazyMem-SCOUT.docx"
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()

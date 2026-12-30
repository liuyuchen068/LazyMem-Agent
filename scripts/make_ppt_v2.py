"""A larger-type, redesigned 19-slide deck. Overwrites docs/汇报_LazyMem-SCOUT.pptx."""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results" / "final_result_summary.json").read_text(encoding="utf-8"))
FIG = ROOT / "results" / "figures"
QA, RET, TOK = S["qa"], S["retrieval"], S["tokens"]
HIST = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))

FONT = "Microsoft YaHei"
MONO = FONT
INK = RGBColor(0x12, 0x1B, 0x26)
NAVY = RGBColor(0x17, 0x3A, 0x5E)
NAVY2 = RGBColor(0x3D, 0x6A, 0x8F)
TEAL = RGBColor(0x2F, 0x5D, 0x7C)
GOLD = RGBColor(0x3D, 0x6A, 0x8F)
CORAL = RGBColor(0xB3, 0x26, 0x1E)
MUTED = RGBColor(0x5C, 0x6B, 0x7A)
SECONDARY = RGBColor(0x3D, 0x6A, 0x8F)
ACCENT_LIGHT = RGBColor(0xA9, 0xC2, 0xD6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SKY = RGBColor(0xEA, 0xF1, 0xF7)
PALE = RGBColor(0xF6, 0xF8, 0xFA)
PALE_GOLD = RGBColor(0xF2, 0xF6, 0xFA)
PALE_CORAL = RGBColor(0xFB, 0xEF, 0xEC)
PALE_GREEN = RGBColor(0xEA, 0xF1, 0xF7)
LINE = RGBColor(0xD9, 0xE2, 0xEA)


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def txt(slide, x, y, w, h, text, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
        font=FONT, valign=MSO_ANCHOR.TOP, italic=False, spacing=1.05, margin=0):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    for i, line in enumerate(str(text).split("\n")):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.line_spacing = spacing
        par.space_after = Pt(0)
        r = par.add_run(); r.text = line
        r.font.name = font; r.font.size = Pt(size); r.font.bold = bold
        r.font.italic = italic; r.font.color.rgb = color
    return box


def shape(slide, x, y, w, h, fill, line=None, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
          text=None, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT,
          valign=MSO_ANCHOR.MIDDLE, margin=0.12, font=FONT):
    shp = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line; shp.line.width = Pt(1.0)
    if radius and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = radius
        except Exception:
            pass
    if text is not None:
        tf = shp.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(margin)
        tf.margin_top = tf.margin_bottom = Inches(0.04)
        tf.vertical_anchor = valign
        for i, line_text in enumerate(str(text).split("\n")):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.alignment = align; par.space_after = Pt(0); par.line_spacing = 1.03
            r = par.add_run(); r.text = line_text
            r.font.name = font; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    return shp


def arrow(slide, x, y, w=0.3, h=0.3, color=MUTED):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = color; shp.line.fill.background()
    return shp


def line(slide, x, y, w, color=LINE, height=0.015):
    shape(slide, x, y, w, height, color, kind=MSO_SHAPE.RECTANGLE)


def footer(slide, page):
    line(slide, 0.55, 7.05, 12.25, color=RGBColor(0xE6, 0xEC, 0xF2), height=0.012)
    txt(slide, 0.55, 7.13, 8.6, 0.25, "LazyMem-SCOUT  ·  github.com/liuyuchen068/LazyMem-Agent",
        size=11, color=MUTED)
    txt(slide, 12.15, 7.11, 0.65, 0.25, str(page), size=12, color=MUTED, align=PP_ALIGN.RIGHT)


def header(slide, part, title, page):
    txt(slide, 0.55, 0.25, 9.6, 0.28, part, size=13.5, bold=True, color=GOLD)
    txt(slide, 0.55, 0.62, 12.2, 0.65, title, size=32, bold=True, color=INK, font=FONT)
    line(slide, 0.55, 1.33, 12.25)
    footer(slide, page)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_chart(slide, x, y, w, h, cats, series, colors, ymin=0, ymax=1, fmt="0.00",
              legend=True, num_fmt="0.00", ytitle=None, label_position=XL_LABEL_POSITION.ABOVE,
              labels=True):
    data = CategoryChartData()
    data.categories = cats
    for name, vals in series:
        data.add_series(name, vals)
    gf = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), data)
    ch = gf.chart
    ch.has_title = False
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(14); ch.legend.font.name = FONT
    ch.font.name = FONT; ch.font.size = Pt(14); ch.font.color.rgb = INK
    ch.value_axis.minimum_scale = ymin; ch.value_axis.maximum_scale = ymax
    ch.value_axis.tick_labels.font.size = Pt(13)
    ch.value_axis.tick_labels.font.name = FONT
    ch.category_axis.tick_labels.font.size = Pt(13)
    ch.category_axis.tick_labels.font.name = FONT
    ch.plots[0].has_data_labels = labels
    if labels:
        p = ch.plots[0]
        dl = p.data_labels
        dl.number_format = num_fmt
        dl.number_format_is_linked = False
        dl.position = label_position
        dl.font.size = Pt(11)
        dl.font.name = FONT
    for i, ser in enumerate(ch.series):
        ser.format.line.color.rgb = colors[i]
        ser.format.line.width = Pt(2.3)
        ser.marker.style = 8
        ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = colors[i]
        ser.marker.format.line.color.rgb = colors[i]
    ch.value_axis.has_major_gridlines = True
    ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xE6, 0xEC, 0xF2)
    return ch


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ============ 1 cover ============
    s = prs.slides.add_slide(blank)
    shape(s, 0, 0, 13.333, 7.5, RGBColor(0x0B, 0x1F, 0x33), kind=MSO_SHAPE.RECTANGLE)
    # quiet decorative geometry
    shape(s, 9.7, -1.2, 4.6, 4.6, RGBColor(0x10, 0x2D, 0x47), kind=MSO_SHAPE.OVAL)
    shape(s, 11.3, 2.2, 2.9, 2.9, RGBColor(0x13, 0x36, 0x52), kind=MSO_SHAPE.OVAL)
    shape(s, 0, 0, 13.333, 0.09, ACCENT_LIGHT, kind=MSO_SHAPE.RECTANGLE)
    txt(s, 0.8, 0.75, 8.0, 0.35, "人工智能与数学  ·  研究汇报", size=16, bold=True, color=ACCENT_LIGHT)
    shape(s, 0.82, 1.48, 0.08, 2.0, ACCENT_LIGHT, kind=MSO_SHAPE.RECTANGLE)
    txt(s, 1.12, 1.38, 11.3, 1.8, "长期运行 AI Agent 的\n高效记忆构建和查询", size=42, bold=True,
        color=WHITE, font=FONT, spacing=1.02)
    txt(s, 1.15, 3.38, 10.5, 0.45, "LazyMem-SCOUT", size=24, bold=True, color=ACCENT_LIGHT)
    txt(s, 1.15, 3.9, 11.2, 0.45, "从「写前压缩」到「查询时证据预算分配」", size=20, color=RGBColor(0xD7, 0xE3, 0xEC))
    # three tiny stat pills
    data = [("0", "写入 LLM token"), ("1,268", "查询预算"), ("9", "轮迭代")]
    for i, (num, lab) in enumerate(data):
        x = 1.15 + i * 2.65
        shape(s, x, 5.0, 2.3, 1.05, RGBColor(0x12, 0x30, 0x4B), line=RGBColor(0x24, 0x4B, 0x66), margin=0.1)
        txt(s, x + 0.16, 5.12, 1.75, 0.45, num, size=23, bold=True, color=ACCENT_LIGHT)
        txt(s, x + 0.16, 5.55, 2.0, 0.25, lab, size=12.5, color=RGBColor(0xBA, 0xCB, 0xD8))
    txt(s, 1.15, 6.55, 10.7, 0.3, "汇报人：liuyuchen068     2026 年 12 月 29 日", size=14.5, color=RGBColor(0xD7, 0xE3, 0xEC))
    txt(s, 1.15, 6.92, 10.7, 0.3, "github.com/liuyuchen068/LazyMem-Agent", size=13, color=RGBColor(0x8F, 0xB7, 0xCE))
    notes(s, "开场：今天汇报的是一个非常实际的问题——AI 助手怎样在长期使用中记住用户，同时不把 token 和成本烧光。")

    # ============ 2 why hard ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 1  ·  选题介绍", "AI 为什么会「记不住」？", 2)
    txt(s, 0.62, 1.5, 12.0, 0.4, "不是模型不想记，而是上下文窗口、摘要和计费一起给它上了三道锁。", size=20, color=MUTED)
    cards = [
        ("01", "上下文有限", "模型一次只能看到一小段对话。聊到第 50 轮时，最早的信息已经不在窗口里。", SKY, NAVY),
        ("02", "摘要会丢", "每聊一轮就让模型写摘要。写的时候不知道未来会问什么，细节被提前删掉。", PALE, SECONDARY),
        ("03", "写入很贵", "每轮都调用大模型做抽取；一次长对话可烧掉 120 万以上 token。", SKY, NAVY),
    ]
    for i, (num, title, body, fill, accent) in enumerate(cards):
        x = 0.6 + i * 4.12
        shape(s, x, 2.1, 3.82, 2.85, fill, margin=0.2)
        txt(s, x + 0.2, 2.28, 0.7, 0.45, num, size=24, bold=True, color=accent)
        txt(s, x + 0.2, 2.83, 3.35, 0.42, title, size=23, bold=True, color=INK, font=FONT)
        txt(s, x + 0.2, 3.35, 3.4, 1.35, body, size=17.5, color=INK, spacing=1.25)
    shape(s, 0.6, 5.42, 12.12, 0.72, PALE_GOLD, line=GOLD)
    txt(s, 0.85, 5.55, 11.7, 0.45, "问题不是「要不要记」，而是「什么时候花 token 记、什么时候花 token 找」。",
        size=20, bold=True, color=INK, align=PP_ALIGN.CENTER)

    # ============ 3 targets ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 1  ·  选题介绍", "题目的三个硬指标", 3)
    txt(s, 0.62, 1.48, 12.0, 0.38, "三个指标必须同时满足，单独把其中一个做好并不算解题。", size=19, color=MUTED)
    targets = [("写入", "−50%", "相对 SOTA 的构建 token", "SOTA > 1,200K / 对话", SKY, NAVY),
               ("查询", "0", "额外增加的查询 token", "输出 + 输入都要算", PALE, NAVY),
               ("精度", "+20%", "相对 SOTA 的答案准确率", "官方 LongMemEval-S 口径", SKY, NAVY)]
    for i, (lab, val, desc, foot, fill, accent) in enumerate(targets):
        x = 0.6 + i * 4.12
        shape(s, x, 2.0, 3.82, 3.0, fill, margin=0.18)
        txt(s, x + 0.2, 2.18, 3.0, 0.35, lab, size=20, bold=True, color=accent)
        txt(s, x + 0.2, 2.55, 3.3, 1.1, val, size=60, bold=True, color=accent)
        txt(s, x + 0.2, 3.6, 3.3, 0.4, desc, size=17, bold=True, color=INK)
        txt(s, x + 0.2, 4.2, 3.35, 0.4, foot, size=14.5, color=MUTED)
    shape(s, 0.6, 5.45, 12.12, 0.78, PALE, line=LINE)
    txt(s, 0.82, 5.58, 11.8, 0.5, "写入 >1,200K 为题目给定；查询 1,268 输入 + 9 输出为 TierMem 论文对 Mem0 的外部参照。",
        size=15.5, color=INK, align=PP_ALIGN.CENTER)

    # ============ 4 math ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 1  ·  选题介绍", "数学内核：一压缩，就会丢", 4)
    txt(s, 0.62, 1.48, 12.0, 0.38, "把记忆写成「写入映射 + 预算选择」，就能说清楚为什么摘要不可靠。", size=19, color=MUTED)
    shape(s, 0.6, 1.95, 12.12, 1.18, SKY, line=LINE)
    txt(s, 0.82, 2.12, 11.7, 0.85,
        "H = 带时间戳的历史      M = f(H)      E(q) ⊆ H = 问题 q 的必要证据\n"
        "S(q) ⊆ M,  |S(q)| ≤ B      A(q) = reader 的正确率",
        size=20, color=INK, align=PP_ALIGN.CENTER, font=FONT, spacing=1.25)
    items = [
        ("1", "写时丢失", "如果 f 不是单射，就会有两个不同历史被压成同一份记忆；它们要的正确查询不同，任何只读 M 的接口至少答错一个。"),
        ("2", "容量上界", "如果全部证据的 token 总量 W(G) > B，那么无论检索多聪明，都不可能把全部证据放进上下文。"),
        ("3", "Token 恒等", "如果写入阶段不调用生成式 LLM，且查询不超过基线，那么每次长期会话至少省下一整个写入成本。"),
    ]
    for i, (num, title, body) in enumerate(items):
        y = 3.38 + i * 1.04
        txt(s, 0.68, y, 0.5, 0.4, num, size=22, bold=True, color=GOLD)
        txt(s, 1.15, y - 0.01, 2.0, 0.38, title, size=20, bold=True, color=NAVY, font=FONT)
        txt(s, 3.25, y - 0.02, 9.35, 0.85, body, size=17.5, color=INK, spacing=1.18)
    shape(s, 0.6, 6.52, 12.12, 0.45, PALE_GOLD, line=None)
    txt(s, 0.75, 6.6, 11.8, 0.3, "设计结论：把「什么时候压缩」从写入阶段推迟到查询阶段。", size=17, bold=True, align=PP_ALIGN.CENTER)

    # ============ 5 architecture ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "LazyMem：写入只存证据，查询才做选择", 5)
    txt(s, 0.62, 1.48, 12.0, 0.38, "写入把全部 turn 原样保存、不生成摘要；查询时再用预算把证据端上来。", size=18.5, color=MUTED)
    shape(s, 0.6, 1.98, 12.12, 0.42, PALE_GREEN, line=None)
    txt(s, 0.75, 2.04, 11.8, 0.3, "写入阶段  ｜  生成式 LLM token = 0", size=17, bold=True, color=TEAL)
    boxes_top = [
        (0.65, 2.65, 2.1, 1.15, "原始对话", "turn + 时间戳\n+ 角色", SKY, LINE),
        (3.38, 2.65, 2.85, 1.15, "确定性双索引", "BM25 关键词\n本地 BGE 向量", SKY, LINE),
        (6.95, 2.65, 2.75, 1.15, "原始证据库", "不摘要不丢弃\n可回溯到 turn", RGBColor(0xEE, 0xF4, 0xFA), LINE),
    ]
    for x, y, w, h, title, body, fill, linec in boxes_top:
        shape(s, x, y, w, h, fill, line=linec, margin=0.12)
        txt(s, x + 0.08, y + 0.12, w - 0.16, 0.3, title, size=18, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        txt(s, x + 0.08, y + 0.48, w - 0.16, 0.55, body, size=14, color=INK, align=PP_ALIGN.CENTER, spacing=1.12)
    arrow(s, 2.78, 3.05, 0.45, 0.35, color=NAVY)
    arrow(s, 6.35, 3.05, 0.45, 0.35, color=NAVY)
    shape(s, 9.95, 2.78, 2.6, 0.9, PALE_GOLD, line=None)
    txt(s, 10.1, 2.9, 2.35, 0.65, "写入 token = 0\n本地编码另计", size=16, bold=True, color=GOLD, align=PP_ALIGN.CENTER)
    shape(s, 0.6, 4.1, 12.12, 0.42, SKY, line=None)
    txt(s, 0.75, 4.16, 11.8, 0.3, "查询阶段  ｜  总预算 ≤ 1,268 token", size=17, bold=True, color=NAVY)
    boxes_bottom = [
        (0.65, 4.75, 1.55, 1.1, "问题 q", "", SKY, LINE),
        (2.65, 4.75, 2.45, 1.1, "混合检索", "BM25 z\n+ 向量 z", SKY, LINE),
        (5.55, 4.75, 2.55, 1.1, "预算内选证据", "原始 turn\n+ 日期", SKY, LINE),
        (8.55, 4.75, 2.2, 1.1, "小模型回答", "≤48 token\n或放弃", PALE_GREEN, TEAL),
    ]
    for x, y, w, h, title, body, fill, linec in boxes_bottom:
        shape(s, x, y, w, h, fill, line=linec, margin=0.1)
        txt(s, x + 0.06, y + 0.12, w - 0.12, 0.35, title, size=17, bold=True, color=NAVY if fill != PALE_GREEN else TEAL, align=PP_ALIGN.CENTER)
        if body:
            txt(s, x + 0.05, y + 0.52, w - 0.1, 0.45, body, size=13.5, color=INK, align=PP_ALIGN.CENTER, spacing=1.1)
    arrow(s, 2.27, 5.06, 0.32, 0.32, color=NAVY)
    arrow(s, 5.18, 5.06, 0.32, 0.32, color=NAVY)
    arrow(s, 8.18, 5.06, 0.32, 0.32, color=NAVY)
    txt(s, 11.0, 4.82, 1.6, 0.7, "w = 0.75\n总预算控制", size=15, bold=True, color=MUTED, spacing=1.2)
    shape(s, 0.6, 6.15, 12.12, 0.6, PALE, line=LINE)
    txt(s, 0.75, 6.25, 11.8, 0.4, "关键：证据库不写摘要；下次需要什么，就现场找什么。", size=17, bold=True, align=PP_ALIGN.CENTER)

    # ============ 6 BGE math ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "BGE-micro-v2：把语义变成向量", 6)
    txt(s, 0.62, 1.48, 12.0, 0.38,
        "TaylorAI 的 bge-micro-v2（蒸馏自 BAAI）：384 维、17M 参数、ONNX int8 约 17MB。",
        size=18.5, color=MUTED)
    shape(s, 0.6, 1.95, 6.15, 4.15, PALE, line=LINE, margin=0.16)
    txt(s, 0.78, 2.04, 4.7, 0.35, "数学公式（LaTeX 渲染）", size=17, bold=True, color=NAVY)
    formula_specs = [
        ("bge_formula_encode.png", "① 编码：文本 x → 384 维单位向量", 2.39, 5.01, 0.355),
        ("bge_formula_cos.png", "② 余弦相似度：问题 q 与候选 d 的语义距离", 3.09, 3.10, 0.758),
        ("bge_formula_z.png", "③ z-score：把 BM25 与 BGE 分数变成可比的 z 值", 4.20, 1.67, 0.590),
        ("bge_formula_fusion.png", "④ 线性融合：加权成最终检索分数，w=0.75", 5.13, 5.65, 0.451),
    ]
    for name, label, y, w, h in formula_specs:
        txt(s, 0.82, y, 5.72, 0.25, label, size=12.5, bold=True, color=SECONDARY)
        s.shapes.add_picture(str(FIG / name), Inches(0.82), Inches(y + 0.25), width=Inches(w), height=Inches(h))
    txt(s, 0.82, 5.86, 5.7, 0.22,
        "q=问题；d=候选；μ、σ=候选分数均值/标准差；归一化后 cos=内积。",
        size=10.5, color=MUTED, spacing=1.0)
    txt(s, 7.05, 2.02, 5.4, 0.35, "我们做的项目层改进", size=17, bold=True, color=NAVY)
    txt(s, 7.05, 2.38, 5.5, 0.32, "没有重训 BGE 权重；改的是缓存、输入、融合和部署。", size=12.5, color=MUTED)
    improvements = [
        ("01", "内容寻址缓存", "246,750 → 189,515；少算 23.2%"),
        ("02", "头尾截断", "128 token；保留开头和结尾"),
        ("03", "混合检索", "w=0.75；0.85 时助手召回 81.8→27.3%"),
        ("04", "本地部署", "ONNX int8 17MB；写入 0 托管 token"),
    ]
    for i, (num, title, body) in enumerate(improvements):
        y = 2.82 + i * 0.8
        shape(s, 7.0, y, 5.72, 0.67, SKY if i % 2 == 0 else WHITE, line=LINE, margin=0.08)
        txt(s, 7.12, y + 0.13, 0.4, 0.3, num, size=14, bold=True, color=GOLD)
        txt(s, 7.55, y + 0.08, 1.9, 0.3, title, size=14.5, bold=True, color=INK)
        txt(s, 9.35, y + 0.09, 3.3, 0.5, body, size=13, color=INK, spacing=1.1)
    shape(s, 0.6, 6.25, 12.12, 0.58, PALE_GOLD, line=None)
    txt(s, 0.8, 6.34, 11.75, 0.4,
        "实测（test 400，混合检索 w=0.75）：turn recall 75.4% → 90.2%；all-evidence 66.8% → 85.4%。",
        size=13.5, bold=True, color=INK, align=PP_ALIGN.CENTER)

    # ============ 7 scout ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "SCOUT：一个会做实验的智能体", 7)
    txt(s, 0.62, 1.48, 12.0, 0.38, "它不是「更聪明的聊天机器人」，而是一个会自己提假设、跑对照、淘汰方案的研究助手。", size=18.5, color=MUTED)
    steps = [("01", "读指标", "看哪个题型\n最弱"), ("02", "提假设", "下一轮\n改什么"), ("03", "跑配置", "在 dev 100\n上执行"),
             ("04", "判失败", "接受或淘汰\n留下原因"), ("05", "写日志", "research_log\n+ JSONL")]
    for i, (num, title, body) in enumerate(steps):
        x = 0.6 + i * 2.43
        shape(s, x, 2.05, 2.15, 2.2, SKY if i < 4 else PALE_GREEN, line=None, margin=0.1)
        shape(s, x + 0.13, 2.18, 0.5, 0.5, GOLD if i < 4 else TEAL, kind=MSO_SHAPE.OVAL, margin=0)
        txt(s, x + 0.18, 2.24, 0.4, 0.32, num, size=15, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        txt(s, x + 0.12, 2.82, 1.9, 0.37, title, size=19, bold=True, color=INK, align=PP_ALIGN.CENTER, font=FONT)
        txt(s, x + 0.08, 3.26, 2.0, 0.72, body, size=15, color=INK, align=PP_ALIGN.CENTER, spacing=1.18)
        if i < 4:
            arrow(s, x + 2.22, 2.95, 0.15, 0.25, color=MUTED)
    shape(s, 0.6, 4.7, 12.12, 0.72, PALE_GOLD, line=None)
    txt(s, 0.85, 4.84, 11.6, 0.42, "行为准则：dev 只用于搜索；test 只在冻结后使用；写入不许 LLM 摘要；查询不许用 token 换精度。",
        size=16, bold=True, align=PP_ALIGN.CENTER)
    shape(s, 0.6, 5.65, 12.12, 0.9, PALE, line=LINE)
    txt(s, 0.8, 5.78, 11.7, 0.65,
        "借鉴 Moonshine 的「可验证活动链 / 失败路径 / 持久化日志」与 Creative-Intelligence 的归档复现思想；\n"
        "没直接 fork 现成数学智能体，而是把它改造成记忆算法的实验工具。",
        size=14.5, color=MUTED, align=PP_ALIGN.CENTER, spacing=1.08)

    # ============ 7 nine rounds ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "9 轮迭代：每一轮改了什么", 8)
    txt(s, 0.62, 1.48, 12.0, 0.38,
        "dev 100 上 9 轮、每轮只改一个变量；按固定综合分，严格变好才接受。",
        size=18, color=MUTED)
    col_x = [0.72, 1.12, 3.2, 7.28, 9.08]
    col_w = [0.36, 1.95, 3.95, 1.65, 3.42]
    shape(s, 0.6, 1.92, 12.0, 0.38, NAVY, line=None, margin=0.06)
    for x, w, label in zip(col_x, col_w, ["轮", "配置", "这一轮的核心改动", "turn / all (%)", "决策"]):
        txt(s, x, 1.98, w, 0.27, label, size=11.5, bold=True, color=WHITE)
    round_meta = {
        0: ("BM25 基线", "只用 BM25 关键词检索；1,200 token 预算", "基线"),
        1: ("LLM Planner", "给多会话/偏好题扩写查询；多花约 100 token", "淘汰：无提升"),
        2: ("Dense 0.35", "加 bge 语义分，w=0.35", "接受"),
        3: ("Dense 0.50", "w=0.50", "接受"),
        4: ("Dense 0.65", "w=0.65", "接受"),
        5: ("Dense 0.75", "w=0.75（冻结）", "接受 · 最终配置"),
        6: ("Dense 0.85", "语义继续加重，w=0.85", "淘汰：assistant 切片 −54.5pp"),
        7: ("Session 多样", "强制跨 session 覆盖，补多会话", "淘汰：与第 5 轮持平"),
        8: ("Neighbor=1", "加前后相邻 turn，补对话上下文", "淘汰：邻接挤占预算"),
    }
    accepted_rounds = {0, 2, 3, 4, 5}
    for i, row in enumerate(HIST):
        rnd = row["round"]
        label, change, decision = round_meta[rnd]
        turn_pct = row["metrics"]["turn_recall"] * 100
        all_pct = row["metrics"]["all_evidence_rate"] * 100
        y = 2.32 + i * 0.42
        fill = PALE_GREEN if rnd == 5 else (PALE if rnd in accepted_rounds else PALE_CORAL)
        shape(s, 0.6, y, 12.0, 0.40, fill, line=LINE, margin=0.02)
        txt(s, col_x[0], y + 0.07, col_w[0], 0.26, str(rnd), size=12, bold=True, color=GOLD)
        txt(s, col_x[1], y + 0.07, col_w[1], 0.26, label, size=11, bold=True, color=NAVY)
        txt(s, col_x[2], y + 0.07, col_w[2], 0.26, change, size=11, color=INK)
        txt(s, col_x[3], y + 0.06, col_w[3], 0.28, f"{turn_pct + 1e-9:.1f} / {all_pct + 1e-9:.1f}", size=12, color=INK)
        status_color = TEAL if rnd in accepted_rounds else CORAL
        txt(s, col_x[4], y + 0.07, col_w[4], 0.26, decision, size=10.5, bold=True, color=status_color)
    txt(s, 0.62, 6.21, 12.0, 0.5,
        "turn = turn recall，all = all-evidence；指标定义见下一页。"
        "第 1、6、7、8 轮都因没有严格变好而淘汰，第 5 轮冻结。",
        size=10.5, color=MUTED, spacing=1.05)

    # ============ 8 metrics ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "怎么评价：三个指标，和迭代的进展", 9)
    txt(s, 0.62, 1.48, 12.0, 0.38,
        "turn recall / all-evidence 只看证据找没找到；规则 QA 准确率看 reader 最后答对没有。",
        size=18, color=MUTED)
    card_defs = [
        ("turn recall", "逐条证据召回", "找到的 gold turn ÷ 全部 gold turn",
         "gold = 标注 has_answer 的 turn；例：3 条找到 2 条 → 66.7%。\n只评价检索。", SKY, NAVY),
        ("all-evidence", "整题证据覆盖", "整题 gold 全部找到 = 1，否则 = 0",
         "缺一条整题就是 0；上例 → all-evidence = 0。\n只评价检索。", PALE_GOLD, GOLD),
        ("规则 QA 准确率", "端到端 · held-out 100", "准确率 = 答对题数 ÷ 100",
         "归一化、包含、关键数字、内容词重合；不用 LLM judge。\nheld-out 100 = 冻结后才用的 100 道问答。", PALE_GREEN, TEAL),
    ]
    for i, (title, sub, formula, body, fill, accent) in enumerate(card_defs):
        x = 0.6 + i * 4.02
        shape(s, x, 1.92, 3.82, 2.12, fill, line=None, margin=0.16)
        txt(s, x + 0.18, 2.02, 3.4, 0.32, title, size=17.5, bold=True, color=accent)
        txt(s, x + 0.18, 2.38, 3.4, 0.28, sub, size=13, bold=True, color=MUTED)
        txt(s, x + 0.18, 2.72, 3.45, 0.5, formula, size=13, bold=True, color=INK, spacing=1.05)
        txt(s, x + 0.18, 3.22, 3.45, 0.72, body, size=11.5, color=INK, spacing=1.1)
    txt(s, 0.62, 4.12, 12.0, 0.3, "迭代的进展：BM25 基线 → 最终配置", size=14.5, bold=True, color=NAVY)
    progress = [
        ("dev 100 · 选配置", "turn / all-evidence", "76.9% → 90.0%   ·   68.8% → 85.4%", PALE),
        ("test 400 · 冻结后复核", "turn / all-evidence", "75.4% → 90.2%   ·   66.8% → 85.4%   (p=0.0002)", SKY),
        ("held-out 100 · 问答", "规则 QA 准确率", "48% → 49%   (相对 +2.1%，p=1.0，不显著)", PALE_GOLD),
        ("全证据覆盖子集", "规则 QA 准确率", "61.9% → 52.9%   (n=63→85；reader 瓶颈)", PALE_CORAL),
    ]
    for i, (stage, metric, result, fill) in enumerate(progress):
        y = 4.47 + i * 0.42
        shape(s, 0.6, y, 12.0, 0.40, fill, line=LINE, margin=0.06)
        txt(s, 0.75, y + 0.07, 2.35, 0.26, stage, size=11.5, bold=True, color=INK)
        txt(s, 3.15, y + 0.07, 2.0, 0.26, metric, size=11, color=MUTED)
        txt(s, 5.2, y + 0.07, 7.25, 0.26, result, size=11.5, color=INK)
    txt(s, 0.62, 6.22, 12.0, 0.35,
        "一句话：检索指标明显变好，端到端 QA 没有变好——这就是本次最重要的负结果。",
        size=13.5, bold=True, color=CORAL, align=PP_ALIGN.CENTER)

    # ============ 9 model split ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "模型分工：不同任务，用不同模型", 10)
    txt(s, 0.62, 1.48, 12.0, 0.38, "没有万能模型：读、规划、索引、研究实验各用合适的模型；写入阶段不调生成式 LLM。", size=18.5, color=MUTED)
    shape(s, 0.6, 1.95, 12.12, 0.44, NAVY, line=None, margin=0.1)
    for x, label in [(0.78, "任务"), (2.62, "模型"), (5.68, "为什么这样选"), (10.92, "状态")]:
        txt(s, x, 2.03, 3.8, 0.3, label, size=14.5, bold=True, color=WHITE)
    rows = [
        ("读证据、写答案\n并打分", "Qwen3-4B-Instruct-2507\nQ4_K_M · llama.cpp",
         "要读懂约 1,200 token 证据，并在 ≤48 token 内作答；4B 是 8GB 显存内可用的更强 reader。", "启用\nreader + judge", TEAL),
        ("查询规划\n（失败分支）", "Qwen2.5-3B-Instruct",
         "只把问题改写成检索词，任务短、要快；3B 足够。实测多花约 100 token 却无增益，最终禁用。", "禁用", CORAL),
        ("语义索引", "bge-micro-v2\n384 维 ONNX",
         "只算语义相似度，不生成文字；本地编码比调用 LLM 做检索便宜。", "启用", TEAL),
        ("研究实验", "SCOUT\n（规则闭环）",
         "读指标、提改动、接受或淘汰；不接 LLM，结果可稳定复现。", "启用", TEAL),
    ]
    for i, (task, model, why, status, status_color) in enumerate(rows):
        y = 2.45 + i * 0.87
        shape(s, 0.6, y, 12.12, 0.80, PALE if i % 2 == 0 else SKY, line=LINE, margin=0.1)
        txt(s, 0.78, y + 0.12, 1.72, 0.56, task, size=15, bold=True, color=INK)
        txt(s, 2.62, y + 0.10, 2.9, 0.6, model, size=13.5, bold=True, color=NAVY)
        txt(s, 5.68, y + 0.08, 5.0, 0.64, why, size=13.5, color=INK, spacing=1.1)
        txt(s, 10.92, y + 0.16, 1.65, 0.45, status, size=13.5, bold=True, color=status_color)
    shape(s, 0.6, 5.99, 6.0, 0.84, PALE_GOLD, line=None)
    txt(s, 0.78, 6.07, 5.66, 0.68,
        "为什么用千问：本机没有 API、只有 8GB 显存；Qwen3-4B 是本地可跑的 4B 级指令模型，Q4_K_M 量化后可读 1,200 token 证据；Qwen2.5-3B 只做短查询改写，实测无增益后禁用。",
        size=11, color=INK, spacing=1.04)
    shape(s, 6.72, 5.99, 6.0, 0.84, PALE_CORAL, line=None)
    txt(s, 6.9, 6.07, 5.66, 0.68,
        "为什么不用 GPT-4.1-mini：本机没有 API；reader 与 judge 同模型可能有自评偏差，所以规则匹配才是主指标。",
        size=11, color=INK, spacing=1.04)

    # ============ 10 retrieval ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "检索怎么工作：写入全存，查询两路找", 11)
    txt(s, 0.62, 1.48, 12.0, 0.38,
        "BM25 是关键词检索，bge-micro-v2 是语义向量；两者只负责找，答案交给 reader。",
        size=18, color=MUTED)
    shape(s, 0.6, 1.95, 5.95, 2.1, SKY, line=LINE, margin=0.16)
    txt(s, 0.78, 2.06, 5.4, 0.32, "写入：全部 turn 原样保存", size=18, bold=True, color=NAVY)
    txt(s, 0.78, 2.46, 5.58, 1.4,
        "每条 turn 原样入库：时间戳 + 角色 + 正文\n"
        "不写摘要、不丢弃；BM25 索引与 bge 向量在此建好",
        size=14.5, color=INK, spacing=1.2)
    shape(s, 6.78, 1.95, 5.95, 2.1, PALE_GREEN, line=None, margin=0.16)
    txt(s, 6.96, 2.06, 5.5, 0.32, "查询：两个检索器 → 一个 reader", size=18, bold=True, color=TEAL)
    txt(s, 6.96, 2.42, 5.6, 1.5,
        "BM25：关键词匹配（倒排索引，不是生成模型）\n"
        "bge-micro-v2：语义向量（只算相似度，不写答案）\n"
        "z-score 融合 0.25 / 0.75 → 1,200 token 证据 → reader 答题",
        size=13.2, color=INK, spacing=1.14)
    shape(s, 0.6, 4.25, 5.95, 1.55, PALE_GOLD, line=None, margin=0.16)
    txt(s, 0.78, 4.36, 5.4, 0.32, "全量保存 ≠ 全量输入", size=17, bold=True, color=GOLD)
    txt(s, 0.78, 4.72, 5.55, 0.95,
        "写入时所有 turn 都在库里；查询时只把 ≤1,200 token 的证据包装给 reader。",
        size=14, color=INK, spacing=1.15)
    shape(s, 6.78, 4.25, 5.95, 1.55, PALE, line=LINE, margin=0.16)
    txt(s, 6.96, 4.36, 5.4, 0.32, "谁在回答？", size=17, bold=True, color=NAVY)
    txt(s, 6.96, 4.72, 5.55, 0.95,
        "Qwen3-4B reader 只读证据包；BM25 和 bge 都不生成答案。",
        size=14, color=INK, spacing=1.15)
    txt(s, 0.62, 6.05, 12.0, 0.35,
        "所以：写入阶段不调用生成式大模型；查询阶段先找证据，再让 reader 作答。",
        size=13.5, color=MUTED, align=PP_ALIGN.CENTER)

    # ============ 11 failure path ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "失败也要留下证据", 12)
    txt(s, 0.62, 1.48, 12.0, 0.38, "每条失败路径都要写清楚：卡在哪一步、精确数值是多少、障碍属于哪类。", size=18.5, color=MUTED)
    shape(s, 0.6, 1.98, 7.25, 2.95, RGBColor(0x16, 0x22, 0x2E), margin=0.18)
    txt(s, 0.85, 2.15, 6.7, 0.3, "failed_path  /  round 8", size=14, bold=True, color=ACCENT_LIGHT, font=MONO)
    code = ("dense_75_neighbor\n"
            "  step: evidence selection\n"
            "  metric: all_evidence 0.854 → 0.240\n"
            "  barrier: neighbor turns consume budget\n"
            "  decision: reject, keep w = 0.75")
    txt(s, 0.85, 2.55, 6.65, 2.0, code, size=16.5, color=RGBColor(0xE6, 0xED, 0xF2), font=MONO, spacing=1.18)
    txt(s, 8.18, 1.96, 4.4, 0.35, "四条被淘汰的尝试", size=17.5, bold=True, color=CORAL, font=FONT)
    fails = [("Planner", "0.769 → 0.762", "+100 token"),
             ("Dense 0.85", "assistant 27.3%", "原 81.8%，−54.5pp"),
             ("Diversity", "0.900 → 0.900", "没有增益"),
             ("Neighbor", "all-evidence 24.0%", "原 85.4%，−61.4pp")]
    for i, (name, metric, why) in enumerate(fails):
        col, row = i % 2, i // 2
        x = 8.1 + col * 2.25
        y = 2.35 + row * 1.48
        shape(s, x, y, 2.12, 1.35, PALE, line=LINE, margin=0.1)
        txt(s, x + 0.1, y + 0.1, 1.95, 0.3, name, size=15, bold=True, color=NAVY)
        txt(s, x + 0.1, y + 0.44, 1.95, 0.3, metric, size=12.5, color=INK)
        txt(s, x + 0.1, y + 0.88, 1.95, 0.3, why, size=12, color=CORAL)
    shape(s, 0.6, 5.45, 12.12, 0.72, PALE_GOLD, line=None)
    txt(s, 0.8, 5.59, 11.7, 0.44, "失败路径不是「实验没做成」，而是「算法边界被定位」。", size=20, bold=True, align=PP_ALIGN.CENTER)

    # ============ 8 iterations ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "9 轮迭代：从 0.769 到 0.900", 13)
    cats = [str(i) for i in range(9)]
    tr = [r["metrics"]["turn_recall"] for r in HIST]
    ae = [r["metrics"]["all_evidence_rate"] for r in HIST]
    add_chart(s, 0.35, 1.45, 7.45, 5.05, cats, [("turn recall", tr), ("all-evidence", ae)], [NAVY, SECONDARY], 0.2, 1.0, labels=False)
    txt(s, 8.0, 1.48, 4.7, 0.32, "关键节点", size=17.5, bold=True, color=GOLD, font=FONT)
    rows = [(0, "BM25 基线", "76.9 / 68.8"), (1, "LLM Planner", "76.2 / 66.7  ✗"), (5, "Dense 0.75", "90.0 / 85.4  ✓"),
            (6, "Dense 0.85", "86.0 / 81.3  ✗"), (8, "Neighbor", "41.3 / 24.0  ✗")]
    for i, (rnd, name, val) in enumerate(rows):
        y = 1.9 + i * 0.78
        shape(s, 8.0, y, 4.65, 0.62, PALE if i % 2 == 0 else WHITE, line=LINE, margin=0.1)
        txt(s, 8.1, y + 0.08, 0.35, 0.3, str(rnd), size=15, bold=True, color=GOLD)
        txt(s, 8.48, y + 0.08, 1.75, 0.3, name, size=14.5, bold=True, color=NAVY)
        txt(s, 10.1, y + 0.08, 2.35, 0.3, val, size=14, color=INK, align=PP_ALIGN.RIGHT)
    txt(s, 8.02, 5.92, 4.6, 0.6, "完整 9 轮表见报告；第 7 轮因与 0.75 持平被拒。", size=12.5, color=MUTED)

    # ============ 9 weight ablation ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "语义不是越多越好：0.75 是拐点", 14)
    txt(s, 0.62, 1.48, 12.0, 0.38, "把稠密向量的权重从 0.35 扫到 0.85；0.75 后，助手证据开始崩塌。", size=18.5, color=MUTED)
    dense_rounds = [r for r in HIST if r["label"] in {"dense_35", "dense_50", "dense_65", "dense_75", "dense_85"}]
    weights = [r["config"]["dense_weight"] for r in dense_rounds]
    comp = [r["score"] for r in dense_rounds]
    asst = [r["metrics"]["by_type"]["single-session-assistant"]["turn_recall"] for r in dense_rounds]
    add_chart(s, 0.35, 2.25, 6.0, 3.65, [str(w) for w in weights], [("composite", comp)], [NAVY], 0.78, 0.92, legend=False, num_fmt="0.00", labels=True)
    add_chart(s, 6.85, 2.25, 6.0, 3.65, [str(w) for w in weights], [("assistant recall", asst)], [CORAL], 0.0, 1.0, legend=False, num_fmt="0.0%", labels=False)
    txt(s, 0.62, 1.88, 5.7, 0.3, "综合分数", size=16, bold=True, color=NAVY)
    txt(s, 7.1, 1.88, 5.6, 0.3, "single-session-assistant 的 turn recall", size=16, bold=True, color=CORAL)
    shape(s, 0.6, 6.15, 12.12, 0.62, PALE_CORAL, line=None)
    txt(s, 0.8, 6.26, 11.7, 0.38, "0.85 时 assistant recall 从 81.8% 跌到 27.3%：这就是「过犹不及」。",
        size=17, bold=True, color=CORAL, align=PP_ALIGN.CENTER)

    # ============ 10 retrieval wins ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "证据找得更多了", 15)
    txt(s, 0.62, 1.48, 12.0, 0.38, "test 400 题：在同样的证据 token 预算下，LazyMem 把该找的 turn 找出来更多。", size=18.5, color=MUTED)
    cards = [("turn recall", 0.7544, 0.9016, "证据覆盖率", SKY, NAVY),
             ("all-evidence", 0.6684, 0.8538, "所有证据都找齐", PALE_GREEN, TEAL)]
    for i, (name, b, f, desc, fill, accent) in enumerate(cards):
        x = 0.6 + i * 6.12
        shape(s, x, 2.0, 5.84, 2.7, fill, line=None, margin=0.2)
        txt(s, x + 0.22, 2.16, 4.9, 0.35, name, size=19, bold=True, color=accent)
        txt(s, x + 0.22, 2.62, 1.55, 0.4, pct(b, 1), size=25, bold=True, color=MUTED)
        txt(s, x + 1.8, 2.55, 0.55, 0.5, "→", size=30, bold=True, color=accent)
        txt(s, x + 2.38, 2.5, 2.9, 0.75, pct(f, 1), size=40, bold=True, color=accent)
        txt(s, x + 0.22, 3.48, 5.2, 0.35, desc, size=16, color=INK)
        txt(s, x + 0.22, 3.85, 5.3, 0.35, f"相对提升 {pct((f/b)-1, 1)}", size=15, bold=True, color=accent)
    shape(s, 0.6, 5.15, 12.12, 0.72, PALE, line=LINE)
    txt(s, 0.8, 5.28, 11.7, 0.4, "证据变多是必要的第一步；它不等于答案一定变对。下一页看端到端结果。",
        size=17, color=INK, align=PP_ALIGN.CENTER)
    txt(s, 0.65, 6.15, 12.0, 0.3, "配对置换检验 p = 0.0002（turn 与 all-evidence 均为 0.0002）。", size=13.5, color=MUTED, align=PP_ALIGN.CENTER)

    # ============ 11 qa bottleneck ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "但答案没有变好：reader 瓶颈", 16)
    txt(s, 0.62, 1.48, 12.0, 0.38, "检索赢了，问答没赢。多找到的证据，本地 4B reader 没有用起来。", size=18.5, color=MUTED)
    shape(s, 0.6, 2.0, 5.75, 2.85, PALE_CORAL, line=None, margin=0.2)
    txt(s, 0.85, 2.14, 5.2, 0.35, "规则 QA 准确率（held-out 100）", size=16, bold=True, color=CORAL)
    txt(s, 0.85, 2.55, 2.0, 0.8, "48%", size=46, bold=True, color=MUTED)
    txt(s, 2.62, 2.55, 0.5, 0.6, "→", size=32, bold=True, color=CORAL)
    txt(s, 3.15, 2.48, 2.5, 0.9, "49%", size=50, bold=True, color=CORAL)
    txt(s, 0.85, 3.48, 5.2, 0.35, "相对仅 +2.1%；McNemar p = 1.0", size=16, color=INK)
    txt(s, 0.85, 3.88, 5.2, 0.6, "同样预算、同样 reader，没有达到目标。", size=15, color=INK)
    shape(s, 6.6, 2.0, 6.1, 2.85, SKY, line=None, margin=0.2)
    txt(s, 6.85, 2.14, 5.5, 0.35, "全证据覆盖时，reader 反而更差", size=16, bold=True, color=NAVY)
    txt(s, 6.85, 2.55, 2.1, 0.7, "61.9%", size=38, bold=True, color=MUTED)
    txt(s, 8.8, 2.55, 0.5, 0.6, "→", size=28, bold=True, color=NAVY)
    txt(s, 9.3, 2.55, 2.5, 0.7, "52.9%", size=40, bold=True, color=NAVY)
    txt(s, 6.85, 3.48, 5.4, 0.35, "说明不是“没找到证据”，而是阅读/整合失败。", size=15, color=INK)
    txt(s, 6.85, 3.88, 5.4, 0.35, "下一步必须换 reader，或设计去噪与重排。", size=15, color=INK)
    shape(s, 0.6, 5.22, 5.9, 0.7, PALE_GREEN, line=None)
    txt(s, 0.78, 5.32, 5.55, 0.42, "✓ 写入：LLM 0 / 本地 101.6K", size=17, bold=True, color=TEAL)
    shape(s, 6.75, 5.22, 5.95, 0.7, PALE_GREEN, line=None)
    txt(s, 6.93, 5.32, 5.55, 0.42, "✓ 查询：最大 1,254 < 1,277", size=17, bold=True, color=TEAL)
    txt(s, 0.62, 6.35, 12.0, 0.35, "两个 token 目标成立；精度目标未达成。这是本次研究最重要的负结果。",
        size=15.5, bold=True, color=CORAL, align=PP_ALIGN.CENTER)

    # ============ 16 why ============
    s = prs.slides.add_slide(blank)
    header(s, "PART 2  ·  进展成果", "为什么这样设计：三句人话", 17)
    txt(s, 0.62, 1.48, 12.0, 0.38,
        "不用公式，只回答三个问题：为什么不写摘要、为什么先看预算、为什么能省钱。",
        size=18, color=MUTED)
    props = [
        ("01", "为什么不写摘要",
         "写的时候不知道以后会问什么；先摘要就像提前猜题，猜错就把以后要用的细节删了。",
         SKY, NAVY, "→ 写入：只存原话 + 索引"),
        ("02", "为什么先看预算",
         "如果一道题需要的证据超过 1,200 token，再聪明的检索也装不进去。",
         PALE_GOLD, GOLD, "→ 查询：在预算内选证据"),
        ("03", "为什么能省钱",
         "写入不调用生成式模型，查询的 token 又不比原来多；长期总账一定更低。",
         PALE_GREEN, TEAL, "→ 写入 LLM token = 0"),
    ]
    for i, (num, title, body, fill, accent, foot) in enumerate(props):
        x = 0.6 + i * 4.12
        shape(s, x, 2.0, 3.82, 3.05, fill, line=None, margin=0.18)
        txt(s, x + 0.18, 2.12, 0.55, 0.35, num, size=19, bold=True, color=accent)
        txt(s, x + 0.18, 2.52, 3.35, 0.42, title, size=20, bold=True, color=INK, font=FONT)
        txt(s, x + 0.18, 3.05, 3.45, 1.05, body, size=14.5, color=INK, spacing=1.18)
        txt(s, x + 0.18, 4.18, 3.45, 0.55, foot, size=13.5, bold=True, color=accent)
    shape(s, 0.6, 5.32, 12.12, 0.78, PALE, line=LINE)
    txt(s, 0.8, 5.45, 11.7, 0.5,
        "这三条不是装饰：它们直接决定了写入全存、查询按 1,200 token 预算选证据、最后交给 reader 回答。",
        size=15, bold=True, align=PP_ALIGN.CENTER)

    # ============ 17 conclusion ============
    s = prs.slides.add_slide(blank)
    header(s, "SUMMARY  ·  总结", "两个 token 目标达成，精度目标未达成", 18)
    cards = [("✓", "写入 token", "−91.5%", "LLM 写入 = 0", PALE_GREEN, TEAL),
             ("✓", "查询 token", "1,254", "max < 1,277", PALE_GREEN, TEAL),
             ("✗", "精度 +20%", "+2.1%", "p = 1.0，未显著", PALE_CORAL, CORAL)]
    for i, (mark, label, value, sub, fill, accent) in enumerate(cards):
        x = 0.6 + i * 4.12
        shape(s, x, 1.98, 3.82, 2.65, fill, line=None, margin=0.18)
        txt(s, x + 0.18, 2.08, 0.5, 0.55, mark, size=30, bold=True, color=accent)
        txt(s, x + 0.18, 2.62, 3.2, 0.35, label, size=16, bold=True, color=MUTED)
        txt(s, x + 0.18, 2.98, 3.3, 0.7, value, size=36, bold=True, color=accent)
        txt(s, x + 0.18, 3.78, 3.3, 0.35, sub, size=14.5, color=INK)
    shape(s, 0.6, 4.95, 12.12, 0.78, PALE_GOLD, line=None)
    txt(s, 0.8, 5.08, 11.7, 0.42, "结论：检索模块值得保留；端到端精度要走「更强 reader + 去噪重排 + 官方 judge」路线。",
        size=16.5, bold=True, align=PP_ALIGN.CENTER)
    txt(s, 0.62, 5.95, 12.0, 0.55, "下一步：GPT-4.1-mini reader  ·  官方 judge  ·  400 题全量 QA  ·  证据去噪/重排  ·  本地编码成本优化",
        size=14, color=MUTED, align=PP_ALIGN.CENTER)

    # ============ 14 ending ============
    s = prs.slides.add_slide(blank)
    shape(s, 0, 0, 13.333, 7.5, RGBColor(0x0B, 0x1F, 0x33), kind=MSO_SHAPE.RECTANGLE)
    shape(s, 0, 0, 13.333, 0.09, ACCENT_LIGHT, kind=MSO_SHAPE.RECTANGLE)
    txt(s, 0.8, 1.75, 11.7, 0.85, "谢谢", size=56, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font=FONT)
    txt(s, 0.8, 2.78, 11.7, 0.45, "让 AI 记得久，也记得省。", size=22, color=ACCENT_LIGHT, align=PP_ALIGN.CENTER)
    txt(s, 0.8, 3.68, 11.7, 0.35, "LazyMem-SCOUT  ·  长期运行 LLM Agent 的高效记忆构建和查询", size=16, color=RGBColor(0xD7, 0xE3, 0xEC), align=PP_ALIGN.CENTER)
    txt(s, 0.8, 4.45, 11.7, 0.35, "汇报人：liuyuchen068", size=17, color=WHITE, align=PP_ALIGN.CENTER, font=FONT)
    txt(s, 0.8, 4.95, 11.7, 0.3, "github.com/liuyuchen068/LazyMem-Agent", size=13, color=RGBColor(0x8F, 0xB7, 0xCE), align=PP_ALIGN.CENTER)
    txt(s, 0.8, 5.55, 11.7, 0.35, "欢迎提问 & 讨论", size=14, color=RGBColor(0x8F, 0xB7, 0xCE), align=PP_ALIGN.CENTER)

    out = ROOT / "docs" / "汇报_LazyMem-SCOUT.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))


if __name__ == "__main__":
    main()

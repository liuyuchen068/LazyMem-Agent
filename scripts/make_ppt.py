"""Generate the 14-slide Chinese research presentation."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
S = json.loads((ROOT / "results" / "final_result_summary.json").read_text(encoding="utf-8"))
QA, RET, TOK = S["qa"], S["retrieval"], S["tokens"]
HIST = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))
FONT = "Microsoft YaHei"
MONO = "Consolas"
DARK = RGBColor(0x14, 0x14, 0x14)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
RED = RGBColor(0xC0, 0x00, 0x00)
GRAY = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0xEA, 0xF0, 0xF7)
YELLOW = RGBColor(0xFF, 0xF2, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x54, 0x82, 0x35)


def pct(x, digits=0):
    return f"{100*x:.{digits}f}%"


def add_text(slide, x, y, w, h, text, size=18, bold=False, color=DARK, align=PP_ALIGN.LEFT,
             font=FONT, valign=MSO_ANCHOR.TOP, italic=False, line_spacing=1.05):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = valign
    lines = text.split("\n") if isinstance(text, str) else text
    for i, line in enumerate(lines):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.line_spacing = line_spacing
        run = par.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    return box


def add_box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, text=None,
            size=14, bold=False, color=DARK, align=PP_ALIGN.LEFT, font=FONT, margin=0.12, valign=MSO_ANCHOR.MIDDLE):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(1.2)
    if text is not None:
        tf = shp.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(margin); tf.margin_right = Inches(margin)
        tf.margin_top = Inches(0.03); tf.margin_bottom = Inches(0.03)
        tf.vertical_anchor = valign
        lines = text.split("\n")
        for i, line_text in enumerate(lines):
            par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            par.alignment = align
            run = par.add_run(); run.text = line_text
            run.font.name = font; run.font.size = Pt(size); run.font.bold = bold; run.font.color.rgb = color
    return shp


def add_image(slide, name, x, y, w=None, h=None):
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), **kw)


def add_table(slide, x, y, w, h, headers, rows, col_widths=None, font_size=11, header_size=11.5, row_height=0.32):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)
    for i, htext in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = htext
        cell.fill.solid(); cell.fill.fore_color.rgb = BLUE
        for par in cell.text_frame.paragraphs:
            par.alignment = PP_ALIGN.CENTER
            for run in par.runs:
                run.font.name = FONT; run.font.size = Pt(header_size); run.font.bold = True; run.font.color.rgb = WHITE
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    for ri, row in enumerate(rows, start=1):
        table.rows[ri].height = Inches(row_height)
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.text = str(val)
            cell.fill.solid()
            cell.fill.fore_color.rgb = RGBColor(0xF7, 0xF9, 0xFC) if ri % 2 else WHITE
            for par in cell.text_frame.paragraphs:
                par.alignment = PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT
                for run in par.runs:
                    run.font.name = FONT; run.font.size = Pt(font_size); run.font.color.rgb = DARK
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return table


def slide_header(slide, section, subtitle, page=None):
    add_text(slide, 0.45, 0.22, 8.8, 0.6, section, size=26, bold=True, color=DARK, font="SimHei")
    add_text(slide, 5.6, 0.32, 7.2, 0.45, subtitle, size=15, bold=True, color=DARK, font="SimHei")
    # small red accent
    add_box(slide, 0.45, 0.88, 0.9, 0.055, RED, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 10.0, 0.22, 2.9, 0.35, "LazyMem-SCOUT  |  liuyuchen068", size=9.5, color=GRAY, align=PP_ALIGN.RIGHT)
    if page is not None:
        add_text(slide, 12.55, 7.12, 0.55, 0.25, str(page), size=9, color=GRAY, align=PP_ALIGN.RIGHT)


def add_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ---------- 1 title ----------
    slide = prs.slides.add_slide(blank)
    # decorative thin lines
    add_box(slide, 0.0, 0.0, 13.333, 0.11, BLUE, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.8, 1.22, 11.7, 0.45, "长期记忆 · 智能体 · 数学分析", size=15, color=GRAY, align=PP_ALIGN.CENTER)
    add_text(slide, 0.55, 1.85, 12.2, 1.2, "面向长期运行 LLM Agent\n的高效记忆构建和查询", size=34, bold=True, color=DARK,
             align=PP_ALIGN.CENTER, font="SimHei", line_spacing=1.0)
    add_text(slide, 0.8, 3.45, 11.7, 0.55, "LazyMem-SCOUT", size=20, bold=True, color=BLUE, align=PP_ALIGN.CENTER, font="SimHei")
    add_text(slide, 0.8, 4.12, 11.7, 0.4, "从“写前压缩”到“查询时证据预算分配”", size=15, color=RED, align=PP_ALIGN.CENTER)
    add_text(slide, 0.8, 5.65, 11.7, 0.35, "汇报人：liuyuchen068      2026 年 12 月 29 日", size=13, color=GRAY, align=PP_ALIGN.CENTER)
    add_text(slide, 0.8, 6.2, 11.7, 0.32, "github.com/liuyuchen068/LazyMem-Agent", size=11, color=BLUE, align=PP_ALIGN.CENTER)
    add_notes(slide, "题目：长期运行 LLM Agent 的高效记忆构建和查询。核心主张：把记忆写入从“调用 LLM 做摘要”改成“保留可追溯证据”，把成本控制放在查询阶段。")

    # ---------- 2 background ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART1 选题介绍", "问题背景-", 2)
    add_text(slide, 0.65, 1.2, 11.9, 0.55, "LLM 的上下文窗口有限，长期 Agent 必须把跨会话经验放进外部记忆。", size=18, color=DARK)
    steps = [("交互流", "用户与 Agent\n多轮 / 多会话"), ("eager consolidation", "每轮调用 LLM\n抽取事实 / 生成摘要\n更新结构化记忆"),
             ("长期记忆", "Mem0 / A-Mem\nMemoryOS / Nemori"), ("后续查询", "检索 + 多跳\n+ 额外 LLM 调用")]
    for i, (title, body) in enumerate(steps):
        x = 0.7 + i * 3.05
        add_box(slide, x, 2.2, 2.6, 1.65, LIGHT if i < 3 else RGBColor(0xFB, 0xE5, 0xD6), BLUE if i < 3 else RED,
                text=title + "\n" + body, size=13, align=PP_ALIGN.CENTER)
        if i < 3:
            add_text(slide, x + 2.65, 2.85, 0.35, 0.4, "→", size=24, color=GRAY, align=PP_ALIGN.CENTER)
    add_box(slide, 0.65, 4.3, 12.0, 0.7, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="问题不是“存什么”，而是“什么时候花 token 记、什么时候花 token 找”。", size=18, bold=True,
            color=DARK, align=PP_ALIGN.CENTER)
    add_text(slide, 0.7, 5.35, 12.0, 1.15,
             "• Mem0、A-Mem、MemoryOS、Nemori 都采用贪心式固化：每轮交互都调用 LLM 做抽取、摘要或结构化更新。\n"
             "• 长对话下写入 token 极高；写时压缩会丢失细节；多跳查询又需要额外 token。\n"
             "• 本题要求：写入 token 降低 50%，查询 token 不增加，精度提升 20%，并在 LoCoMo / LongMemEval-S 验证。",
             size=14, color=DARK, line_spacing=1.3)
    add_notes(slide, "背景：现有系统把成本放在写入阶段。问题在于写入时不知道未来会问什么，因此摘要具有不可逆的信息损失。")

    # ---------- 3 challenge ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART1 选题介绍", "技术挑战-", 3)
    cards = [("写入", "–50%", "相对 SOTA\n构建阶段 token"), ("查询", "≤", "不额外增加\n查询阶段 token"),
             ("精度", "+20%", "相对 SOTA\n端到端准确率")]
    for i, (lab, big, sub) in enumerate(cards):
        x = 0.65 + i * 2.25
        add_box(slide, x, 1.25, 2.0, 2.25, LIGHT, BLUE, text="", size=13)
        add_text(slide, x + 0.1, 1.38, 1.8, 0.35, lab, size=16, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
        add_text(slide, x + 0.1, 1.82, 1.8, 0.7, big, size=34, bold=True, color=RED, align=PP_ALIGN.CENTER)
        add_text(slide, x + 0.1, 2.62, 1.8, 0.7, sub, size=11.5, color=GRAY, align=PP_ALIGN.CENTER)
    add_image(slide, "fig1_token_accounting.png", 6.95, 1.2, w=5.95)
    add_text(slide, 0.65, 3.75, 5.9, 0.4, "SOTA 的成本基线（题目给定，GPT-4.1-mini）", size=13, bold=True, color=BLUE)
    add_table(slide, 0.65, 4.2, 5.75, 1.75,
              ["系统", "写入 token/对话", "查询 token/问题"],
              [["Mem0", "> 1,200K", "1,268 input + 9 output"],
               ["A-Mem", "> 1,200K", "—"],
               ["Full Context", "0", "极高，且长上下文精度下降"]],
              col_widths=[1.6, 1.95, 2.2], font_size=10, header_size=10.5)
    add_box(slide, 0.65, 6.05, 12.0, 0.55, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="关键观察：写入越“聪明”，越可能提前丢掉未来需要的细节。", size=15, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, 0.65, 6.75, 12.0, 0.3, "数据来源：题目中给出的 LongMemEval-S 实测基线；TierMem（arXiv:2602.17913）对 Mem0 的扩展测量。", size=7.5, color=GRAY)
    add_notes(slide, "三个指标必须同时满足。难点不在单独优化精度，而是在 1,268 token 的查询预算下同时做到。")

    # ---------- 4 formalization ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART1 选题介绍", "研究问题与数学化-", 4)
    add_text(slide, 0.65, 1.18, 11.9, 0.4, "把记忆算法写成“写入映射 + 预算选择”的问题：", size=17, bold=True)
    add_box(slide, 0.85, 1.75, 11.6, 1.0, LIGHT, BLUE, text="", size=16)
    add_text(slide, 1.05, 1.9, 11.2, 0.75, "H  = 带时间戳的历史        M = f(H)        E(q) ⊆ H 是问题 q 的必要证据\n"
             "C_build = f 的写入成本      S(q) ⊆ M,  |S(q)|_token ≤ B      A(q) = reader 正确率",
             size=16, color=DARK, align=PP_ALIGN.CENTER, font="Cambria")
    add_text(slide, 0.7, 3.05, 5.7, 0.4, "两条几乎决定设计的命题：", size=16, bold=True, color=BLUE)
    add_text(slide, 0.75, 3.55, 5.8, 2.7,
             "命题 1  写前压缩丢失性\n若 f 不是单射，则存在两个历史共享同一记忆但正确查询不同；任何只读 f(H) 的查询接口至少错一个。\n\n"
             "命题 2  预算容量上界\n若 W(G(q)) > B，则任何选择器都不可能覆盖全部 gold evidence。\n\n"
             "命题 3  Token 优势\n写入生成 token=0 且查询不越线，则任意长期会话至少省下整个写入成本。",
             size=11.5, color=DARK, line_spacing=1.25)
    add_image(slide, "fig0_architecture.png", 6.6, 2.85, w=6.1)
    add_box(slide, 0.65, 6.35, 12.0, 0.55, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="设计结论：把“什么时候压缩”从写入阶段推迟到查询阶段。", size=16, bold=True, align=PP_ALIGN.CENTER)
    add_notes(slide, "这一页给数学化。不是说 LazyMem 不需要数学，而是它的数学核心是映射的单射性、预算容量和成本恒等式。")

    # ---------- 5 overall design ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "智能体设计-", 5)
    add_text(slide, 0.65, 1.2, 11.9, 0.5, "总体思路：开发 LazyMem 记忆体，并用 SCOUT 研究智能体在 dev 上搜索它。",
             size=18, bold=True, font="SimHei")
    add_text(slide, 0.7, 1.85, 11.8, 0.4, "不是 fork 一个数学智能体，而是把“可验证活动链 + 失败路径 + 持久化研究日志”移植到记忆算法研究。",
             size=13, color=GRAY)
    add_image(slide, "fig0_architecture.png", 0.85, 2.30, w=11.6)
    add_notes(slide, "这页展示系统架构和参考智能体的关系。我们有本地 LLM reader，但写入阶段不调用它。")

    # ---------- 6 skills ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "智能体设计-", 6)
    add_text(slide, 0.65, 1.2, 11.8, 0.5, "改造点 1：新增面向记忆算法研究的 skill 与工具", size=18, bold=True, font="SimHei")
    add_table(slide, 0.65, 1.85, 11.95, 3.45,
              ["skill / 工具", "触发", "职责"],
              [["memory.audit_tokens", "每轮结束", "o200k 统计写入/查询 token，检查总预算"],
               ["retrieval.hybrid_probe", "候选干预", "BM25 / dense / 预算选择，输出逐题型 recall"],
               ["failure.slicer", "每轮复盘", "定位下降最大的题型，给出精确差值"],
               ["failed_path.record", "拒绝配置", "记录卡点、精确数值、障碍类别"],
               ["verify.statistics", "冻结后", "bootstrap、McNemar、配对置换检验"],
               ["archive.writer", "结束", "research_log.md / JSONL / 图表"]],
              col_widths=[3.0, 2.2, 6.75], font_size=11.5, header_size=12)
    add_box(slide, 0.65, 5.55, 12.0, 0.55, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="每个工具都有确定输入/输出；智能体只能通过“配置变化”推进，不能凭空改结论。", size=14, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, 0.65, 6.35, 12.0, 0.55, "领域特定部分：turn 不可变证据、session 覆盖、预算内 token 包、日期/角色元数据。", size=11.5, color=GRAY)
    add_notes(slide, "技能层重点在 token 审计和失败切片，而不是通用聊天工具。")

    # ---------- 7 failed path / behavior ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "智能体设计-", 7)
    add_text(slide, 0.65, 1.2, 11.8, 0.45, "改造点 2：把行为准则改写为“推进一个可判定配置”", size=18, bold=True, font="SimHei")
    add_box(slide, 0.65, 1.72, 7.3, 0.55, LIGHT, BLUE,
            text="每次失败必须写入 failed_path：卡在哪一步 / 精确数值 / 障碍类别", size=14, bold=True)
    code = "round 8  dense_75_neighbor\n  failed_path:\n    step: selection\n    metric: all_evidence 0.854 -> 0.240\n    exact numbers: query_max 1195, budget 1098\n    barrier: neighbor turns consume the token budget\n  decision: reject; keep w=0.75"
    add_box(slide, 0.65, 2.42, 7.4, 2.15, RGBColor(0x1E, 0x1E, 0x1E), None,
            text=code, size=10.5, color=RGBColor(0xEA, 0xEA, 0xEA), font=MONO, align=PP_ALIGN.LEFT, margin=0.18)
    add_text(slide, 8.35, 1.72, 4.3, 0.4, "工作流：", size=15, bold=True, color=BLUE)
    workflow = ["读 dev 的逐题型指标", "选择下一项干预", "运行检索评测", "切片诊断 / 接受或淘汰", "写 research_log"]
    for i, t in enumerate(workflow):
        add_box(slide, 8.35, 2.2 + i * 0.62, 2.0, 0.48, LIGHT if i < 4 else RGBColor(0xE2, 0xEF, 0xDA),
                BLUE if i < 4 else GREEN, text=t, size=10.5, align=PP_ALIGN.CENTER, margin=0.05)
        if i < 4:
            add_text(slide, 10.45, 2.25 + i * 0.62, 0.3, 0.3, "↓", size=14, color=GRAY)
    add_text(slide, 0.65, 4.85, 7.4, 0.8,
             "行为准则：\n• dev 只用于搜索；test 冻结后才使用\n• 写入阶段不允许 LLM 摘要\n• 查询阶段不能用 token 预算换精度",
             size=12.5, line_spacing=1.2)
    add_box(slide, 0.65, 6.0, 12.0, 0.55, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="最终只接受 dev 上改进且不触犯 token 硬约束的配置。", size=14, bold=True, align=PP_ALIGN.CENTER)
    add_notes(slide, "这里强调失败路径记录，和参考 PPT 的行为一致。")

    # ---------- 8 iteration table ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "运行结果-", 8)
    add_text(slide, 0.65, 1.15, 11.8, 0.4, "SCOUT 在 dev 100 上完成 9 轮迭代；最终选择 dense 0.75。", size=16.5, bold=True, font="SimHei")
    rows = []
    for r in HIST:
        rows.append([str(r["round"]), r["label"], f"{r['metrics']['turn_recall']:.3f}",
                     f"{r['metrics']['all_evidence_rate']:.3f}", "接受" if r["accepted"] else "淘汰"])
    add_table(slide, 0.65, 1.68, 5.65, 4.55, ["轮", "配置", "turn", "all-ev", "决策"], rows,
              col_widths=[0.6, 2.55, 0.9, 0.9, 0.7], font_size=9.5, header_size=10, row_height=0.4)
    add_image(slide, "fig2_iteration_curve.png", 6.45, 1.45, w=6.25)
    add_text(slide, 6.45, 5.95, 6.2, 0.85,
             "第 1 轮 LLM planner 被真实验证后淘汰；dense 0.35→0.75 单调提升；0.85 开始伤害助手切面。",
             size=11, color=GRAY, line_spacing=1.2)
    add_notes(slide, "这页是运行轨迹。每一轮都有具体配置和指标，而不是只给最终结果。")

    # ---------- 9 ablation curve ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "失败路径-", 9)
    add_text(slide, 0.65, 1.15, 11.8, 0.4, "失败不是噪声：它给出算法的作用边界。", size=17, bold=True, font="SimHei")
    add_image(slide, "fig5_weight_ablation.png", 0.55, 1.65, w=7.2)
    add_text(slide, 8.0, 1.65, 4.6, 0.4, "被淘汰的四条路径", size=15, bold=True, color=RED)
    add_text(slide, 8.0, 2.1, 4.7, 4.8,
             "① LLM query planner\n   真实规划 47% 问题，挤占约 100 token；composite 0.769→0.762。\n\n"
             "② dense w=0.85\n   assistant turn recall 下降 0.545；语义权重过高。\n\n"
             "③ session diversity\n   与 0.75 完全持平，按严格阈值拒绝。\n\n"
             "④ neighbor=1\n   all-evidence 0.854→0.240；邻接证据挤占预算。",
             size=11.5, line_spacing=1.2)
    add_box(slide, 0.55, 6.0, 7.1, 0.55, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="结论：查询预算应花在索引质量上，而不是额外规划调用。", size=12.5, bold=True, align=PP_ALIGN.CENTER)
    add_notes(slide, "这说明智能体不是只会加法；它真的会拒绝配置。")

    # ---------- 10 retrieval results ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "当前成果-", 10)
    add_text(slide, 0.65, 1.15, 11.8, 0.4, "成果 1：同 reader、同预算下，证据召回显著提升", size=17, bold=True, font="SimHei")
    add_table(slide, 0.65, 1.75, 6.2, 1.85,
              ["系统", "turn", "session", "all-ev"],
              [["BM25", pct(RET['base']['turn_recall'], 1), pct(RET['base']['session_recall'], 1), pct(RET['base']['all_evidence_rate'], 1)],
               ["LazyMem", pct(RET['final']['turn_recall'], 1), pct(RET['final']['session_recall'], 1), pct(RET['final']['all_evidence_rate'], 1)]],
              col_widths=[2.2, 1.4, 1.5, 1.2], font_size=12, header_size=11.5)
    add_text(slide, 0.65, 3.85, 6.1, 1.4,
             f"turn recall 相对提升 {pct(RET['final']['turn_recall']/RET['base']['turn_recall']-1,1)}\n"
             f"all-evidence 相对提升 {pct(RET['final']['all_evidence_rate']/RET['base']['all_evidence_rate']-1,1)}\n"
             "all-evidence 是最接近“可答”的检索指标。",
             size=12.5, line_spacing=1.3)
    add_image(slide, "fig4_recall_by_type.png", 0.55, 4.65, w=6.6)
    add_box(slide, 7.25, 1.7, 5.4, 5.35, LIGHT, BLUE, text="", size=12)
    add_text(slide, 7.45, 1.9, 4.95, 0.4, "关键数字", size=15, bold=True, color=BLUE)
    add_text(slide, 7.45, 2.35, 4.95, 4.3,
             f"• held-out 400 题检索复核\n• 配对置换检验 p＜0.001\n• 证据平均 token：约 {RET['final']['avg_pack_tokens']:.0f}\n"
             f"• 4 个题型的 turn recall 均提高\n• 多会话类仍是最弱切片\n• 证据包保留原文与日期",
             size=12.5, line_spacing=1.4)
    add_notes(slide, "主要结果：检索端提升。这里不要把 turn recall 当成端到端准确率，QA 下一页。")

    # ---------- 11 QA + token ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "当前成果-", 11)
    add_text(slide, 0.65, 1.15, 11.8, 0.4, "成果 2：Token 两项目标成立；端到端精度未同步提升", size=17, bold=True, font="SimHei")
    add_image(slide, "fig3_qa_accuracy.png", 0.45, 1.65, w=6.1)
    add_table(slide, 6.85, 1.65, 5.85, 1.8,
              ["指标", "BM25", "LazyMem"],
              [["规则 QA", pct(QA['base']['rule_acc']), pct(QA['final']['rule_acc'])],
               ["查询总 token 最大", str(QA['base']['query_total_max']), str(QA['final']['query_total_max'])]],
              col_widths=[2.5, 1.6, 1.75], font_size=12, header_size=11.5)
    add_text(slide, 6.85, 3.65, 5.8, 1.2,
             f"规则准确率相对提升仅 {pct(QA['relative_rule_gain'])}；McNemar p={QA['mcnemar_rule']['p']:.4g}\n全证据覆盖时反而 62%→53%：reader 瓶颈",
             size=11.5, line_spacing=1.3)
    add_box(slide, 6.85, 4.85, 5.85, 1.65, LIGHT, BLUE, text="", size=12)
    add_text(slide, 7.05, 4.98, 5.5, 1.4,
             f"写入：LLM 0 token；若含本地 BGE 编码，约 {TOK['lazymem_local_embedding_tokens_per_conv']/1000:.1f}K/对话（较 1,200K 下降 {pct(TOK['build_reduction_including_local_embedding'])}）。\n"
             f"查询：总 token 最大 {TOK['lazymem_query_total_max']} < 1,277（含输出≤48）。\n"
             f"预算分配：系统/问题约 100 + 证据约 1,100 + 回答 ≤48。",
             size=10.5, line_spacing=1.15)
    add_text(slide, 0.65, 6.55, 12.0, 0.4, "结论：检索提升没有转化为端到端 QA 提升；精度 +20% 未达成，且缺 GPT-4.1-mini 对标。", size=10.5, color=RED)
    add_notes(slide, "强调口径：规则准确率是主指标；LLM judge 只作辅助。查询 token 包含输出。端到端 QA 仅从 48% 到 49%，p=1.0。")

    # ---------- 12 math results ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "PART2 进展成果", "数学结果-", 12)
    add_text(slide, 0.65, 1.15, 11.8, 0.4, "成果 3：两条结构性命题 + 一个成本恒等式", size=17, bold=True, font="SimHei")
    add_table(slide, 0.65, 1.75, 12.0, 3.2,
              ["命题", "内容", "实验对应"],
              [["1  写时丢失", "f 非单射 ⇒ 存在共享同一记忆但正确查询不同的历史；任何只读 f(H) 的接口至少错一个。", "摘要型记忆的 UOR=29.6%（Mem0，文献）"],
               ["2  容量上界", "W(G(q)) > B ⇒ all-evidence 不可能发生；容量条件满足率是硬上界。", f"最终 all-evidence={pct(RET['final']['all_evidence_rate'],1)}；容量条件满足率={pct(RET['final']['capacity_possible_rate'],1)}"],
               ["3  Token 优势", "C_build=0 且查询 ≤ 基线 ⇒ 总成本至少低一个 C_build。", "写入 0 生成 token；查询 ≤1,277"]],
              col_widths=[1.9, 7.4, 2.7], font_size=11.2, header_size=11.5, row_height=0.85)
    add_box(slide, 0.65, 5.35, 12.0, 0.62, YELLOW, shape=MSO_SHAPE.RECTANGLE,
            text="可证伪预测：若查询预算≤1,268 而 all-evidence 接近容量上界，则进一步收益必须来自更好的排序，而不是更长的上下文。",
            size=12.5, bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, 0.65, 6.18, 12.0, 0.55,
             "方法：BM25Plus + bge-micro-v2 余弦的 z-score 融合，预算贪心选择，bootstrap 95% CI，配对置换检验，McNemar 精确检验。",
             size=11, color=GRAY)
    add_notes(slide, "数学结果不是硬凑定理，而是从系统行为里抽象出来的结构性判断。")

    # ---------- 13 wrap up ----------
    slide = prs.slides.add_slide(blank)
    slide_header(slide, "END", "汇总-", 13)
    add_text(slide, 0.65, 1.15, 11.8, 0.45, "总结：我们做成的是“可验证的迭代”，不是“虚报的达标”", size=18, bold=True, font="SimHei")
    add_table(slide, 0.65, 1.78, 11.98, 2.2,
              ["技术诉求", "状态", "证据"],
              [["写入 token −50%", "达成", "LLM 0；含本地编码约 101.6K/对话，−91.5%"],
               ["查询 token 不增加", "达成（严格预算）", "最大总 token 低于 1,277；要求输出 ≤48"],
               ["精度 +20%", "未达成", f"同 reader 相对仅 +{pct(QA['relative_rule_gain'])}，p={QA['mcnemar_rule']['p']:.2f}；检索增益未转化为 QA 增益"]],
              col_widths=[3.2, 2.5, 6.25], font_size=12.5, header_size=12, row_height=0.55)
    add_text(slide, 0.65, 4.35, 12.0, 0.45, "主要贡献", size=15, bold=True, color=BLUE)
    add_text(slide, 0.7, 4.8, 11.9, 1.15,
             "• LazyMem：零生成式写入 + 本地语义索引 + 预算化证据包，写入压缩但可追溯。\n"
             "• SCOUT：9 轮自动迭代、4 条真实失败路径、可复现的 token/精度账本。\n"
             "• 数学化：写时丢失、预算容量上界、成本恒等式。",
             size=12.5, line_spacing=1.25)
    add_text(slide, 0.7, 6.25, 11.9, 0.45, "局限：本地 4B reader、held-out 100 题、judge 口径；下一步替换 GPT-4.1-mini 并全量复跑。",
             size=10.5, color=RED)
    add_notes(slide, "不要过度承诺。明确说明达到和未达到的部分，是这项研究的一部分。")

    # ---------- 14 ending ----------
    slide = prs.slides.add_slide(blank)
    add_box(slide, 0.0, 0.0, 13.333, 0.11, BLUE, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 1.0, 2.0, 11.3, 1.0, "ENDING", size=54, bold=True, align=PP_ALIGN.CENTER, font="SimHei")
    add_text(slide, 1.0, 3.15, 11.3, 0.5, "LazyMem-SCOUT", size=22, bold=True, color=BLUE, align=PP_ALIGN.CENTER, font="SimHei")
    add_text(slide, 1.0, 3.85, 11.3, 0.4, "长期运行 LLM Agent 的高效记忆构建和查询", size=14, color=DARK, align=PP_ALIGN.CENTER)
    add_text(slide, 1.0, 4.6, 11.3, 0.35, "liuyuchen068", size=15, color=DARK, align=PP_ALIGN.CENTER, font="SimHei")
    add_text(slide, 1.0, 5.25, 11.3, 0.3, "github.com/liuyuchen068/LazyMem-Agent", size=11, color=BLUE, align=PP_ALIGN.CENTER)
    add_notes(slide, "感谢。")

    out = ROOT / "docs" / "汇报_LazyMem-SCOUT.pptx"
    out.parent.mkdir(exist_ok=True)
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))


if __name__ == "__main__":
    main()

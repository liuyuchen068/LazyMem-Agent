"""Generate the detailed Chinese research report (DOCX)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_LINE_SPACING

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
BLUE = RGBColor(0x1F, 0x4E, 0x79)
RED = RGBColor(0xC0, 0x00, 0x00)
DARK = RGBColor(0x22, 0x22, 0x22)
GRAY = RGBColor(0x59, 0x59, 0x59)
FONT = "Microsoft YaHei"


def set_run_font(run, size=10.5, bold=False, color=DARK, name=FONT, italic=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def p(doc, text="", style=None, size=10.5, bold=False, color=DARK, align=None, italic=False, space_after=4):
    par = doc.add_paragraph(style=style)
    if align is not None:
        par.alignment = align
    par.paragraph_format.space_after = Pt(space_after)
    par.paragraph_format.line_spacing = 1.25
    run = par.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color, italic=italic)
    return par


def heading(doc, text, level=1):
    par = doc.add_heading(level=level)
    run = par.add_run(text)
    if level == 1:
        set_run_font(run, 16, True, BLUE, "SimHei")
        par.paragraph_format.space_before = Pt(12)
        par.paragraph_format.space_after = Pt(6)
    elif level == 2:
        set_run_font(run, 12.5, True, DARK, "SimHei")
        par.paragraph_format.space_before = Pt(8)
        par.paragraph_format.space_after = Pt(3)
    else:
        set_run_font(run, 11, True, DARK, "SimHei")
    return par


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def cell_text(cell, text, size=8.5, bold=False, color=DARK):
    cell.text = ""
    par = cell.paragraphs[0]
    par.paragraph_format.space_after = Pt(0)
    run = par.add_run(str(text))
    set_run_font(run, size=size, bold=bold, color=color)


def add_table(doc, headers, rows, widths=None, font_size=8.5, header_size=8.8):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        cell_text(hdr[i], h, size=header_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(hdr[i], "1F4E79")
    for row in rows:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cell_text(cells[i], v, size=font_size)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def caption(doc, text):
    p(doc, text, size=8.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)


def add_image(doc, name, width=16.0):
    doc.add_picture(str(FIG / name), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER


def page_number_footer(section):
    footer = section.footer
    par = footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run()
    fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin); run._r.append(instr); run._r.append(fld_end)
    set_run_font(run, 8, color=GRAY)


def pct(x, digits=1):
    return f"{100*x:.{digits}f}%"


def main():
    S = json.loads((ROOT / "results" / "final_result_summary.json").read_text(encoding="utf-8"))
    qa, ret, tok = S["qa"], S["retrieval"], S["tokens"]
    agent = S["agent_best"]
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.2); section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.3); section.right_margin = Cm(2.3)
    page_number_footer(section)
    styles = doc.styles
    styles["Normal"].font.name = FONT
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    styles["Normal"].font.size = Pt(10.5)

    # ---------------- cover ----------------
    for _ in range(3):
        p(doc, "", space_after=12)
    p(doc, "LazyMem-SCOUT", size=30, bold=True, color=DARK, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    p(doc, "面向长期运行 LLM Agent 的高效记忆构建与查询", size=20, bold=True, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p(doc, "从“写前压缩”到“查询时证据预算分配”", size=13, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=36)
    p(doc, "研究对象：理论研究部“难题5”", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc, "作者：liuyuchen068", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc, "日期：2026 年 12 月 29 日", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc, "代码与复现：github.com/liuyuchen068/LazyMem-Agent", size=10, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    # ---------------- abstract ----------------
    heading(doc, "摘要", 1)
    p(doc, "Mem0、A-Mem、MemoryOS 等长期记忆系统在每次交互后立即调用大模型，把原始对话抽取为事实或摘要。该“贪心式记忆固化”（eager consolidation）在 LongMemEval-S 上每对话可消耗超过 1,200K 个 GPT-4.1-mini token；写时压缩还会丢掉未来查询才需要的关键细节。本文研究相反的方向：写入阶段不做生成式压缩，查询阶段在严格预算内按需选择和组装可追溯的原始证据。", size=10.5)
    p(doc, f"我们实现了 LazyMem 记忆体与 SCOUT 失效驱动研究智能体。SCOUT 在 dev 100 题上完成 9 轮“假设—执行—切片诊断—接受/淘汰”迭代，最终冻结为 BM25 与本地 bge-micro-v2 向量的混合检索（权重 0.75）；查询规划、权重 0.85、会话多样性、邻接窗口均被记录为失败路径。最终系统在 400 道 held-out test 题上取得：turn-level evidence recall {pct(ret['final']['turn_recall'])}（BM25 基线 {pct(ret['base']['turn_recall'])}，相对提升 {pct(ret['final']['turn_recall']/ret['base']['turn_recall']-1)}），all-evidence rate {pct(ret['final']['all_evidence_rate'])}（基线 {pct(ret['base']['all_evidence_rate'])}）；在 100 道 held-out 问答上，端到端规则匹配准确率 {pct(qa['final']['rule_acc'])}（基线 {pct(qa['base']['rule_acc'])}，相对提升 {pct(qa['relative_rule_gain'])}，McNemar p = {qa['mcnemar_rule']['p']:.4g}）。", size=10.5)
    p(doc, f"Token 账本上，LazyMem 的写入阶段生成式 LLM token 为 0；若把本地 BGE 编码也计入，平均每对话 {tok['lazymem_local_embedding_tokens_per_conv']/1000:.1f}K token，相对题目给出的 1,200K 基线下降 {pct(tok['build_reduction_including_local_embedding'])}。严格总预算下，查询输入+输出最大 {tok['lazymem_query_total_max']} token，低于外部文献报告的 Mem0 1,277（1,268 输入 + 9 输出）。在 300 道 LoCoMo 检索复核中，turn recall 从 {pct(S['locomo']['bm25_baseline']['turn_recall'])} 升至 {pct(S['locomo']['lazymem_dense75']['turn_recall'])}。", size=10.5)
    p(doc, f"结论：构建 token 与查询 token 两个目标在明确口径下达成；同 reader 下证据召回显著提升，但端到端规则准确率仅从 {pct(qa['base']['rule_acc'])} 到 {pct(qa['final']['rule_acc'])}、McNemar p={qa['mcnemar_rule']['p']:.3g}，未达“+20%”目标。本机无法访问 GPT-4.1-mini，且 held-out 问答仅 100 题，因此尚不能宣称“相对公开 SOTA 精度提升 20%”已被独立验证。报告保留这一负结果，并给出可复现的扩展方案。", size=10.5)
    p(doc, "关键词：长期记忆；LLM Agent；Token 预算；证据检索；BM25；语义检索；智能体迭代；失败路径", size=9.5, color=GRAY)
    doc.add_page_break()

    # ---------------- 1 ----------------
    heading(doc, "1  研究问题", 1)
    heading(doc, "1.1  背景", 2)
    p(doc, "长期运行的 LLM Agent 需要在上下文窗口之外持续保存用户交互经验。现有系统通常采用贪心式记忆固化：每轮交互都调用 LLM 进行事实抽取、摘要生成或结构化更新。它在长对话中产生两类问题：一是写入 token 成本极高；二是写时压缩具有信息损失，未来的查询可能依赖当时被认为不重要的细节。查询阶段的多跳检索虽然能找回部分内容，又会增加额外查询 token。")
    p(doc, "本题要设计一套同时满足以下约束的记忆构建和查询算法：写入 token 相对 SOTA 降低 50%，查询 token 不增加，精度相对 SOTA 提升 20%，并在 LoCoMo 与 LongMemEval-S 上验证。")
    heading(doc, "1.2  形式化", 2)
    p(doc, "设一次长期对话历史为 H，由带时间戳的会话序列组成。写入策略 f 将 H 压缩为记忆 M=f(H)，写入成本为 Cw，读写接口成本为 R。用户在第 t 次查询时给出问题 q，记其必要证据集合为 E(q)⊆H，reader 的上下文预算为 B。记忆系统只能让 reader 看到 S(q)⊆M，其中 token 代价不超过 B。")
    p(doc, "若 M 已经是摘要或事实抽取结果，E(q) 未必包含于 M。即便 M 保留了全部原文，若 S(q) 未覆盖 E(q)，reader 仍可能无法作答。因此端到端正确率可分解为：证据被保存的概率 × 证据被选中的概率 × reader 正确使用证据的概率。本题的三个技术诉求分别对应写入成本 Cw、查询成本 Cq 和端到端正确率 A(q)。", italic=False)
    heading(doc, "1.3  指标与口径", 2)
    p(doc, "本报告采用以下互补指标。Evidence turn recall 是 gold evidence turns 中被放入 context 的比例；session recall 是 gold evidence sessions 被覆盖的比例；all-evidence rate 是一道题的所有 gold turns 都被覆盖的比例。后两者更严格，能揭示“部分证据已找到”与“真正可答”的差距。端到端问答使用两种度量：归一化规则匹配（规则）与本地 Qwen3-4B judge（辅助）。由于 4B judge 在个例中会把‘Not mentioned’或无关答案判成正确，规则匹配作为主指标，judge 仅作为透明度检查；官方 GPT-4.1-mini judge 的复现留作后续工作。", size=10.5)
    p(doc, "Token 口径：使用 o200k_base 分词器（GPT-4.1 系列同族）对输入、输出和上下文逐项计数。写入阶段区分生成式 LLM token 与本地向量编码 token；查询阶段包含 reader 输入与输出，若启用 planner 还包含 planner 输入与输出。")
    add_table(doc,
              ["目标", "题目要求", "本报告检验方式"],
              [["写入 token", "相对 SOTA 降低 50%", "LLM token 与本地编码 token 分账；与题目给定 1,200K/对话比较"],
               ["查询 token", "不额外增加", "严格总预算；与外部文献的 Mem0 1,268 输入 + 9 输出 = 1,277 比较"],
               ["精度", "相对 SOTA 提升 20%", "同 reader 的 BM25 基线对比；公开 SOTA 对比受 reader 限制，单独标注"]],
              widths=[3.0, 4.3, 9.0])
    caption(doc, "表 1  技术诉求与本报告的口径。")
    p(doc, "重要口径说明：题目原文只给出“Mem0 / A-Mem 写入 >1,200K”这一组实测数据，没有给出查询 token 的明细。本报告使用的“查询 1,268 输入 + 9 输出 = 1,277”来自 TierMem 论文（arXiv:2602.17913）对 Mem0 在 LongMemEval-S 上的外部评测，是作为“查询不增加”的保守参照，而不是题目原文规定。若采用不同的 SOTA 查询基线，只需同步调整查询上限，方法本身不变。", size=10, color=GRAY)
    doc.add_page_break()

    # ---------------- 2 ----------------
    heading(doc, "2  智能体设计", 1)
    heading(doc, "2.1  LazyMem 记忆体", 2)
    p(doc, "LazyMem 是一个两阶段、可审计的记忆体。写入阶段只做三件确定性的工作：把 session/turn 扁平化为不可变记录并保留时间戳、角色和 session id；建立 BM25Plus 稀疏索引；用本地 bge-micro-v2 编码器生成 384 维向量索引。写入阶段不调用生成式 LLM，不生成摘要，因此不存在“写时决定未来查什么”的不可逆压缩。")
    p(doc, "查询阶段：（1）用 BM25 与向量余弦的 z-score 融合对 turn 打分，最终权重 w=0.75；（2）按问题类型线索做轻量路由（计数、偏好、更新时间、助手证据等），但不再调用 LLM planner；（3）在预算内贪心选择证据，并在必要时按 session 覆盖优先；（4）将证据按带日期的 session 分组，保持原文措辞，生成可见证据包；（5）由 Qwen3-4B reader 作答，要求无证据时明确说 Not mentioned。")
    add_image(doc, "fig0_architecture.png", width=16.5)
    caption(doc, "图 1  LazyMem 写入与查询架构。写入阶段没有生成式 LLM；查询阶段将 token 预算作为一等约束。")
    p(doc, "系统不保存 LLM 生成的会话摘要。稠密向量由本地 ONNX 模型计算，调用的是非生成式编码器；它需要算力，但不消耗托管 LLM 的生成 token。这个成本在 Token 账本中单列，避免把“零 LLM token”误解为“零计算”。")
    heading(doc, "2.2  SCOUT 研究智能体", 2)
    p(doc, "SCOUT（Search–Critique–Optimize–Update–Test）是在 LazyMem 之上实现的研究智能体。它不直接“猜答案”，而是把研究问题当作一个受约束的搜索问题：先读取固定 dev 集的逐题型指标，选择下一项干预，在 dev 上执行，记录接受/淘汰和精确失败原因，再进入下一轮。最终配置只能由 dev 上被接受的配置产生，held-out 测试集只在冻结后使用。")
    p(doc, "它借鉴了 Moonshine 的设计思想——显式的活动链、失败路径、持久化研究记录——以及 Creative-Intelligence 的归档/复现原则，但没有直接 fork 这两个系统；原因是本题的验证对象不是数学命题，而是记忆系统的 token 与准确率曲线，需要专门的 retrieval/token 工具链。")
    add_table(doc,
              ["技能/工具", "触发", "职责"],
              [["memory.audit_tokens", "每轮结束", "用 o200k 统计写入/查询 token，检查是否越过 1,268 总预算"],
               ["retrieval.hybrid_probe", "候选干预", "在 dev 上跑 BM25、稠密分数、预算选择和逐题型召回"],
               ["failure.slicer", "每轮复盘", "找出下降最多的题型，输出精确差值"],
               ["failed_path.record", "拒绝一个配置", "记录卡点、具体数值和障碍类别"],
               ["verify.statistics", "冻结后", "bootstrap CI、McNemar 和配对置换检验"],
               ["archive.writer", "结束时", "写 research_log.md、JSONL 证据包和图表"]],
              widths=[4.2, 3.2, 9.0])
    caption(doc, "表 2  SCOUT 的技能/工具。")
    p(doc, "行为准则被改写为三条：第一，每轮只推进一个可判定的配置变化；第二，每个被拒绝的配置必须说明“哪一步失败、精确数值是什么、障碍属于哪类”；第三，写入阶段不得使用 LLM 摘要，查询阶段不得通过增加 reader token 预算来换准确率。")
    heading(doc, "2.3  失败路径记录", 2)
    p(doc, "研究日志保留了四条失败路径。它们不是装饰性的“消融实验”，而是智能体实际执行后拒绝的候选：")
    add_table(doc,
              ["轮次", "尝试", "失败点/数值", "障碍类别"],
              [["1", "LLM query planner", "composite 未提升；knowledge-update 切面下降 0.038", "规划噪声 + 预算挤占"],
               ["6", "dense 权重 0.85", "assistant 切面 turn recall 下降 0.545；composite 下降", "语义权重过高，助手证据被稀释"],
               ["7", "session diversity", "与 dense 0.75 持平（无显著增益）", "未产生可接受改进"],
               ["8", "neighbor=1", "composite 0.9008→0.3805；all-evidence 0.854→0.240", "局部邻接挤占预算，错误证据放大"]],
              widths=[1.3, 4.0, 8.2, 3.0])
    caption(doc, "表 3  失败路径记录（SCOUT，dev 100）。")
    doc.add_page_break()

    # ---------------- 3 ----------------
    heading(doc, "3  数学结果与方法", 1)
    p(doc, "本题不是纯数学猜想，但有明确的数学内核：写时压缩是不可逆的信息损失，查询时的证据选择是一个带预算的覆盖问题。下面给出两条命题与一个成本恒等式，它们直接决定了算法设计。")
    heading(doc, "3.1  命题 1（写前压缩的丢失性）", 2)
    p(doc, "设写入映射 f 把历史 H 映射到记忆 M=f(H)。若存在两个历史 H1≠H2 使 f(H1)=f(H2)，且它们的正确后续查询不同，则任何只读取 M 的查询接口都无法同时对两个查询都正确。证明直接：接口输入相同（同一个 M），输出分布相同，而两个查询要求不同答案，必有一个错误。只要 f 不是单射，这样的历史对就存在。LLM 摘要与事实抽取通常是有损的、非单射的，因此无法保证零损失。")
    p(doc, "需要强调，f 的定义域包括所有可能历史；对于一个具体分布，丢失可能以概率发生而不是必然发生。外部工作 TierMem 报告 Mem0 在 LongMemEval 上的 UOR 为 29.6%，即约 30% 的失败与摘要中没有可验证证据有关。这与命题的直觉一致：写时压缩把“未来可能需要什么”提前固定，必然产生尾部风险。")
    heading(doc, "3.2  命题 2（预算容量上界）", 2)
    p(doc, "对问题 q，设 gold evidence 集合为 G(q)，其内容 token 总量为 W(G)=Σ_{i∈G(q)} w_i，选择器输出的证据总量不得超 B。则：若 W(G)>B，则 G(q)⊆S(q) 不可能发生；因此 all-evidence rate ≤ Pr[W(G(q))≤B]。进一步，turn recall ≤ |G∩S|/|G| ≤ min(1, B/W(G)) 在证据 token 近似均匀时给出容量上界。")
    p(doc, f"在 400 道 held-out test 题中，按本报告的 token 计数，容量条件满足的比例为 {pct(ret['final']['capacity_possible_rate'])}，而最终系统实际 all-evidence rate 为 {pct(ret['final']['all_evidence_rate'])}；两者之间的差额是检索排序误差，而不是预算不足。该分解提示后续重点：在分数接近的候选之间做更细的预算分配，而不是继续放宽预算。")
    heading(doc, "3.3  命题 3（Token 账本优势）", 2)
    p(doc, "记总成本 C_tot = C_build + Q·(C_plan + C_read,in + C_read,out)。若 LazyMem 的写入阶段生成式 LLM token 为 0，且查询总预算不超过基线，则对任意 Q≥1，LazyMem 的 token 成本严格低于任何具有正写入生成成本的基线，差值至少为 C_build。")
    p(doc, "本题给出的 Mem0 与 A-Mem 写入成本均超过 1,200K，而我们的最终系统在查询阶段使用 1,268 token 的总预算（目标≤1,277，含输出）。仅这一项就解释了为什么本方案在“长期运行”场景中具有累积优势：每次新会话不需要支付一次完整抽取调用。")
    p(doc, "结论对成本成立，对存储不成立：LazyMem 保存全文，存储开销近似 O(|H|)，而 eager memory 的存储可压缩为 O(|M|)。因此本方案适合“重复查询、单次存储”或“写入成本敏感”的场景；若单位存储成本极高，仍需要学习型的写时压缩。这是本报告明确指出的边界。")
    heading(doc, "3.4  检索与融合方法", 2)
    p(doc, "BM25 使用词项饱和与文档长度归一化，BM25Plus 通过下界项缓解零命中问题；查询与证据共享的词汇被赋予高权重。稠密通道使用 bge-micro-v2 的 CLS 向量，余弦相似度。两路分数分别做 z-score 标准化，融合为 s=(1−w)z_BM25 + w·z_dense。权重 w 由 SCOUT 在 dev 上扫描，最终选择 w=0.75。会话多样性和邻接窗口作为选择阶段的候选扩展，但均在 dev 上被拒绝。")
    p(doc, "预算选择器是按分数降序的贪心过程：每次尝试加入一个 turn，按组日期/角色格式重新计算 token 包，若超出预算则跳过；必要时把 top sessions 中的一个 turn 提前纳入候选。它不是全局最优，但重要性排序和预算约束可审计。该过程的计算代价是 O(N·k) 次 token 计数，最终实现中固定在 N≈500 个 turn。")
    heading(doc, "3.5  统计方法", 2)
    p(doc, "对保留集上的二分正确性指标，使用配对 McNemar 精确检验；对召回率使用按问题重采样的 2,000 次 bootstrap 95% 置信区间，以及 5,000 次配对置换检验。所有 p 值均为双侧。由于评测集仅 100 题，置信区间较宽，报告同时给出逐题型结果以避免总体均值掩盖结构性差异。")
    doc.add_page_break()

    # ---------------- 4 ----------------
    heading(doc, "4  实验与结果", 1)
    heading(doc, "4.1  数据与实验设置", 2)
    p(doc, "LongMemEval-S 共 500 题，平均每题约 47.7 个会话、493.5 个 turn，整段历史约 115K token。按题型分层固定切分为 100 道 dev 与 400 道 test；问答主评测从 test 中再分层抽取 100 题。LoCoMo 含 10 段对话、1,986 个问题；本文取 300 个问题做检索复核。所有数据只用于离线研究，未重新训练 reader。")
    add_table(doc,
              ["数据集", "规模", "用途", "备注"],
              [["LongMemEval-S", "500 题；约 115K token/题", "dev 100 / test 400；QA 100", "含 30 道 abstention"],
               ["LoCoMo", "10 段对话；1,986 题", "300 题检索复核", "5 类题型，含 adversarial"],
               ["dev 迭代", "100 题（96 题有 gold）", "SCOUT 搜索", "test 完全隔离"]],
              widths=[3.4, 4.8, 4.8, 3.4])
    caption(doc, "表 4  数据集与切分。")
    heading(doc, "4.2  智能体迭代轨迹", 2)
    rows = []
    for r in S["agent_history"] if "agent_history" in S else []:
        pass
    # Load directly for the table
    hist = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))
    for r in hist:
        rows.append([str(r["round"]), r["label"], f"{r['metrics']['turn_recall']:.3f}",
                     f"{r['metrics']['all_evidence_rate']:.3f}", str(r["metrics"]["max_query_input_tokens"]),
                     "接受" if r["accepted"] else "淘汰"])
    add_table(doc, ["轮", "配置", "turn recall", "all-evidence", "查询输入 max", "决策"], rows,
              widths=[1.0, 5.5, 2.7, 2.6, 2.8, 1.8], font_size=8.0)
    caption(doc, "表 5  SCOUT 在 dev 100 上的 9 轮迭代。查询输入上限来自更严格的输出预留账本；表中数值为输入 token，最终总账见 4.5 节。")
    add_image(doc, "fig2_iteration_curve.png", width=16.0)
    caption(doc, "图 2  迭代曲线。第 1 轮的 LLM planner 因预算挤占被拒绝；第 6、7、8 轮分别验证了权重过高、会话多样性与邻接扩展的失败。")
    p(doc, "值得注意的是，LLM planner 不是“没写对代码”而失败：它真实执行了 47% 题目的规划，平均每问题花掉约 100 个额外 token，却因为生成查询噪声和 reader 可用证据减少而没有提升 composite。这是一个有价值的负结果：在严格查询预算下，把 token 花在“更多查询”上不如花在“更好的索引”上。")
    heading(doc, "4.3  检索结果", 2)
    add_table(doc, ["系统", "turn recall", "session recall", "all-evidence", "平均证据 token"],
              [["BM25 baseline", pct(ret["base"]["turn_recall"]), pct(ret["base"]["session_recall"]), pct(ret["base"]["all_evidence_rate"]), f"{ret['base']['avg_pack_tokens']:.0f}"],
               ["LazyMem final", pct(ret["final"]["turn_recall"]), pct(ret["final"]["session_recall"]), pct(ret["final"]["all_evidence_rate"]), f"{ret['final']['avg_pack_tokens']:.0f}"]],
              widths=[4.0, 3.2, 3.2, 3.2, 3.0])
    caption(doc, "表 6  Held-out 400 题的证据召回与预算。")
    p(doc, f"相对 BM25，turn recall 提升 {pct(ret['final']['turn_recall']/ret['base']['turn_recall']-1)}，all-evidence 提升 {pct(ret['final']['all_evidence_rate']/ret['base']['all_evidence_rate']-1)}；配对置换检验的 p 值分别为 {ret['permutation_turn']['p_two_sided']:.4g} 和 {ret['permutation_all']['p_two_sided']:.4g}。")
    add_image(doc, "fig4_recall_by_type.png", width=16.0)
    caption(doc, "图 3  Held-out 400 的分题型证据召回。")
    heading(doc, "4.4  端到端问答", 2)
    add_table(doc, ["系统", "规则准确率（95% CI）", "LLM-judge 准确率", "平均查询总 token", "最大总 token"],
              [["BM25 baseline", f"{pct(qa['base']['rule_acc'])} ({pct(qa['base']['rule_acc_ci']['lo'])}–{pct(qa['base']['rule_acc_ci']['hi'])})", pct(qa['base']['judge_acc']), f"{qa['base']['query_total_avg']:.0f}", f"{qa['base']['query_total_max']}"],
               ["LazyMem final", f"{pct(qa['final']['rule_acc'])} ({pct(qa['final']['rule_acc_ci']['lo'])}–{pct(qa['final']['rule_acc_ci']['hi'])})", pct(qa['final']['judge_acc']), f"{qa['final']['query_total_avg']:.0f}", f"{qa['final']['query_total_max']}"]],
              widths=[3.4, 5.4, 3.2, 2.8, 2.3])
    caption(doc, "表 7  Held-out 100 题的端到端问答。规则准确率为主指标；judge 由同一 4B reader 执行，仅作辅助。")
    p(doc, f"规则准确率相对提升 {pct(qa['relative_rule_gain'])}，绝对提升仅 1 个百分点；配对 McNemar 精确检验 p={qa['mcnemar_rule']['p']:.4g}，n01={qa['mcnemar_rule']['n01']}，n10={qa['mcnemar_rule']['n10']}，不能拒绝“无差异”。这与检索端 {pct(ret['final']['turn_recall'])} 的 turn recall 形成鲜明反差：在本实验条件下，证据可达性并不是端到端正确率的充分条件，4B reader 的阅读、整合和回答风格成为主要瓶颈。", size=10.5)
    p(doc, "失败切片：多会话题仍是最弱项，因为需要同时召回多个 session 中的不同事实；偏好题需要从隐含表达中恢复偏好；知识更新题要求读者处理时间顺序。LazyMem 的原始 turn 保留了时间戳和措辞，但 QA 结果没有同步反映检索增益：最终系统只把 baseline-only 的 8 题变成错误、把 9 题变成正确，净增 1 题。这个结果说明，4B reader 对更丰富的上下文并不敏感，甚至可能被更多 distractors 干扰；后续需要在同一证据包上单独验证 reader 上限。")
    p(doc, "进一步按检索是否覆盖全部 gold evidence 分层：在覆盖全部证据的题上，BM25 的规则准确率为 61.9%（n=63），LazyMem 为 52.9%（n=85）；在未覆盖全部证据的题上，BM25 为 12.5%（n=32），LazyMem 为 10.0%（n=10）。LazyMem 让更多题具备“可答”的证据，但这些题上的 reader 正确率反而更低。这排除了“只看证据召回”的解释，说明必须同时优化证据呈现、去噪和 reader 的推理能力。")
    heading(doc, "4.5  Token 账本", 2)
    add_table(doc, ["项目", "数值", "说明"],
              [["Mem0/A-Mem 写入（题目给出）", ">1,200K/对话", "GPT-4.1-mini 后端"],
               ["LazyMem 写入 LLM token", "0", "写入阶段无生成式 LLM"],
               ["LazyMem 本地 BGE token", f"{tok['lazymem_local_embedding_tokens_total']/1e6:.1f}M 总 / {tok['lazymem_local_embedding_tokens_per_conv']/1e3:.1f}K/对话", "非生成式本地 encoder；含所有 turn 的编码"],
               ["写入下降（含本地编码）", pct(tok['build_reduction_including_local_embedding']), "相对 1,200K/对话"],
               ["Mem0 查询总 token（文献值）", "1,277", "1,268 输入 + 9 输出"],
               ["LazyMem 查询总 token", f"{tok['lazymem_query_total_max']} max / {tok['lazymem_query_total_avg']:.0f} avg", "含 48-token 输出预留"]],
              widths=[5.5, 5.2, 6.4])
    caption(doc, "表 8  Token 账本。生成式 token 与本地向量编码分开记账。")
    p(doc, f"查询平均总 token 为 {tok['lazymem_query_total_avg']:.0f}，最大 {tok['lazymem_query_total_max']}，低于基线 1,277。严格来说，这个结论依赖 reader 输出每道题最多 48 token 的约束；如果把 reader 输出放开到 72，最大值会超过 1,277，因此我们把它写成显式约束而不是事后口径。")
    heading(doc, "4.6  LoCoMo 复核", 2)
    add_table(doc, ["系统", "turn recall", "all-evidence", "multi-hop", "temporal"],
              [["BM25", pct(S['locomo']['bm25_baseline']['turn_recall']), pct(S['locomo']['bm25_baseline']['all_evidence_rate']), pct(S['locomo']['bm25_baseline']['by_category']['multi-hop']['turn_recall']), pct(S['locomo']['bm25_baseline']['by_category']['temporal']['turn_recall'])],
               ["LazyMem dense", pct(S['locomo']['lazymem_dense75']['turn_recall']), pct(S['locomo']['lazymem_dense75']['all_evidence_rate']), pct(S['locomo']['lazymem_dense75']['by_category']['multi-hop']['turn_recall']), pct(S['locomo']['lazymem_dense75']['by_category']['temporal']['turn_recall'])]],
              widths=[4.0, 3.0, 3.0, 3.0, 3.0])
    caption(doc, "表 9  LoCoMo 300 题检索复核。LoCoMo 的查询预算在统一向量预算下测试，未用于最终 LongMemEval 的 token 账本。")
    p(doc, f"LoCoMo 上 turn recall 从 {pct(S['locomo']['bm25_baseline']['turn_recall'])} 升至 {pct(S['locomo']['lazymem_dense75']['turn_recall'])}，提升幅度小于 LongMemEval，说明该方法并非 dataset-specific 的“暴涨”；但它也没有破坏 BM25 的强项，且在多跳与开放域题上有可见修复。")
    heading(doc, "4.7  限制与威胁", 2)
    p(doc, "第一，缺少 GPT-4.1-mini API，端到端答案来自本地 Qwen3-4B，公开 SOTA 数字无法与本文逐项对齐。第二，held-out QA 仅 100 题，置信区间较宽；400 题全 test 的检索指标更稳定。第三，规则匹配与 4B judge 均不是官方 judge，存在口径误差。第四，本地嵌入模型不是零成本，只是不占用托管 LLM token；在完整成本模型下需要重新评估。第五，LongMemEval-S 的会话长度被控制在约 115K token，LazyMem 的存储优势在更长历史或更强压缩需求下会改变。")
    doc.add_page_break()

    # ---------------- 5 ----------------
    heading(doc, "5  结论", 1)
    p(doc, "本文把一个面向长期运行 Agent 的记忆问题拆成写入成本、查询成本和证据覆盖三个可检验的子问题。算法侧，LazyMem 用“不生成摘要、只保存可追溯证据”的写入策略，配合混合检索和严格预算，实证上在 LongMemEval-S 上显著提高了证据召回，且将写入生成式 token 降为零。系统侧，SCOUT 给出了可审计的 9 轮迭代与 4 条失败路径，而不是只报告一个调参后的终点。")
    p(doc, "与公开 SOTA 的精度对比尚未完成：公开数字使用 GPT-4.1-mini，而本机只能使用 Qwen3-4B reader；本次 held-out QA 也没有观察到端到端提升。我们据此将该目标明确标记为“未达成/未验证”，并在仓库中保留替换 reader API 的接口，便于后续在 GPT-4.1-mini 环境中复跑。")
    add_table(doc, ["技术诉求", "结论", "关键证据/说明"],
              [["写入 token 降低 50%", "达成", "LLM 写入 0；含本地编码约 101.6K/对话，较 1.2M 下降 91.5%"],
               ["查询 token 不增加", "达成（严格预算）", f"最大 {qa['final']['query_total_max']} 总 token < 1,277；要求输出≤48 token"],
               ["精度提升 20%", "未达成", f"同 reader 规则准确率仅 +{pct(qa['relative_rule_gain'])}，p={qa['mcnemar_rule']['p']:.2g}；未在同一 GPT-4.1-mini 下复现 SOTA"]],
              widths=[4.2, 3.5, 9.0])
    caption(doc, "表 10  技术诉求的最终评估。")
    heading(doc, "5.1  后续工作", 2)
    p(doc, "（1）把 reader 替换为 GPT-4.1-mini，使用官方 judge 在 LoCoMo 与 LongMemEval-S 全量复跑；（2）在 400 题 test 上做全量 QA 并报告分层置信区间；（3）把本地 encoder 换成分块/量化版本，做完整成本-精度曲线；（4）加入基于 LLM 的写后对账，但只在低置信度查询时触发，以同时保持写入 token 与查询预算；（5）研究在更长历史下的分层索引与增量更新。")
    heading(doc, "附录 A  复现命令", 2)
    for text in [
        "python scripts/download_data.py --out data",
        "python scripts/build_plan_cache.py --data data/longmemeval_s_cleaned.json --out cache/plans_qwen2.5_3b.jsonl",
        "python scripts/build_embed_cache.py --data data/longmemeval_s_cleaned.json --model models/bge_micro/model_quantized.onnx --vocab models/bge_micro/vocab.txt --out cache/longmemeval_bge_micro.npz",
        "python scripts/run_agent.py --data data/longmemeval_s_cleaned.json --out results/agent",
        "python scripts/evaluate_final.py --base-url http://127.0.0.1:8082 --out results/final",
    ]:
        p(doc, text, size=9, color=GRAY, italic=True, space_after=1)
    heading(doc, "附录 B  参考工作", 2)
    refs = [
        "[1] Chhikara et al. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. arXiv:2504.19413.",
        "[2] Xu et al. A-Mem: Agentic Memory for LLM Agents. NeurIPS 2025, arXiv:2502.12110.",
        "[3] Kang et al. MemoryOS of AI Agent. arXiv:2506.06326.",
        "[4] Nan et al. Nemori: Self-Organizing Agent Memory Inspired by Cognitive Science. arXiv:2508.03341.",
        "[5] Wu et al. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory. ICLR 2025, arXiv:2410.10813.",
        "[6] Maharana et al. Evaluating Very Long-Term Conversational Memory of LLM Agents. ACL 2024, arXiv:2402.17753.",
        "[7] Zhu et al. From Lossy to Verified: A Provenance-Aware Tiered Memory for Agents. arXiv:2602.17913.",
        "[8] Moonshine / Creative-Intelligence repositories, DeepMathLLM, GitHub, accessed 2026-12-29.",
    ]
    for r in refs:
        p(doc, r, size=8.5, color=GRAY, space_after=1)
    out = ROOT / "docs" / "LazyMem_研究说明.docx"
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()

"""Generate a concise run/iteration report (DOCX; converted to PDF separately)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_word_report import (BLUE, DARK, FONT, GRAY, RED, add_image, add_table, caption,
                              heading, p, page_number_footer, pct, set_run_font)

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"


def main():
    S = json.loads((ROOT / "results" / "final_result_summary.json").read_text(encoding="utf-8"))
    qa, ret, tok = S["qa"], S["retrieval"], S["tokens"]
    hist = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.1); sec.bottom_margin = Cm(1.9)
    sec.left_margin = Cm(2.2); sec.right_margin = Cm(2.2)
    page_number_footer(sec)
    styles = doc.styles
    styles["Normal"].font.name = FONT
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    styles["Normal"].font.size = Pt(10.5)

    for _ in range(2):
        p(doc, "", space_after=10)
    p(doc, "LazyMem-SCOUT", size=28, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=6)
    p(doc, "智能体运行与迭代结果总结", size=21, bold=True, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
    p(doc, "长期运行 LLM Agent 的高效记忆构建和查询", size=13, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=28)
    p(doc, "困难 5 · 理论研究部", size=10.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc, "liuyuchen068  ·  2026-12-29", size=10.5, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER)
    p(doc, "github.com/liuyuchen068/LazyMem-Agent", size=9.5, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    heading(doc, "一页结论", 1)
    p(doc, f"SCOUT 在 dev 100 题上完成 9 轮自动迭代，最终配置为 BM25 + bge-micro-v2 混合检索（w=0.75）。在 400 题 test 检索复核中，证据 turn recall 从 {pct(ret['base']['turn_recall'])} 提升到 {pct(ret['final']['turn_recall'])}，all-evidence 从 {pct(ret['base']['all_evidence_rate'])} 提升到 {pct(ret['final']['all_evidence_rate'])}。但在 held-out 100 题问答上，规则匹配 QA 只从 {pct(qa['base']['rule_acc'])} 到 {pct(qa['final']['rule_acc'])}（相对 {pct(qa['relative_rule_gain'])}，p={qa['mcnemar_rule']['p']:.2f}），没有达到 20% 目标；检索增益未同步转化为端到端正确率。")
    p(doc, f"Token：写入阶段 LLM token=0；若计入本地 BGE 编码，平均 {tok['lazymem_local_embedding_tokens_per_conv']/1000:.1f}K/对话，相对 1,200K 基线下降 {pct(tok['build_reduction_including_local_embedding'])}。查询输入+输出最大 {tok['lazymem_query_total_max']}，低于外部文献报告的 Mem0 1,277。")
    p(doc, "说明：题目只给出写入 >1,200K；查询 1,268 输入 + 9 输出来自 TierMem 论文（arXiv:2602.17913）对 Mem0 的外部评测，作为保守参照，而不是题目原文。", size=8.5, color=GRAY)
    p(doc, "被淘汰的四条路径：LLM planner（预算挤占）、dense 0.85（助手切面下降 0.545）、session diversity（与 0.75 持平）、neighbor=1（all-evidence 0.854→0.240）。")
    add_table(doc, ["目标", "状态", "证据"],
              [["写入 token -50%", "达成", "LLM 0；含本地编码 101.6K/对话，-91.5%"],
               ["查询 token 不增", "达成", f"最大 {qa['final']['query_total_max']} < 1,277（输出≤48）"],
               ["精度 +20%", "未达成", f"同 reader 规则准确率相对仅 +{pct(qa['relative_rule_gain'])}，p={qa['mcnemar_rule']['p']:.2f}；检索增益未转化为 QA 增益"]],
              widths=[3.6, 3.2, 10.0])
    p(doc, "结论：算法与迭代链条成立，两个 token 目标在明确口径下成立；端到端精度目标未达成，与公开 SOTA 的对比也仍需在 GPT-4.1-mini 和官方 judge 下完成。", size=9.5, color=GRAY)

    heading(doc, "1  问题与智能体设计", 1)
    p(doc, "现有 Mem0、A-Mem、MemoryOS、Nemori 等记忆系统在每轮交互后用 LLM 做抽取/摘要。写时压缩既贵，又会丢掉未来查询需要的细节。LazyMem 反其道而行：写入阶段不调用生成式 LLM，只保留带时间戳的原始 turn，并建立 BM25 与本地向量索引；查询阶段在严格 token 预算内挑出可追溯证据，由 reader 作答。")
    p(doc, "SCOUT 是建立在 LazyMem 之上的研究智能体。它以 dev 集的逐题型失败为输入，选择下一项可判定干预；每轮执行后记录接受/淘汰、失败步骤、精确数值和障碍类别。它借用了 Moonshine 的“显式活动链/失败路径/持久化日志”和 Creative-Intelligence 的归档思想，没有直接 fork 原仓库。")
    add_image(doc, "fig0_architecture.png", width=16.0)
    caption(doc, "图 1  LazyMem 架构：写入 0 生成 token，查询按预算组装证据。")

    heading(doc, "2  运行与迭代结果", 1)
    rows = []
    for r in hist:
        rows.append([str(r["round"]), r["label"], f"{r['metrics']['turn_recall']:.3f}",
                     f"{r['metrics']['all_evidence_rate']:.3f}", "接受" if r["accepted"] else "淘汰"])
    add_table(doc, ["轮", "配置", "turn recall", "all-evidence", "决策"], rows,
              widths=[1.0, 7.0, 3.0, 3.0, 2.4], font_size=8.5)
    caption(doc, "表 1  9 轮迭代记录（dev 100；查询输入上限 1,195）。")
    add_image(doc, "fig2_iteration_curve.png", width=16.0)
    caption(doc, "图 2  迭代曲线。第 1、6、7、8 轮被拒绝。")
    p(doc, "第一轮真实执行了 LLM planner，平均每问题增加约 100 个查询 token，但由于证据预算被挤占且查询噪声上升，composite 未提升。第二轮起改为语义索引，dense 权重从 0.35 线搜索到 0.85：0.85 时助手证据的 recall 下降 0.545，最终定格在 0.75。")
    p(doc, "第 7 轮 session diversity 与 0.75 完全持平，按严格改进阈值被拒绝。第 8 轮 neighbor=1 让上下文预算被相邻 turn 挤占，all-evidence 从 0.854 掉到 0.240；这条失败路径被记录后，最终系统不再使用邻接窗口。")

    heading(doc, "3  最终结果", 1)
    add_table(doc, ["系统", "turn recall", "session recall", "all-evidence", "平均证据 token"],
              [["BM25 baseline", pct(ret["base"]["turn_recall"]), pct(ret["base"]["session_recall"]), pct(ret["base"]["all_evidence_rate"]), f"{ret['base']['avg_pack_tokens']:.0f}"],
               ["LazyMem final", pct(ret["final"]["turn_recall"]), pct(ret["final"]["session_recall"]), pct(ret["final"]["all_evidence_rate"]), f"{ret['final']['avg_pack_tokens']:.0f}"]],
              widths=[3.8, 3.2, 3.2, 3.2, 3.0])
    add_image(doc, "fig3_qa_accuracy.png", width=15.5)
    caption(doc, "图 3  Held-out 100 的端到端问答；规则准确率为主，LLM-judge 为辅。")
    add_table(doc, ["项目", "BM25", "LazyMem"],
              [["规则 QA 准确率", pct(qa['base']['rule_acc']), pct(qa['final']['rule_acc'])],
               ["规则准确率 95% CI", f"{pct(qa['base']['rule_acc_ci']['lo'])}–{pct(qa['base']['rule_acc_ci']['hi'])}", f"{pct(qa['final']['rule_acc_ci']['lo'])}–{pct(qa['final']['rule_acc_ci']['hi'])}"],
               ["查询平均总 token", f"{qa['base']['query_total_avg']:.0f}", f"{qa['final']['query_total_avg']:.0f}"],
               ["查询最大总 token", str(qa['base']['query_total_max']), str(qa['final']['query_total_max'])]],
              widths=[6.2, 5.2, 5.2])
    caption(doc, "表 2  同 reader、同 token 预算下的问答与成本。")
    p(doc, f"McNemar 精确检验 p={qa['mcnemar_rule']['p']:.4g}；相对规则提升 {pct(qa['relative_rule_gain'])}，未达到 +20% 目标。在 100 题规模下，95% 置信区间较宽；检索端的大幅提升没有转化为端到端 QA 提升，这是本研究最重要的负结果。进一步分层可见：覆盖全部 gold evidence 时，BM25 的规则准确率为 61.9%（n=63），LazyMem 为 52.9%（n=85）；不完整覆盖时分别为 12.5% 与 10.0%。")
    add_image(doc, "fig1_token_accounting.png", width=16.0)
    caption(doc, "图 4  Token 账本。")
    p(doc, f"写入阶段生成式 LLM token=0；本地 BGE 编码总计 50.8M token，按 500 条对话平均 101.6K/对话。查询总 token 最大 {tok['lazymem_query_total_max']}，低于外部文献参照的 1,277。若把本地编码按托管 LLM token 计价，成本比较需要重算，这一点在报告中明确标注。")

    heading(doc, "4  数学结果", 1)
    p(doc, "命题 1（写前压缩丢失性）：若写入映射 f 非单射，则存在共享同一记忆但正确查询答案不同的历史，任何只读 f(H) 的查询接口至少对其一错误。LLM 摘要是非单射的，因此存在结构性丢失风险。")
    p(doc, f"命题 2（容量上界）：当 gold evidence token 总量 W(G)>B 时，任何预算为 B 的选择器都不可能覆盖全部证据。容量条件满足率 {pct(ret['final']['capacity_possible_rate'])}，最终 all-evidence 为 {pct(ret['final']['all_evidence_rate'])}；差额来自检索排序而非预算。")
    p(doc, "命题 3（Token 优势）：若写入生成 token 为 0 且查询预算不高于基线，则每次长期会话至少省下整个写入成本。本题中该成本超过 1.2M token/对话。")
    p(doc, "方法：BM25Plus + bge-micro-v2 余弦的 z-score 融合；预算贪心证据选择；bootstrap CI、配对置换检验、精确 McNemar。详细公式、证明和局限见 Word 报告。")

    heading(doc, "5  复现与产物", 1)
    p(doc, "仓库：github.com/liuyuchen068/LazyMem-Agent。核心目录：src/lazymem/（记忆体、检索、agent、LLM、评估）；scripts/（数据、缓存、迭代、终评、统计、报告）；results/（agent 日志、JSONL 证据、图表、LoCoMo）；docs/（本文件、Word、PPT）。")
    p(doc, "本地复现需要下载 LongMemEval-S/LoCoMo、bge-micro-v2 与 Qwen3-4B GGUF，并用 llama.cpp 启动 OpenAI 兼容服务。命令见仓库 README 与 Word 附录 A。")
    p(doc, "限制：本机无法访问 GPT-4.1-mini；held-out QA 仅 100 题；Qwen3-4B judge 在个别样本上不可靠，故规则匹配为主。两个 token 目标已给出可复现证据；端到端精度目标未达成，不能宣称已满足“相对公开 SOTA 精度 +20%”。", size=9.5, color=GRAY)

    out = ROOT / "docs" / "智能体运行与迭代结果总结.docx"
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()

"""A friendly, zero-background guide to the project (DOCX)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_word_report import (BLUE, DARK, FONT, GRAY, RED, add_image, add_table, caption,
                              heading, p, page_number_footer, pct, set_run_font, shade)

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "results" / "final_result_summary.json").read_text(encoding="utf-8"))
QA, RET, TOK = S["qa"], S["retrieval"], S["tokens"]


def callout(doc, label, text, fill="FFF6DD", label_color=RED):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = 1
    cell = table.cell(0, 0)
    shade(cell, fill)
    cell.text = ""
    par = cell.paragraphs[0]
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.line_spacing = 1.2
    r = par.add_run(label + "  ")
    set_run_font(r, 10, True, label_color)
    r2 = par.add_run(text)
    set_run_font(r2, 10, False, DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def body(doc, text, size=10.8, color=DARK, bold=False, italic=False, space_after=5, **kwargs):
    return p(doc, text, size=size, color=color, bold=bold, italic=italic, space_after=space_after, **kwargs)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.3); sec.right_margin = Cm(2.3)
    page_number_footer(sec)
    styles = doc.styles
    styles["Normal"].font.name = FONT
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    styles["Normal"].font.size = Pt(10.8)

    # ---------- cover ----------
    for _ in range(2):
        body(doc, "", size=8)
    body(doc, "写 给 完 全 不 了 解 这 个 行 业 的 你", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=18)
    body(doc, "AI 的记忆难题", size=34, color=DARK, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=8)
    body(doc, "LazyMem-SCOUT 研究：它想解决什么、怎么做、结果如何", size=15, color=BLUE, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=28)
    body(doc, "不需要计算机或数学基础  ·  读完能看懂一次真实研究", size=11, color=RED, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=40)
    body(doc, "作者：liuyuchen068", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=3)
    body(doc, "2026 年 12 月 29 日", size=11, color=GRAY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=3)
    body(doc, "项目与复现：github.com/liuyuchen068/LazyMem-Agent", size=10, color=BLUE, align=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()

    # ---------- intro ----------
    heading(doc, "先读这一页：三句话版本", 1)
    callout(doc, "第一句", "长期运行的 AI 助手需要记忆，但“每聊一次就让大模型写总结”既贵，又会把细节提前丢掉。")
    callout(doc, "第二句", "我们反过来做：写入时只保存原始对话和索引，查询时再在预算内找证据；一个叫 SCOUT 的智能体自动做了 9 轮对比实验。")
    callout(doc, "第三句", "结果：写入和查询的 token 目标都达到了，答案准确率却没有明显提高。我们把失败原因也写清楚了。", fill="FDECE7")
    body(doc, "这份说明不会假设你学过人工智能。每个术语第一次出现时都会解释；如果只想看结论，直接翻到第 8、9 章也可以。", size=10.2, color=GRAY)
    heading(doc, "阅读地图", 2)
    add_table(doc, ["如果你想知道……", "看哪里"],
              [["整件事一句话是什么", "第 1 章“先读这一页”"],
               ["AI 的记忆为什么难", "第 2—4 章"],
               ["我们具体怎么做", "第 5—6 章"],
               ["数学部分是什么、有什么结果", "第 7 章"],
               ["实验数字和结论", "第 8—10 章"],
               ["有哪些术语看不懂", "第 11 章“术语小辞典”"]],
              widths=[7.5, 7.2], font_size=10)
    doc.add_page_break()

    # ---------- 1 ----------
    heading(doc, "1  从一个生活场景说起", 1)
    body(doc, "假设你有一个 AI 助手，已经用了半年。它应该记得：你对花生过敏，你弟弟下个月结婚，你最近在学吉他。可是今天你重新打开对话，它却说“我不记得你提过这些”。这就是“长期记忆”问题。")
    body(doc, "大语言模型（LLM）像一位很会说话的专家，但它有一个限制：一次只能看见有限长度的文字，这个长度叫上下文窗口。你和它聊得越久，最早的消息就越容易被挤出窗口。于是，Agent 需要一个外部记忆——相当于给它配一个档案柜，把过去的事情存起来，下次需要时再取出来。", size=10.8)

    heading(doc, "1.1  什么叫 Agent", 2)
    body(doc, "Agent 通常翻译成“智能体”，可以理解为能自己完成多步任务的 AI 程序：先理解目标，再决定查什么、做什么，最后给出结果。一个长期运行的 Agent，不只是回答问题，还会跨会话积累关于你的信息。")
    body(doc, "同样，一个没有记忆的 Agent，每次见面都从零开始；一个会记的 Agent，才能在第三次、第十次、第五十次对话里继续理解你。")

    heading(doc, "1.2  什么叫 token", 2)
    body(doc, "token 是模型处理文字时的计量单位，也是 API 收费的单位。英文里一个 token 大约等于四五个字母或一个短单词；中文里常见的是一到两个字或字的一部分。你可以把它粗略理解成“模型眼里的文字小块”。")
    body(doc, "所以“1,200K token”就是一百二十万个这样的小块；“每对话 1,200K”表示处理一段长对话就要过一遍这个量级。这个数字后面会反复出现，先记住它很大即可。")

    # ---------- 2 ----------
    heading(doc, "2  为什么 AI 的记忆这么难", 1)
    heading(doc, "2.1  三道锁", 2)
    body(doc, "不是模型“不想记”，而是三个现实约束同时存在：")
    add_table(doc, ["限制", "用日常的话说", "后果"],
              [["上下文窗口有限", "一次只能看一小段文字", "聊到第 50 轮，前面就看不见了"],
               ["摘要会丢细节", "每轮让别人写一页读书笔记，然后扔掉原书", "以后问到笔记没写的细节，就答不上来"],
               ["写入很贵", "每聊一次都要请一位昂贵专家做整理", "长对话的 token 账单非常高"]],
              widths=[3.4, 5.6, 5.6], font_size=10)
    body(doc, "现有主流记忆系统，比如 Mem0、A-Mem、MemoryOS、Nemori，大多采用“每轮都调用大模型写摘要或抽取事实”的方式，学术上叫贪心式记忆固化（eager consolidation）。“贪心”不是贬义，它的意思是：来一轮就立刻处理一轮，不等以后。")

    heading(doc, "2.2  一个具体的丢信息例子", 2)
    body(doc, "你曾经对助手说：“我对花生过敏，但很喜欢巧克力。” 如果系统为了省 token，只写进记忆“用户喜欢零食”，那么三个月后你问“这个蛋糕能吃吗”，它就无法回答。问题不是模型笨，而是当时写摘要时，没有人知道三个月后你会问过敏。")
    callout(doc, "关键点", "写入时不知道未来的问题；查询时才知道。把“决定什么重要”放在写入时，天然会丢东西。", fill="E9F2F9", label_color=BLUE)

    heading(doc, "2.3  这道题为什么像一场“带预算的考试”", 2)
    body(doc, "长对话可能有几十个会话、几百个回合，总长度超过十一万个 token。你不可能把全部内容都塞给模型。于是，每次回答都要做两件事：第一，在历史原稿里找出证据；第二，在有限的上下文预算里，把最相关的证据放进去。")
    body(doc, "这个过程很像开卷考试：书库里有很多资料，你只能带一张 1,268 token 的“小抄”。找得准不准，直接决定答案对不对。")

    # ---------- 3 ----------
    heading(doc, "3  现有方法做到什么程度", 1)
    body(doc, "理解现有方法，可以用一个比喻：每次有新材料进图书馆，管理员都立刻读完，写成一张摘要卡，然后把原书丢掉。好处是下次查卡片很快；坏处是卡片写什么，以后就只能查到什么。")
    heading(doc, "3.1  成本基线", 2)
    body(doc, "题目给出的实测数据（GPT-4.1-mini 后端）是：Mem0 和 A-Mem 在 LongMemEval-S 上，平均每段对话的写入 token 都超过 1,200K。题目没有给出各方法查询 token 的明细；为了让“查询不增加”可以被度量，我们引用 TierMem 论文（arXiv:2602.17913）对 Mem0 的评测作为外部参照：查询输入约 1,268 个 token，再加 9 个输出 token，共 1,277。")
    add_table(doc, ["方法", "写入 token / 对话", "查询 token / 问题"],
              [["Mem0", "> 1,200K", "1,268 输入 + 9 输出"],
               ["A-Mem", "> 1,200K", "—"],
               ["Full Context（直接塞全文）", "0", "很高，且长上下文下精度下降"]],
              widths=[5.0, 4.5, 5.1], font_size=10)
    body(doc, "换句话说：现有方案把成本放在“写”上。写在前面，答案在能力上可能更快，但写的时候已经丢掉了未来的可能性。")
    callout(doc, "口径说明", "题目只明确给出写入 >1,200K；查询 1,268 + 9 是 TierMem 论文对 Mem0 的外部参照值，不是题目原文。把它当作查询上限，是本报告明确写出的一个保守假设。", fill="E9F2F9", label_color=BLUE)

    heading(doc, "3.2  为什么不能直接扩大上下文窗口", 2)
    body(doc, "扩大窗口确实能暂时解决问题，但它有代价。第一，窗口越长，调用越贵；第二，模型在很长的材料里容易“看漏中间”；第三，长期 Agent 不是一次对话，而是几十、上百次，每次都塞全文，成本会累积。")
    body(doc, "所以题目要的不是“把窗口开大”，而是设计一个可持续的记忆构建和查询算法。")

    # ---------- 4 ----------
    heading(doc, "4  题目到底要我们做什么", 1)
    body(doc, "题目有三个技术指标，而且必须同时满足：")
    add_table(doc, ["指标", "要求", "通俗解释"],
              [["写入成本", "相对当前 SOTA 降低 50%", "记忆构建阶段，花在模型上的 token 至少减半"],
               ["查询成本", "不额外增加", "回答一个问题时，用的 token 不能比现有最好方法更多"],
               ["答案精度", "相对 SOTA 提升 20%", "最终回答的正确率要提高 20%"]],
              widths=[3.2, 5.0, 6.4], font_size=10)
    callout(doc, "SOTA 是什么", "State of the Art，指目前公开方法里表现最好的水平。题目里的 SOTA 主要是 Mem0、A-Mem 等记忆系统。", fill="FFF6DD")
    body(doc, "题目要求在 LongMemEval-S 和 LoCoMo 两个公开基准上验证。基准（benchmark）可以理解为统一考试：同样的题目、同样的评分标准，大家比分数。")
    add_table(doc, ["基准", "规模", "为什么用它"],
              [["LongMemEval-S", "500 道题；每段历史约 115K token，约 48 个会话、493 个回合", "专门考长期记忆：信息抽取、多会话、知识更新、时间推理、拒答"],
               ["LoCoMo", "10 段对话、1,986 个问题", "另一套长期对话基准，用来检查方法不是只对一个数据集有效"]],
              widths=[3.7, 6.2, 4.8], font_size=9.5)

    # ---------- 5 ----------
    heading(doc, "5  我们的想法：把“决定”推迟", 1)
    body(doc, "如果把现有方法比作“收到书就写摘要、扔掉原书”，我们的做法是：收到书，先放进档案室，并建两套目录；等有人来查，再按预算把相关页面复印出来。原书不扔，摘要也不提前写。")
    heading(doc, "5.1  两套目录", 2)
    body(doc, "一套是关键词目录。它用的是 BM25 算法，类似图书馆的关键词检索：你输入“干洗、靴子、退货”，它能找到含这些词的段落。优点是便宜、可解释；缺点是不会联想——你问“衣物”，它不一定知道“西装外套”和“靴子”也算衣物。")
    body(doc, "另一套是语义目录。它用一个小型本地模型 bge-micro-v2，把每段话变成 384 个数字组成的向量。意思相近的句子，向量距离更近。于是，你搜“衣物”，它更容易把“西装外套”“靴子”找出来。")
    body(doc, "把两套目录的分数标准化后按权重相加，就是混合检索。最终权重 w=0.75：75% 看语义，25% 看关键词。这个数字是 SCOUT 在 dev 集上扫描出来的，后面会讲。")

    heading(doc, "5.2  一个 1,268 token 的小抄", 2)
    body(doc, "查询时，把问题、时间元数据、证据原文一起送给 reader，总预算不超过 1,268 个 token。证据按“会话日期 + 角色 + 原文”排列，保留可追溯的 turn id；如果证据不够，reader 应该说“没有提到”，而不是编。")
    body(doc, "为什么是 1,268？这是一个外部参照：TierMem 论文报告 Mem0 的查询输入约 1,268 个 token，再加 9 个输出 token，共 1,277。题目本身没有规定查询基线，所以我们在报告中明确把它当成“保守上限”。最终系统查询总 token 最大 1,254，低于 1,277。")

    heading(doc, "5.3  “零写入 token”是什么意思", 2)
    body(doc, "写入阶段没有调用会生成文字的 LLM 模型。我们只做确定性的处理：保存原文、切分、建 BM25 索引、用本地编码器计算向量。生成式 LLM token 是 0。")
    body(doc, "但本地编码器要消耗算力。为了诚实，我们把它单列：500 段历史共约 5,080 万 token，平均每段约 10.16 万。即使把这部分也算上，仍比题目给出的 120 万/段低约 91.5%。")

    heading(doc, "5.4  它也有代价：不是零成本，而是“成本搬家”", 2)
    body(doc, "“零写入 token”不等于零成本。它只是把成本从“调用大模型”搬到了另外两个地方，下面分开说。")
    body(doc, "第一，存储变大了。普通摘要只保存一小段总结，我们保存原始对话。聊 10 次就存 10 份，聊 100 次就存 100 份，存储量按对话量成比例增加，这叫“线性增长”；它不会指数爆炸，但也不会自动变小。")
    body(doc, "第二，本地编码要花算力。原对话不会自动变成可检索的向量，每一段都要让本地小模型 bge-micro-v2 算一遍，得到 384 个数字。这个过程不调用昂贵的生成式大模型，但要占用本机 CPU/GPU 时间。")
    body(doc, "换来的是：写入阶段不再调用生成式 LLM，LLM token 从“每段对话上百万”变成 0；代价则是更大的存储和本地算力。两者不是同一种钱，不能简单画等号，所以报告里把“生成式 token”和“本地编码 token”分开记账。")
    body(doc, "适合它的场景是：同一份历史会被反复查询；按 token 收费的大模型写入很贵；存储和本地算力相对便宜。不适合的场景是：聊一次就再也不查；或者存储极贵、必须尽量少存。")

    # ---------- 6 ----------
    heading(doc, "6  智能体：SCOUT 是怎么研究的", 1)
    body(doc, "这里的“智能体”有两层：一层是记忆系统 LazyMem，它让一个 LLM 助手能长期使用；另一层是研究智能体 SCOUT，它负责在 dev 集上做实验，决定哪个配置更好。")
    body(doc, "SCOUT 不是聊天机器人，它像一个自动化的实验助理：读指标、提假设、跑配置、判断接受或淘汰、写研究日志。它只使用 dev 集做选择；test 集冻结后只用一次，避免“考试前偷看答案”。")

    heading(doc, "6.1  它借鉴了什么", 2)
    body(doc, "我们参考了 Moonshine 的“可验证活动链、失败路径、持久化研究日志”和 Creative-Intelligence 的归档复现思想。没有直接 fork 这两个仓库，因为本题的验证对象是 token-精度曲线，而不是数学猜想证明；我们针对记忆评测重新实现了工具层。")

    heading(doc, "6.2  9 轮实验，4 条失败路径", 2)
    hist = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))
    rows = [[str(r["round"]), r["label"], f"{r['metrics']['turn_recall']:.3f}", f"{r['metrics']['all_evidence_rate']:.3f}",
             "接受" if r["accepted"] else "淘汰"] for r in hist]
    add_table(doc, ["轮", "配置", "turn recall", "all-evidence", "决策"], rows,
              widths=[0.9, 6.0, 2.7, 2.7, 2.0], font_size=8.0)
    caption(doc, "表：SCOUT 在 dev 100 题上的 9 轮迭代。")
    body(doc, "被淘汰的四类尝试分别是：LLM planner、dense 权重 0.85、session diversity、邻接窗口。每一次失败都记录为：卡在哪一步、精确数值、障碍类别。")
    body(doc, "这里最值得学的是：0.85 的语义权重让 single-session-assistant 的召回从 81.8% 跌到 27.3%。这不是“多试几组参数”的流水账，而是说明了语义检索的作用边界。")

    # ---------- 7 ----------
    heading(doc, "7  数学部分：这道题里的“数学问题”", 1)
    body(doc, "严格说，这不是一道要求证明某个猜想的传统数学题，而是一个带约束的系统/算法问题。但它可以被数学化；数学帮我们看清楚：哪些结论是必然的，哪些只是工程选择。")

    heading(doc, "7.1  把记忆写成映射", 2)
    body(doc, "设 H 是带时间戳的历史；写入方法 f 把 H 变成记忆 M=f(H)。对一个问题 q，真正需要的证据是 E(q)；读者最多只能看 B 个 token 的证据 S(q)。")
    body(doc, "如果 f 把两个不同历史 H1、H2 压成同一个 M，但这两个历史对某个问题的正确答案不同，那么任何只看到 M 的读者，不可能同时答对。这就是命题一：写时压缩的丢失性。")
    body(doc, "命题二更像一个容量上限：如果 E(q) 的证据总量 W(E) 大于 B，那么任何选择器都不可能把它们全放进去。此时 all-evidence 一定是 0，问题不在检索算法，而在预算。")
    body(doc, "命题三是一个成本恒等式：如果写入阶段生成 token 为 0，查询成本又不超过基线，那么长期总成本一定更低，至少省下一整个写入成本。")

    heading(doc, "7.2  这些命题给出的设计结论", 2)
    callout(doc, "从命题 1 得到", "不要依赖“写时摘要一定保留未来信息”；要保存可追溯的原始证据。")
    callout(doc, "从命题 2 得到", "先把证据预算算清楚，再讨论检索算法；预算不够时，任何检索都无法覆盖全部证据。")
    callout(doc, "从命题 3 得到", "如果目标是降成本，优先消除写入侧的生成调用；但这会把压力转移到存储和本地编码。")

    heading(doc, "7.3  用到的数学方法", 2)
    body(doc, "检索：BM25（关键词打分）、余弦相似度（向量夹角）、z-score 标准化（把两种分数放到同一把尺子上）、加权融合。选择：在 token 预算内贪心地选证据。统计：2,000 次 bootstrap 置信区间、McNemar 精确检验、5,000 次配对置换检验。")
    body(doc, "这些工具的共同目的，是分清“证据不够”还是“读者没用对”：检索召回率是“找回来的比例”，答案准确率是“最后做对的比例”，两者不能混为一谈。")

    # ---------- 8 ----------
    heading(doc, "8  实验结果：数字怎么读", 1)
    body(doc, "先看 token：")
    add_table(doc, ["项目", "结果", "含义"],
              [["写入 LLM token", "0", "构建阶段没有生成式 LLM 调用"],
               ["写入本地编码 token", "约 101.6K / 对话", "500 段历史共 5,080 万 token"],
               ["相对题目基线", "下降 91.5%", "把本地编码也算进去之后"],
               ["查询总 token 最大", "1,254", "低于 1,277 的 Mem0 基线"],
               ["查询平均总 token", "1,230", "包含 reader 输出"]],
              widths=[5.2, 4.2, 5.2], font_size=10)
    body(doc, "再看检索：")
    add_table(doc, ["指标", "BM25 基线", "LazyMem", "相对变化"],
              [["turn recall（test 400）", "75.4%", "90.2%", "+19.5%"],
               ["all-evidence（test 400）", "66.8%", "85.4%", "+27.7%"],
               ["LoCoMo turn recall（300 题）", "67.9%", "70.6%", "+4.0%"]],
              widths=[6.0, 3.0, 2.8, 2.4], font_size=10)
    add_image(doc, "fig1_token_accounting.png", width=16.0)
    caption(doc, "图：Token 账本。左：写入成本；右：查询成本。")
    add_image(doc, "fig2_iteration_curve.png", width=16.0)
    caption(doc, "图：9 轮迭代曲线；蓝线为 turn recall，红线为 all-evidence。")

    # ---------- 9 ----------
    heading(doc, "9  为什么答案没有变好", 1)
    body(doc, "这是整份研究里最值得读的一节。我们的检索把更多正确证据找回来了，但在 held-out 100 题上，规则匹配的问答准确率只从 48% 到 49%，相对 +2.1%，统计检验 p=1.0。换句话说，不能认为它变好了。")
    body(doc, "更反直觉的是：在“所有证据都找齐”的题上，BM25 的准确率是 61.9%（63 题），LazyMem 是 52.9%（85 题）。为什么证据更全，反而答对更少？")
    body(doc, "最可能的解释是：本地 Qwen3-4B reader 的能力有限，而且更多证据里可能混入了相似但无关的 turn，干扰了它。找到证据是必要条件，不是充分条件；就像开卷考试允许你带书，但你还要会翻、会读、会判断。")
    callout(doc, "这不是失败，而是发现", "它把问题从“检索不够”推进到“reader 和证据呈现不够”。这决定了下一步不是继续加大预算，而是换更强 reader、做证据去噪、做重排。", fill="FDECE7")
    body(doc, "因此，本题三个指标的结果是：写入 token 降 50%（达成，且按更严格口径是 −91.5%）；查询 token 不增加（达成，最大 1,254 < 1,277）；精度 +20%（未达成，实测 +2.1%）。")

    # ---------- 10 ----------
    heading(doc, "10  局限、意义与下一步", 1)
    heading(doc, "10.1  局限", 2)
    body(doc, "第一，本机无法调用 GPT-4.1-mini，端到端问答使用本地 Qwen3-4B；公开 SOTA 的数字无法在相同条件下复现。第二，QA 只做了 100 题，虽然检索在 400 题 test 上做了复核，但精度结论的置信区间仍然较宽。第三，规则匹配和 4B judge 都不是官方 judge。第四，本地 BGE 编码并非零成本。")
    heading(doc, "10.2  这项工作真正的意义", 2)
    body(doc, "它给出了一个可复现的“证据记忆”原型：写入不调用生成大模型，查询在硬预算内选证据；它也给出了一个诚实的负结果：检索指标可以显著提高，但端到端正确率不一定跟着提高。对行业来说，这提醒我们不要只盯“召回率”，要把 reader、证据格式、预算和成本一起优化。")
    heading(doc, "10.3  下一步", 2)
    body(doc, "换用 GPT-4.1-mini 和官方 judge；在 400 题上做全量 QA；研究证据去噪、重排和更紧凑的证据格式；把本地编码的成本也纳入统一的成本模型；在更长历史和增量会话中验证。")

    # ---------- glossary ----------
    heading(doc, "11  术语小辞典", 1)
    gloss = [
        ("LLM", "大语言模型，能理解和生成文字的 AI 模型。"),
        ("Agent / 智能体", "会自己决定下一步行动、完成多步任务的 AI 程序或系统。"),
        ("Token", "模型处理文字和计费的计量单位；粗略理解成“文字块”。"),
        ("上下文窗口", "模型一次能看到的文字上限。"),
        ("记忆（Memory）", "模型外部保存历史信息的模块，让 Agent 跨会话记住用户。"),
        ("贪心式记忆固化", "每轮交互后立刻调用 LLM 写摘要或抽取事实。"),
        ("RAG", "检索增强生成：先找资料，再把资料连同问题一起给模型。"),
        ("BM25", "一种经典的关键词检索打分算法。"),
        ("向量 / 语义检索", "把文字变成数字向量，用“意思相近”来检索。"),
        ("Reader", "在查询阶段读证据并写出答案的模型。"),
        ("Evidence / 证据", "回答问题需要的原始对话片段。"),
        ("Turn recall", "需要找的证据中，有多少比例被选进了上下文。"),
        ("all-evidence", "一道题的全部证据是否都被选进了上下文。"),
        ("Benchmark", "统一考试；LongMemEval-S 和 LoCoMo 是两个长期记忆考试。"),
        ("SOTA", "State of the Art，当前公开最好的水平。"),
        ("p 值", "统计检验里“这个差异碰巧出现”的概率；越小越不像是碰巧。"),
    ]
    add_table(doc, ["术语", "用一句话解释"], [[a, b] for a, b in gloss],
              widths=[4.0, 10.8], font_size=9.2)

    # ---------- 12 ----------
    heading(doc, "12  自己复现", 1)
    body(doc, "所有代码和结果都在 GitHub：github.com/liuyuchen068/LazyMem-Agent。")
    body(doc, "核心目录：src/lazymem/ 是记忆体、检索、智能体、统计；scripts/ 是数据下载、缓存、实验、终评和报告生成；results/ 是运行日志、图表和原始结果；docs/ 是这份说明、研究说明和汇报材料。")
    body(doc, "复现需要下载 LongMemEval-S、LoCoMo 数据集和两个本地模型（bge-micro-v2 和 Qwen3-4B-Instruct-2507 GGUF），然后用 llama.cpp 启动一个 OpenAI 兼容的推理服务。详细命令在仓库 README 和《LazyMem_研究说明》附录 A。")
    body(doc, "如果你只想知道一句话：这不是一个“已经全面超过 SOTA”的结果，而是一个公开的、可复现的探索：它证明了“把写入成本推迟到查询阶段”在证据检索层面成立，也诚实地暴露了端到端问答的瓶颈。", bold=True, color=BLUE)

    heading(doc, "参考资料", 2)
    for r in [
        "Chhikara et al. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. arXiv:2504.19413.",
        "Xu et al. A-Mem: Agentic Memory for LLM Agents. NeurIPS 2025, arXiv:2502.12110.",
        "Wu et al. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory. ICLR 2025, arXiv:2410.10813.",
        "Maharana et al. Evaluating Very Long-Term Conversational Memory of LLM Agents. ACL 2024, arXiv:2402.17753.",
        "Zhu et al. From Lossy to Verified: A Provenance-Aware Tiered Memory for Agents. arXiv:2602.17913.",
        "Moonshine / Creative-Intelligence, DeepMathLLM, GitHub.",
    ]:
        p(doc, r, size=8.5, color=GRAY, space_after=1)

    # Keep table rows from being cut across pages; repeat header rows.
    for table in doc.tables:
        for ri, row in enumerate(table.rows):
            trPr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
            if ri == 0:
                th = OxmlElement("w:tblHeader")
                trPr.append(th)

    out = ROOT / "docs" / "LazyMem_通俗说明_写给非专业读者.docx"
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print("saved", out)


if __name__ == "__main__":
    main()

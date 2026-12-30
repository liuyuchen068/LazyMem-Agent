# LazyMem-SCOUT

**长期运行 LLM Agent 的高效记忆构建与查询**  
从“写前压缩”转向“查询时证据预算分配”。

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Dataset](https://img.shields.io/badge/benchmark-LongMemEval--S%20%7C%20LoCoMo-orange)](https://github.com/xiaowu0162/LongMemEval)

LazyMem 是一个**写入阶段不调用生成式 LLM**的长期记忆体：原始会话以不可变 turn 保存，辅以本地 BM25 与 bge-micro-v2 向量索引；查询阶段在严格的 token 预算内组装带时间戳的原始证据，由 reader 回答。SCOUT 是在 LazyMem 之上的失效驱动研究智能体，它在 dev 集上实际运行了 9 轮迭代并记录了 4 条失败路径。

> 本题原目标有三个：写入 token 降低 50%、查询 token 不增加、精度提升 20%。  
> **结果：前两个 token 目标在明确口径下达成；端到端精度目标未达成。** 检索证据召回显著提升，但本地 Qwen3-4B reader 没有把它转化为问答正确率。这是一个刻意保留的负结果，不是隐瞒。

## 核心结果

| 指标 | BM25 基线 | LazyMem | 说明 |
|---|---:|---:|---|
| 写入 LLM token/对话 | >1,200K（SOTA） | **0** | 本题给定的 SOTA 数值来自题目 |
| 写入 token/对话（含本地 BGE，本地算力） | 1,200K（题目给定） | **101.6K** | −91.5%；50.8M 为 500 条对话的本地编码总量 |
| 查询总 token（held-out 100 题 max） | 1,253 | **1,254** | 低于 Mem0 的 1,277（1,268 输入 + 9 输出） |
| turn recall（test 400） | 75.4% | **90.2%** | 配对置换检验 p=0.0002 |
| all-evidence（test 400） | 66.8% | **85.4%** | 相对提升 27.7% |
| 规则 QA（held-out 100） | 48% | **49%** | 相对 +2.1%，McNemar p=1.0，**未达 20% 目标** |
| LoCoMo turn recall（300 题） | 67.9% | **70.6%** | 次要数据集的检索复核 |

- 构建 token：生成式 LLM 为 0；若把本地 BGE 编码也计入，平均 101.6K/对话，相对 1.2M 基线下降 91.5%。  
- 查询 token：严格预算包含 reader 输出；最大 1,254 < 1,277。题目只给出写入 >1,200K；查询 1,268 输入 + 9 输出是 TierMem 论文对 Mem0 的外部评测（arXiv:2602.17913），作为保守参照。  
- 端到端问答：证据变全，但 4B reader 没有变得更好。全证据覆盖子集上，BM25 为 61.9%，LazyMem 为 52.9%。  
- 公开 SOTA 的 GPT-4.1-mini 对比未完成（本机没有该 API），因此不宣称已在同一条件下超过 SOTA 20%。

## 为什么不是一个“写摘要”的记忆

现有 Mem0、A-Mem、MemoryOS、Nemori 都近似“每轮交互后立即调用 LLM 抽取”。写的时候不知道未来会问什么，因此摘要必然是有损映射：若 f 不是单射，就存在共享同一记忆但正确查询不同的历史。LazyMem 把不可逆决策从写入侧移到查询侧：

- **写入**：BM25Plus + 本地 BGE + 时间/角色元数据，零生成式 LLM token。  
- **查询**：稀疏/稠密 z-score 融合（最终 w=0.75），按 token 预算贪心选择证据，再交给 reader。  
- **可审计**：答案 package 带 turn id 与日期，失败时能定位是“检索缺失”还是“reader 答错”。

![architecture](results/figures/fig0_architecture.png)

## SCOUT：9 轮真实迭代与 4 条失败路径

| 轮 | 配置 | turn recall | all-evidence | 决策 |
|---:|---|---:|---:|---|
| 0 | bm25_baseline | 0.769 | 0.688 | 接受 |
| 1 | bm25_planner | 0.762 | 0.667 | 淘汰：planner 挤占预算 |
| 2 | dense_35 | 0.807 | 0.729 | 接受 |
| 3 | dense_50 | 0.845 | 0.781 | 接受 |
| 4 | dense_65 | 0.884 | 0.844 | 接受 |
| 5 | dense_75 | **0.900** | **0.854** | **最终配置** |
| 6 | dense_85 | 0.860 | 0.812 | 淘汰：assistant 切面下降 |
| 7 | dense_75_session_diversity | 0.900 | 0.854 | 淘汰：无改进 |
| 8 | dense_75_neighbor | 0.413 | 0.240 | 淘汰：邻接挤占预算 |

完整记录：[results/agent/research_log.md](results/agent/research_log.md)  
逐轮证据包：[results/agent/](results/agent/)  
图：[iteration curve](results/figures/fig2_iteration_curve.png) · [weight ablation](results/figures/fig5_weight_ablation.png)

SCOUT 借鉴 Moonshine 的“显式活动链 / 失败路径 / 持久化日志”，以及 Creative-Intelligence 的归档与复现原则；没有直接 fork 原仓库，而是针对 token-精度曲线重新实现了工具层。失败路径统一记录为：卡在哪一步、精确数值、障碍类别。

## 文档

- [智能体运行与迭代结果总结.pdf](docs/智能体运行与迭代结果总结.pdf) — 6 页结果 PDF（用户要求的运行/迭代总结）
- [LazyMem_通俗说明_写给非专业读者.docx](docs/LazyMem_通俗说明_写给非专业读者.docx) — 给完全不了解该行业读者的 11 页通俗说明
- [LazyMem_研究说明.docx](docs/LazyMem_研究说明.docx) — 14 页技术版 Word 报告（问题、智能体、数学结果与方法）
- [汇报_LazyMem-SCOUT.pptx](docs/汇报_LazyMem-SCOUT.pptx) — 19 页汇报 PPT（全篇 Microsoft YaHei，统一蓝灰主色 + 红色强调；每页已写入演讲者备注）
- [汇报讲稿_LazyMem-SCOUT.docx](docs/汇报讲稿_LazyMem-SCOUT.docx) — 约 16 分钟逐页讲稿 + 7 个答辩追问预案
- BGE-micro-v2 页的四条公式由 LaTeX 渲染为 PNG 后插入（`results/figures/bge_formula_*.png`），不是 PPT 文本公式。
- [final_result_summary.json](results/final_result_summary.json) — 所有主结果与统计量
- [test400_summary_lazymem_final.json](results/test400_summary_lazymem_final.json) — 400 题 test 检索

## 快速复现

```bash
python -m pip install -r requirements.txt

# 1) 数据（不随仓库分发）
python scripts/download_data.py --out data

# 2) 模型与 tokenizer（本机使用 bge-micro-v2 + Qwen3-4B-Instruct-2507 GGUF）
#    HuggingFace:
#    TaylorAI/bge-micro-v2  ->  onnx/model_quantized.onnx, vocab.txt
#    unsloth/Qwen3-4B-Instruct-2507-GGUF -> Qwen3-4B-Instruct-2507-Q4_K_M.gguf
#    启动 reader（OpenAI 兼容）:
#    llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --port 8082 --ctx-size 8192 --parallel 2 -ngl 99

# 3) 缓存
python scripts/build_plan_cache.py --data data/longmemeval_s_cleaned.json --out cache/plans_qwen2.5_3b.jsonl
python scripts/build_embed_cache.py --data data/longmemeval_s_cleaned.json \
  --model models/bge_micro/model_quantized.onnx --vocab models/bge_micro/vocab.txt \
  --out cache/longmemeval_bge_micro.npz

# 4) 研究智能体与终评
python scripts/run_agent.py --data data/longmemeval_s_cleaned.json --out results/agent
python scripts/evaluate_final.py --base-url http://127.0.0.1:8082 --out results/final

# 5) 分析与图表
python scripts/analyze_results.py
python scripts/make_word_report.py
python scripts/make_pdf_summary.py
python scripts/make_ppt.py
```

说明：`scripts/evaluate_final.py` 默认跑全量 400 test QA，耗时较长；常用快速复核入口是 `scripts/analyze_results.py`（读取本仓库已保留的 JSONL）。LoCoMo 复跑用 `scripts/eval_locomo.py`。

## Token 账本

严格总预算为 1,268 token（含 reader 输出预留 48）。无 planner 时：

```text
system + question + date/headers + evidence + reader output <= 1,268
```

- 写入：0 生成式 LLM token；本地 BGE 编码按对话平均约 101.6K token；  
- 查询：最终系统在 held-out 100 上输入平均 1,204、输出平均 25.8，最大总计 1,254；  
- 失败路径：planner 每次约 100 token，导致证据预算下降，实测无增益；  
- 如果只计算“生成式 LLM token”，写入降幅为 100%；如果本地编码也计入，降幅为 91.5%。

## 目录

```text
src/lazymem/
  retrieval.py     多路检索、预算选择、证据包装
  dense.py         本地 ONNX 编码器与内容寻址缓存
  llm.py           本地 reader/planner/judge 客户端
  agent.py         SCOUT 失效驱动研究循环
  evaluation.py    检索与 QA 评测入口
  metrics.py       bootstrap / McNemar / 配对置换 / 规则匹配
scripts/
  run_agent.py, evaluate_final.py, analyze_results.py
  build_embed_cache.py, build_plan_cache.py, eval_locomo.py
  make_word_report.py, make_pdf_summary.py, make_ppt_v2.py
  make_beginners_word.py, make_speech.py, add_ppt_notes.py
results/
  agent/, figures/, test400_*, final_result_summary.json
docs/
  总结 PDF、研究说明 DOCX、通俗说明 DOCX、汇报讲稿 DOCX、汇报 PPTX
```

## 限制

1. 本机无法访问 GPT-4.1-mini，端到端 QA 使用 Qwen3-4B；公开 SOTA 数字不能与本文直接对齐。  
2. held-out QA 为 100 题，95% CI 较宽；400 题检索指标更稳定。  
3. 规则匹配与 4B judge 都不是官方 judge；judge 在个别样本上有误判，所以规则匹配为主指标。  
4. 本地 BGE 不是零成本；在完整成本模型中应按本地算力重新计价。  
5. 研究结论是“检索可以大幅改善，但 QA 不会自动改善”，不是“已经解决全部技术诉求”。  

## 参考

Mem0 (arXiv:2504.19413) · A-Mem (arXiv:2502.12110) · MemoryOS (arXiv:2506.06326) · Nemori (arXiv:2508.03341) · LongMemEval (arXiv:2410.10813) · LoCoMo (arXiv:2402.17753) · TierMem (arXiv:2602.17913) · [Moonshine](https://github.com/DeepMathLLM/Moonshine) · [Creative-Intelligence](https://github.com/DeepMathLLM/Creative-Intelligence)

MIT License.

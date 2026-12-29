"""Aggregate key results, run paired statistics, and generate report figures."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lazymem.metrics import bootstrap_ci, mcnemar_exact, paired_permutation
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GRAY, ORANGE, GREEN = "#1F4E79", "#C00000", "#7F7F7F", "#ED7D31", "#548235"
FIG = ROOT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def load_jsonl(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def ci(values):
    m, lo, hi = bootstrap_ci(values, n_boot=2000)
    return {"mean": m, "lo": lo, "hi": hi}


def main():
    base_qa = load_jsonl(ROOT / "results" / "strict_test100_qa_bm25_baseline.jsonl")
    final_qa = load_jsonl(ROOT / "results" / "strict_test100_qa_lazymem_final.jsonl")
    # Retrieval is reported on the full 400-question test split when available;
    # QA is reported on the stratified 100-question held-out sample.
    ret_base_path = ROOT / "results" / "test400_ret_bm25_baseline.jsonl"
    ret_final_path = ROOT / "results" / "test400_ret_lazymem_final.jsonl"
    if not (ret_base_path.exists() and ret_final_path.exists()):
        ret_base_path = ROOT / "results" / "strict_test100_ret_bm25_baseline.jsonl"
        ret_final_path = ROOT / "results" / "strict_test100_ret_lazymem_final.jsonl"
    base_ret = load_jsonl(ret_base_path)
    final_ret = load_jsonl(ret_final_path)
    history = json.loads((ROOT / "results" / "agent" / "agent_history.json").read_text(encoding="utf-8"))
    best = json.loads((ROOT / "results" / "agent" / "agent_best.json").read_text(encoding="utf-8"))
    locomo = json.loads((ROOT / "results" / "locomo" / "retrieval_summary.json").read_text(encoding="utf-8"))

    def qa_stats(rows):
        by = {}
        for t in sorted(set(r["question_type"] for r in rows)):
            rr = [r for r in rows if r["question_type"] == t]
            by[t] = {"n": len(rr), "rule_acc": statistics.mean(r["rule_correct"] for r in rr),
                     "judge_acc": statistics.mean(r["judge_correct"] for r in rr)}
        return {
            "n": len(rows),
            "rule_acc": statistics.mean(r["rule_correct"] for r in rows),
            "rule_acc_ci": ci([float(r["rule_correct"]) for r in rows]),
            "judge_acc": statistics.mean(r["judge_correct"] for r in rows),
            "token_f1": statistics.mean(r["token_f1"] for r in rows),
            "reader_input_avg": statistics.mean(r["reader_input_tokens"] for r in rows),
            "reader_output_avg": statistics.mean(r["reader_output_tokens"] for r in rows),
            "query_total_avg": statistics.mean(r["reader_input_tokens"] + r["reader_output_tokens"] for r in rows),
            "query_total_max": max(r["reader_input_tokens"] + r["reader_output_tokens"] for r in rows),
            "by_type": by,
        }

    verdict = {
        "base": qa_stats(base_qa), "final": qa_stats(final_qa),
        "mcnemar_rule": mcnemar_exact([r["rule_correct"] for r in base_qa], [r["rule_correct"] for r in final_qa]),
        "mcnemar_judge": mcnemar_exact([r["judge_correct"] for r in base_qa], [r["judge_correct"] for r in final_qa]),
    }
    verdict["relative_rule_gain"] = verdict["final"]["rule_acc"] / max(1e-9, verdict["base"]["rule_acc"]) - 1

    def ret_stats(rows):
        return {
            "n": len(rows),
            "turn_recall": statistics.mean(r["turn_recall"] for r in rows if r["turn_recall"] is not None),
            "session_recall": statistics.mean(r["session_recall"] for r in rows if r["session_recall"] is not None),
            "all_evidence_rate": statistics.mean(r["all_evidence"] for r in rows if r["all_evidence"] is not None),
            "turn_ci": ci([r["turn_recall"] for r in rows if r["turn_recall"] is not None]),
            "all_ci": ci([float(r["all_evidence"]) for r in rows if r["all_evidence"] is not None]),
            "avg_pack_tokens": statistics.mean(r["pack_tokens"] for r in rows),
            "max_input_tokens": max(r["query_input_tokens"] for r in rows),
            "capacity_possible_rate": statistics.mean(
                float(r["all_evidence_tokens"] <= max(1, r["budget"])) for r in rows if r["n_gold"] > 0
            ),
            "by_type": {
                t: {
                    "n": len([r for r in rows if r["question_type"] == t and r["n_gold"] > 0]),
                    "turn_recall": statistics.mean(r["turn_recall"] for r in rows if r["question_type"] == t and r["turn_recall"] is not None),
                    "all_evidence_rate": statistics.mean(r["all_evidence"] for r in rows if r["question_type"] == t and r["all_evidence"] is not None),
                } for t in sorted(set(r["question_type"] for r in rows if r["n_gold"] > 0))
            },
        }

    ret = {"base": ret_stats(base_ret), "final": ret_stats(final_ret)}
    ret["permutation_turn"] = paired_permutation(
        [r["turn_recall"] for r in base_ret if r["n_gold"] > 0],
        [r["turn_recall"] for r in final_ret if r["n_gold"] > 0],
    )
    ret["permutation_all"] = paired_permutation(
        [float(r["all_evidence"]) for r in base_ret if r["n_gold"] > 0],
        [float(r["all_evidence"]) for r in final_ret if r["n_gold"] > 0],
    )

    # token/ budget analysis
    embed_tokens = 50_785_539
    embed_per_conv = embed_tokens / 500
    token_summary = {
        "mem0_build_tokens_per_conv": 1_200_000,
        "lazymem_llm_build_tokens": 0,
        "lazymem_local_embedding_tokens_total": embed_tokens,
        "lazymem_local_embedding_tokens_per_conv": embed_per_conv,
        "build_reduction_including_local_embedding": 1 - embed_per_conv / 1_200_000,
        "mem0_query_total": 1277,
        "lazymem_query_total_avg": verdict["final"]["query_total_avg"],
        "lazymem_query_total_max": verdict["final"]["query_total_max"],
        "local_embedding_unique_vectors": 189515,
        "corpus_turns_total": 246750,
    }

    summary = {"qa": verdict, "retrieval": ret, "tokens": token_summary,
               "agent_best": best, "locomo": locomo, "splits": json.loads((ROOT / "cache" / "splits.json").read_text())}
    (ROOT / "results" / "final_result_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------------- Figure 1: token accounting ----------------
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.2))
    ax = axes[0]
    labels = ["Mem0\n(GPT-4.1-mini)", "A-Mem\n(GPT-4.1-mini)", "LazyMem\n(本地向量)"]
    vals = [1200, 1200, embed_per_conv / 1000]
    colors = [GRAY, GRAY, RED]
    bars = ax.bar(labels, vals, color=colors, width=0.55)
    ax.set_ylabel("写入 token / 对话（千）")
    ax.set_title("A. 记忆构建 token", loc="left", fontweight="bold")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 20, f"{v:,.0f}K", ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, 1450)
    ax.text(0, 1320, "Mem0/A-Mem 为题目给定 SOTA 数值", color=GRAY, fontsize=8)
    ax = axes[1]
    labels = ["Mem0\n输入+输出", "LazyMem\n平均", "LazyMem\n最大"]
    vals = [1277, verdict["final"]["query_total_avg"], verdict["final"]["query_total_max"]]
    bars = ax.bar(labels, vals, color=[GRAY, BLUE, BLUE], width=0.55)
    ax.axhline(1277, color=RED, linestyle="--", linewidth=1.2)
    ax.text(-0.42, 1345, "SOTA 线 1,277", color=RED, ha="left", fontsize=8)
    ax.set_ylim(0, 1600)
    ax.set_ylabel("查询 token / 问题")
    ax.set_title("B. 查询 token（本机 4B reader）", loc="left", fontweight="bold")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() - 110, f"{v:,.0f}", ha="center", va="top", fontsize=10, color="white")
    fig.suptitle("Token 账本：零生成式写入，查询不越线", fontweight="bold", fontsize=14)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_token_accounting.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # ---------------- Figure 2: iteration curve ----------------
    rounds = [r for r in history]
    x = [r["round"] for r in rounds]
    turn = [r["metrics"]["turn_recall"] for r in rounds]
    alle = [r["metrics"]["all_evidence_rate"] for r in rounds]
    fig, ax = plt.subplots(figsize=(11.5, 4.2))
    ax.plot(x, turn, marker="o", color=BLUE, label="turn-level evidence recall")
    ax.plot(x, alle, marker="s", color=RED, label="all-evidence rate")
    for r in rounds:
        if r["round"] in (0, 5):
            ax.annotate(r["label"], (r["round"], r["metrics"]["turn_recall"]),
                        textcoords="offset points", xytext=(0, 12), ha="center", fontsize=8)
        if r["round"] in (6, 7, 8):
            ax.annotate(r["label"].replace("dense_75_", ""), (r["round"], r["metrics"]["all_evidence_rate"]),
                        textcoords="offset points", xytext=(0, -16), ha="center", fontsize=7, color=GRAY)
    ax.set_xticks(x)
    ax.set_xticklabels([str(i) for i in x])
    ax.set_xlabel("SCOUT iteration")
    ax.set_ylabel("score")
    ax.set_ylim(0.15, 1.0)
    ax.set_title("失败驱动的迭代：先语义检索，再做有边界的试探", loc="left", fontweight="bold")
    ax.grid(alpha=0.25, axis="y")
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_iteration_curve.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # ---------------- Figure 3: held-out QA ----------------
    names = ["rule accuracy", "LLM-judge accuracy"]
    bvals = [verdict["base"]["rule_acc"], verdict["base"]["judge_acc"]]
    fvals = [verdict["final"]["rule_acc"], verdict["final"]["judge_acc"]]
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    width = 0.34
    xs = np.arange(2)
    ax.bar(xs - width / 2, bvals, width, color=GRAY, label="BM25 baseline")
    ax.bar(xs + width / 2, fvals, width, color=BLUE, label="LazyMem (dense $w$=0.75)")
    for i, (b, f) in enumerate(zip(bvals, fvals)):
        ax.text(i - width / 2, b + 0.015, f"{b:.2f}", ha="center", fontsize=10)
        ax.text(i + width / 2, f + 0.015, f"{f:.2f}", ha="center", fontsize=10)
    ax.set_xticks(xs); ax.set_xticklabels(names)
    ax.set_ylim(0, 0.8); ax.set_ylabel("accuracy on held-out 100")
    ax.set_title("同 reader、同 token 预算下的端到端问答（规则口径不显著）", loc="left", fontweight="bold")
    ax.text(0.5, 0.76, f"McNemar p={verdict['mcnemar_rule']['p']:.2f} (n.s.)", ha="center", fontsize=8.5, color=GRAY)
    ax.legend(); ax.grid(alpha=0.2, axis="y")
    fig.tight_layout()
    fig.savefig(FIG / "fig3_qa_accuracy.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # ---------------- Figure 4: retrieval by type ----------------
    types = sorted(ret["base"]["by_type"])
    labels_cn = {"knowledge-update": "知识更新", "multi-session": "多会话", "single-session-assistant": "单会话-助手",
                 "single-session-preference": "单会话-偏好", "single-session-user": "单会话-用户",
                 "temporal-reasoning": "时间推理"}
    b = [ret["base"]["by_type"][t]["turn_recall"] for t in types]
    f = [ret["final"]["by_type"][t]["turn_recall"] for t in types]
    fig, ax = plt.subplots(figsize=(11.5, 4.2))
    xs = np.arange(len(types)); width = 0.38
    ax.bar(xs - width / 2, b, width, color=GRAY, label="BM25 baseline")
    ax.bar(xs + width / 2, f, width, color=BLUE, label="LazyMem")
    ax.set_xticks(xs); ax.set_xticklabels([labels_cn.get(t, t) for t in types], rotation=12)
    ax.set_ylim(0, 1.05); ax.set_ylabel("turn-level evidence recall")
    ax.set_title("held-out 400：各题型证据召回", loc="left", fontweight="bold")
    ax.legend(); ax.grid(alpha=0.2, axis="y")
    fig.tight_layout()
    fig.savefig(FIG / "fig4_recall_by_type.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # ---------------- Figure 5: dense weight ablation ----------------
    dense_rounds = [r for r in history if r["label"].startswith("dense_") and "session" not in r["label"] and "neighbor" not in r["label"]]
    weights = [r["config"]["dense_weight"] for r in dense_rounds]
    scores = [r["score"] for r in dense_rounds]
    asst = [r["metrics"]["by_type"].get("single-session-assistant", {}).get("turn_recall", np.nan) for r in dense_rounds]
    fig, ax1 = plt.subplots(figsize=(9.5, 4.2))
    ax1.plot(weights, scores, marker="o", color=BLUE, label="composite")
    ax1.set_xlabel("dense weight w"); ax1.set_ylabel("composite", color=BLUE)
    ax2 = ax1.twinx(); ax2.plot(weights, asst, marker="s", color=RED, label="assistant turn recall")
    ax2.set_ylabel("assistant turn recall", color=RED); ax2.set_ylim(0, 1)
    ax1.set_title("权重扫描存在明显拐点：过高会损伤助手证据", loc="left", fontweight="bold")
    ax1.grid(alpha=0.2)
    lines1, labels1 = ax1.get_legend_handles_labels(); lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "fig5_weight_ablation.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    # ---------------- Figure 6: LoCoMo ----------------
    cats = ["multi-hop", "temporal", "open-domain", "single-hop", "adversarial"]
    cb = [locomo["bm25_baseline"]["by_category"].get(c, {}).get("turn_recall", 0) for c in cats]
    cf = [locomo["lazymem_dense75"]["by_category"].get(c, {}).get("turn_recall", 0) for c in cats]
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    xs = np.arange(len(cats)); width = 0.38
    ax.bar(xs - width / 2, cb, width, color=GRAY, label="BM25")
    ax.bar(xs + width / 2, cf, width, color=ORANGE, label="LazyMem dense")
    ax.set_xticks(xs); ax.set_xticklabels(cats)
    ax.set_ylim(0, 1); ax.set_ylabel("turn-level evidence recall")
    ax.set_title("LoCoMo 300 题复核", loc="left", fontweight="bold")
    ax.legend(); ax.grid(alpha=0.2, axis="y")
    fig.tight_layout()
    fig.savefig(FIG / "fig6_locomo.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    print(json.dumps({"qa": verdict, "retrieval": ret, "tokens": token_summary}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

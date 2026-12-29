"""Create the architecture diagram used in the report and slides."""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GRAY, LIGHT, YELLOW = "#1F4E79", "#C00000", "#595959", "#EAF0F7", "#FFF2CC"


def box(ax, x, y, w, h, title, lines, fc=LIGHT, ec=BLUE, title_color=BLUE, fs=10):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.025",
                       linewidth=1.2, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h - 0.045, title, ha="center", va="top", fontsize=fs,
            fontweight="bold", color=title_color)
    if lines:
        ax.text(x + 0.045, y + h - 0.15, lines, ha="left", va="top", fontsize=7.6, color="#222222", linespacing=1.45)


def arrow(ax, p1, p2, color=GRAY, lw=1.3, style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=12, color=color, linewidth=lw))


def main():
    out = Path(__file__).resolve().parents[1] / "results" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(12, 5.2))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    # write side
    ax.text(0.01, 0.97, "写入阶段  ·  LLM generation tokens = 0", fontsize=12, fontweight="bold", color=RED, va="top")
    box(ax, 0.01, 0.57, 0.18, 0.30, "原始交互", "session / turn\ntimestamp\nrole + content", fc="#F2F2F2", ec=GRAY, title_color="#333333")
    box(ax, 0.23, 0.57, 0.22, 0.30, "确定性索引", "BM25Plus\ndate metadata\nspeaker / role", fc=LIGHT)
    box(ax, 0.49, 0.57, 0.22, 0.30, "本地语义编码", "bge-micro-v2\n384-d cosine\n(no hosted API)", fc=LIGHT)
    box(ax, 0.75, 0.57, 0.24, 0.30, "不可变证据库", "turn_id → raw text\nsession/date\nnever summarized", fc="#F2F2F2", ec=GRAY, title_color="#333333")
    arrow(ax, (0.19, 0.72), (0.23, 0.72)); arrow(ax, (0.45, 0.72), (0.49, 0.72)); arrow(ax, (0.71, 0.72), (0.75, 0.72))
    # query side
    ax.text(0.01, 0.47, "查询阶段  ·  预算约束：输入 + 输出 + 可选的 planner ≤ 1,268 tokens", fontsize=12, fontweight="bold", color=BLUE, va="top")
    box(ax, 0.01, 0.10, 0.16, 0.25, "问题 q", "question\nquestion_date\ncues: count/pref/update", fc="#F2F2F2", ec=GRAY, title_color="#333333")
    box(ax, 0.21, 0.10, 0.18, 0.25, "混合检索", "z(BM25) 与 z(cos)\n(1-w)·z_BM25 + w·z_dense\nw = 0.75", fc=LIGHT)
    box(ax, 0.43, 0.10, 0.19, 0.25, "预算化证据选择", "rank + session coverage\nraw turns only\ntraceable evidence pack", fc=LIGHT)
    box(ax, 0.66, 0.10, 0.16, 0.25, "Qwen3-4B reader", "concise answer\nor abstain\n≤ 48 new tokens", fc="#E2EFDA", ec="#548235", title_color="#375623")
    box(ax, 0.86, 0.10, 0.13, 0.25, "答案", "answer + evidence ids", fc="#F2F2F2", ec=GRAY, title_color="#333333")
    arrow(ax, (0.17, 0.225), (0.21, 0.225)); arrow(ax, (0.39, 0.225), (0.43, 0.225)); arrow(ax, (0.62, 0.225), (0.66, 0.225)); arrow(ax, (0.82, 0.225), (0.86, 0.225))
    # query to indexes arrows
    arrow(ax, (0.28, 0.35), (0.28, 0.57), color=BLUE, lw=1.0)
    arrow(ax, (0.59, 0.35), (0.59, 0.57), color=BLUE, lw=1.0)
    ax.text(0.04, 0.025, "注：失败分支的 LLM query planner 会占用同一预算；实测被淘汰（见失败路径）。", fontsize=8, color=GRAY)
    plt.tight_layout()
    fig.savefig(out / "fig0_architecture.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()

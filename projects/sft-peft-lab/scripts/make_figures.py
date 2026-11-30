"""Generate project-1 figures from results/main_table.md (verified final numbers).

图表标签使用“实验配置”而非 A1/A2 代号；格式错误率+输出长度、训练时长+峰值显存
分别合并为一张双轴图。

Run from projects/sft-peft-lab:
    E:\\anaconda\\envs\\qwen\\python.exe scripts\\make_figures.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

BLUE = "#4C78A8"
ORANGE = "#F58518"
GREEN = "#54A24B"
RED = "#E45756"
GREY = "#9D9D9D"
TEAL = "#72B7B2"
TEXT = "#222222"

plt.rcParams.update({
    "figure.dpi": 160,
    "savefig.dpi": 220,
    "font.size": 10,
    "font.family": ["Microsoft YaHei"],
    "axes.unicode_minus": False,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": "#E6E6E6",
    "grid.linewidth": 0.7,
    "legend.frameon": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
})


def save(fig: plt.Figure, name: str) -> None:
    path = OUT / name
    fig.savefig(path, bbox_inches="tight")
    print("wrote", path)


def rotate_xlabels(ax, rotation=28, fontsize=8):
    ax.tick_params(axis="x", labelsize=fontsize)
    for label in ax.get_xticklabels():
        label.set_rotation(rotation)
        label.set_ha("right")


# 实验配置（不再使用 A1/A2 代号）
CONFIGS = [
    "基座",
    "LoRA r16（all）",
    "LoRA r16（all，seed43）",
    "LoRA r64（all）",
    "DoRA r16（all）",
    "AdaLoRA（32→16）",
    "QLoRA r16（all）",
    "全参（lr=2e-5）",
    "LoRA q/v（r16）",
    "LoRA attn（r16）",
    "LoRA MLP（r16）",
]
ACC = [39.88, 53.68, 52.54, 53.53, 52.62, 48.82, 50.34, 52.54, 49.36, 50.95, 52.77]
PPL = [19.970, 20.405, None, 21.166, 20.403, 20.064, 20.838, 20.252, 20.466, 20.448, 20.160]
FMT = [92.42, 1.90, 2.20, 1.14, 1.97, 2.05, 3.56, 2.27, 2.50, 1.82, 2.05]
LEN = [291.2, 127.9, 130.2, 126.0, 128.0, 126.7, 140.0, 127.9, 129.6, 128.4, 127.1]
TIME = [None, 15.2, 14.0, 20.1, 25.5, 39.9, 29.6, 14.9, 28.5, 16.8, 13.1]
MEM = [2.44, 5.82, 5.82, 6.27, 5.82, 6.19, 3.58, 6.78, 5.70, 5.73, 5.75]


# ---- Fig 1: accuracy ---------------------------------------------------------
colors = [GREY] + [BLUE] * 10
colors[5] = RED  # AdaLoRA negative result
fig, ax = plt.subplots(figsize=(9.8, 5.4))
y = np.arange(len(CONFIGS))
bars = ax.barh(y, ACC, color=colors, edgecolor="white", height=0.66)
for b, v in zip(bars, ACC):
    ax.text(v + 0.5, b.get_y() + b.get_height() / 2, f"{v:.2f}%",
            va="center", fontsize=8)
ax.set_yticks(y)
ax.set_yticklabels(CONFIGS, fontsize=8)
ax.invert_yaxis()
ax.set_xlim(0, 62)
ax.set_xlabel("GSM8K 准确率（%）")
ax.set_title("项目 1：各实验配置的 GSM8K 准确率（greedy，seed 42）")
ax.axvline(53.11, color=ORANGE, linestyle="--", linewidth=1.2, label="LoRA r16 两 seed 均值 53.11%")
ax.legend(loc="lower right", fontsize=8)
fig.text(0.01, -0.07, "AdaLoRA 为已验证的负结果；DoRA 未 merge 52.62%（merge 后 53.22%）。数据来源：results/main_table.md。",
         fontsize=8, color="#666666")
save(fig, "fig1_gsm8k_accuracy.png")
plt.close(fig)

# ---- Fig 2: PPL --------------------------------------------------------------
keep = [i for i, v in enumerate(PPL) if v is not None]
labels = [CONFIGS[i] for i in keep]
vals = [PPL[i] for i in keep]
colors = [GREY] + [BLUE] * (len(labels) - 1)
if "AdaLoRA（32→16）" in labels:
    colors[labels.index("AdaLoRA（32→16）")] = RED
fig, ax = plt.subplots(figsize=(10.4, 4.8))
bars = ax.bar(labels, vals, color=colors, edgecolor="white", width=0.66)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.3f}",
            ha="center", va="bottom", fontsize=7)
ax.axhline(19.970, color=GREY, linestyle="--", linewidth=1.2, label="基座 19.970")
ax.set_ylim(19.4, 21.6)
ax.set_ylabel("通用 PPL（越低越好）")
ax.set_title("项目 1：各实验配置的通用困惑度（PPL）/ 遗忘")
ax.legend(loc="upper left", fontsize=8)
rotate_xlabels(ax, rotation=30, fontsize=7)
fig.text(0.01, -0.15, "PPL 越高表示遗忘越多；LoRA r64 遗忘最多，AdaLoRA 遗忘最少但学得也最少。数据来源：results/main_table.md。",
         fontsize=8, color="#666666")
save(fig, "fig2_ppl.png")
plt.close(fig)

# ---- Fig 3: format + length in ONE dual-axis chart --------------------------
fig, ax = plt.subplots(figsize=(11.8, 5.0))
x = np.arange(len(CONFIGS))
bars_len = ax.bar(x, LEN, color="#9ECAE1", width=0.62, edgecolor="white", label="平均输出长度（左轴）")
for i, v in enumerate(LEN):
    ax.text(i, v + 5, f"{v:.1f}", ha="center", va="bottom", fontsize=7)
ax.set_ylabel("平均输出长度（token）")
ax.set_ylim(0, 330)
ax2 = ax.twinx()
ax2.plot(x, FMT, color=RED, marker="o", linewidth=1.8, markersize=4,
         label="格式错误率（右轴，对数）")
for i, v in enumerate(FMT):
    if i == 0:
        continue
    ax2.annotate(f"{v:.2f}", (i, v), textcoords="offset points", xytext=(0, 8),
                 ha="center", fontsize=7, color=RED)
ax2.set_yscale("log")
ax2.set_ylim(0.8, 150)
ax2.set_ylabel("格式错误率（%，对数轴）")
ax2.grid(False)
ax.set_xticks(x)
ax.set_xticklabels(CONFIGS)
rotate_xlabels(ax, rotation=30, fontsize=7)
ax.set_title("项目 1：SFT 首先对齐格式，再提升准确率（格式错误率 + 输出长度）")
ax2.annotate("基座 92.4%", xy=(0, 92.42), xytext=(1.2, 70),
             arrowprops=dict(arrowstyle="->", color=RED, lw=1),
             color=RED, fontsize=8)
lines, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax.legend(lines + lines2, labels1 + labels2, loc="upper right", fontsize=8)
fig.text(0.01, -0.15, "基座输出长且大多缺少 ####；SFT 后格式错误率 92.4%→约 2%，长度 291→约 128。数据来源：results/main_table.md。",
         fontsize=8, color="#666666")
save(fig, "fig3_format_length.png")
plt.close(fig)

# ---- Fig 4: training time + peak memory in ONE dual-axis chart --------------
fig, ax = plt.subplots(figsize=(11.4, 4.9))
xk = [i for i, v in enumerate(TIME) if v is not None]
xl = [CONFIGS[i] for i in xk]
tv = [TIME[i] for i in xk]
mv = [MEM[i] for i in xk]
c = [BLUE] * len(xl)
if "AdaLoRA（32→16）" in xl:
    c[xl.index("AdaLoRA（32→16）")] = RED
ax.bar(xl, tv, color=c, edgecolor="white", width=0.62, label="训练时长（左轴）")
for i, v in enumerate(tv):
    ax.text(i, v + 0.6, f"{v:.1f}", ha="center", va="bottom", fontsize=7)
ax.set_ylabel("训练时长（分钟）")
ax2 = ax.twinx()
ax2.plot(xl, mv, color=ORANGE, marker="o", linewidth=1.8, markersize=4,
         label="峰值显存（右轴）")
for i, v in enumerate(mv):
    ax2.annotate(f"{v:.2f}", (i, v), textcoords="offset points", xytext=(0, 8),
                 ha="center", fontsize=7, color="#B5651D")
ax2.set_ylabel("峰值显存（GB）")
ax2.grid(False)
rotate_xlabels(ax, rotation=30, fontsize=7)
ax.set_title("项目 1：效率权衡（训练时长 + 峰值显存）")
lines, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax.legend(lines + lines2, labels1 + labels2, loc="upper left", fontsize=8)
fig.text(0.01, -0.15, "QLoRA 用 3.58GB（比 LoRA 少 39%）但准确率低 2.77 个点；AdaLoRA 训练时间是 LoRA r16 的 2.6 倍。数据来源：results/main_table.md。",
         fontsize=8, color="#666666")
save(fig, "fig4_efficiency.png")
plt.close(fig)

print("done:", OUT)

"""Generate project-1 figures from results/main_table.md (verified final numbers).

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


CONFIGS = ["A0", "A1", "A1₂", "A2", "A3", "A4", "A5", "A6", "B1", "B2", "B3"]
METHODS = ["base", "LoRA r16", "LoRA r16 s43", "LoRA r64", "DoRA r16", "AdaLoRA", "QLoRA r16", "full FT", "LoRA qv", "LoRA attn", "LoRA MLP"]
ACC = [39.88, 53.68, 52.54, 53.53, 52.62, 48.82, 50.34, 52.54, 49.36, 50.95, 52.77]
PPL = [19.970, 20.405, None, 21.166, 20.403, 20.064, 20.838, 20.252, 20.466, 20.448, 20.160]
FMT = [92.42, 1.90, 2.20, 1.14, 1.97, 2.05, 3.56, 2.27, 2.50, 1.82, 2.05]
LEN = [291.2, 127.9, 130.2, 126.0, 128.0, 126.7, 140.0, 127.9, 129.6, 128.4, 127.1]
TIME = [None, 15.2, 14.0, 20.1, 25.5, 39.9, 29.6, 14.9, 28.5, 16.8, 13.1]
MEM = [2.44, 5.82, 5.82, 6.27, 5.82, 6.19, 3.58, 6.78, 5.70, 5.73, 5.75]

# ---- Fig 1: accuracy ---------------------------------------------------------
colors = [GREY] + [BLUE] * 10
colors[5] = RED  # A4 AdaLoRA negative result
fig, ax = plt.subplots(figsize=(9.4, 4.6))
y = np.arange(len(CONFIGS))
bars = ax.barh(y, ACC, color=colors, edgecolor="white", height=0.66)
for b, v in zip(bars, ACC):
    ax.text(v + 0.5, b.get_y() + b.get_height() / 2, f"{v:.2f}%",
            va="center", fontsize=8)
ax.set_yticks(y)
ax.set_yticklabels([f"{c}  {m}" for c, m in zip(CONFIGS, METHODS)], fontsize=8)
ax.invert_yaxis()
ax.set_xlim(0, 62)
ax.set_xlabel("GSM8K accuracy (%)")
ax.set_title("Project 1: GSM8K accuracy (greedy, seed 42)")
ax.axvline(53.11, color=ORANGE, linestyle="--", linewidth=1.2, label="A1 mean 53.11%")
ax.legend(loc="lower right", fontsize=8)
fig.text(0.01, -0.07, "A4 is a verified negative result; A3 is unmerged 52.62% (merged 53.22%). "
                      "Source: results/main_table.md.", fontsize=8, color="#666666")
save(fig, "fig1_gsm8k_accuracy.png")
plt.close(fig)

# ---- Fig 2: PPL --------------------------------------------------------------
keep = [i for i, v in enumerate(PPL) if v is not None]
labels = [CONFIGS[i] for i in keep]
vals = [PPL[i] for i in keep]
colors = [GREY] + [BLUE] * (len(labels) - 1)
colors[labels.index("A4") if "A4" in labels else 0] = RED
fig, ax = plt.subplots(figsize=(8.6, 4.2))
bars = ax.bar(labels, vals, color=colors, edgecolor="white", width=0.66)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.3f}",
            ha="center", va="bottom", fontsize=8)
ax.axhline(19.970, color=GREY, linestyle="--", linewidth=1.2, label="base 19.970")
ax.set_ylim(19.4, 21.6)
ax.set_ylabel("generic PPL (lower is better)")
ax.set_title("Project 1: generic PPL / forgetting")
ax.legend(loc="upper left", fontsize=8)
fig.text(0.01, -0.08, "Higher PPL = more forgetting. A2 (r64) forgets most; A4 least but also learns least. "
                      "Source: results/main_table.md.", fontsize=8, color="#666666")
save(fig, "fig2_ppl.png")
plt.close(fig)

# ---- Fig 3: format + length --------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2))
x = np.arange(len(CONFIGS))
b1 = axes[0].bar(x, FMT, color=[GREY] + [BLUE] * 10, edgecolor="white", width=0.66)
for b, v in zip(b1, FMT):
    axes[0].text(b.get_x() + b.get_width() / 2, v + (2 if v < 20 else 2),
                 f"{v:.1f}%", ha="center", va="bottom", fontsize=7)
axes[0].set_xticks(x)
axes[0].set_xticklabels(CONFIGS)
axes[0].set_ylim(0, 105)
axes[0].set_ylabel("format error rate (%)")
axes[0].set_title("Format error rate (SFT's first gain)")
axes[0].annotate("base 92.4%", xy=(0, 92.42), xytext=(1.0, 80),
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1), color=RED, fontsize=8)
b2 = axes[1].bar(x, LEN, color=[GREY] + [TEAL] * 10, edgecolor="white", width=0.66)
for b, v in zip(b2, LEN):
    axes[1].text(b.get_x() + b.get_width() / 2, v + 3, f"{v:.0f}",
                 ha="center", va="bottom", fontsize=7)
axes[1].set_xticks(x)
axes[1].set_xticklabels(CONFIGS)
axes[1].set_ylim(0, 330)
axes[1].set_ylabel("mean output length (tokens)")
axes[1].set_title("Mean output length")
fig.suptitle("Project 1: SFT first aligns format, then accuracy", fontsize=13, fontweight="bold")
fig.text(0.01, -0.04, "Base output is long and mostly lacks ####; A1 cuts length 291→128 and format errors 92.4%→1.9%. "
                      "Source: results/main_table.md.", fontsize=8, color="#666666")
save(fig, "fig3_format_length.png")
plt.close(fig)

# ---- Fig 4: efficiency ------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2))
xk = [i for i, v in enumerate(TIME) if v is not None]
xl = [CONFIGS[i] for i in xk]
tv = [TIME[i] for i in xk]
mv = [MEM[i] for i in xk]
c = [BLUE] * len(xl)
if "A4" in xl: c[xl.index("A4")] = RED
b1 = axes[0].bar(xl, tv, color=c, edgecolor="white", width=0.66)
for b, v in zip(b1, tv):
    axes[0].text(b.get_x() + b.get_width() / 2, v + 0.7, f"{v:.1f}",
                 ha="center", va="bottom", fontsize=8)
axes[0].set_ylabel("training time (min)")
axes[0].set_title("Training time")
axes[0].tick_params(axis="x", rotation=30)
b2 = axes[1].bar(xl, mv, color=[BLUE] * len(xl), edgecolor="white", width=0.66)
for b, v in zip(b2, mv):
    axes[1].text(b.get_x() + b.get_width() / 2, v + 0.08, f"{v:.2f}",
                 ha="center", va="bottom", fontsize=8)
axes[1].set_ylabel("peak GPU memory (GB)")
axes[1].set_title("Peak GPU memory")
axes[1].tick_params(axis="x", rotation=30)
fig.suptitle("Project 1: efficiency trade-offs", fontsize=13, fontweight="bold")
fig.text(0.01, -0.04, "QLoRA uses 3.58GB (−39% vs LoRA) but loses 2.77 points; AdaLoRA costs 2.6× A1 time. "
                      "B1 time was affected by GPU contention (*). Source: results/main_table.md.", fontsize=8, color="#666666")
save(fig, "fig4_efficiency.png")
plt.close(fig)

print("done:", OUT)

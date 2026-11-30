"""Generate report figures from the final verified experiment results.

Run from project2-posttrain root:
    E:\\anaconda\\envs\\qwen\\python.exe scripts\\make_figures.py

Sources:
- P1 C-dev pass@1: reports/FINAL_RESULTS_20261130.md §1 / final_summary.json eval_*_C.json
- P5 pass@1 / pass@8: reports/FINAL_RESULTS_20261130.md §3 + FINAL_ALL_RESULTS.json
- PPL: FINAL_RESULTS_20261130.md §3 / final_summary.json
- A100 1.7B GRPO: results/aggregated/a100/*.json

The numbers below are the final verified values after the pass@1 verifier fix.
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

# ---- palette -----------------------------------------------------------------
BLUE = "#4C78A8"
ORANGE = "#F58518"
GREEN = "#54A24B"
RED = "#E45756"
TEAL = "#72B7B2"
GREY = "#9D9D9D"
GOLD = "#B79F00"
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


def annotate_bars(ax, bars, fmt="{:.3f}", dy=0.006, fontsize=8):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + dy, fmt.format(h),
                ha="center", va="bottom", fontsize=fontsize, color=TEXT)


# ---------------------------------------------------------------------------
# Fig 1: Phase A PEFT/SFT selection, C dev pass@1
# ---------------------------------------------------------------------------
arms = ["A1\nLoRA r16", "A2\nLoRA r64\n(selected)", "A3\nDoRA r16",
        "A4\nQLoRA r16", "A6\nGSM8K", "A6′\nOT3", "D1\n1.7B LoRA"]
vals = [0.1000, 0.1133, 0.1133, 0.0967, 0.1000, 0.0967, 0.1200]
colors = [BLUE, RED, BLUE, BLUE, BLUE, BLUE, TEAL]

fig, ax = plt.subplots(figsize=(9.2, 4.2))
bars = ax.bar(arms, vals, color=colors, width=0.66, edgecolor="white")
annotate_bars(ax, bars, fmt="{:.3f}", dy=0.0025)
ax.set_ylim(0, 0.14)
ax.set_ylabel("C dev pass@1")
ax.set_title("Phase A: SFT / PEFT selection on C dev (300 questions)")
ax.text(0.01, 0.98, "selected arm = A2 (pre-registered rule)", transform=ax.transAxes,
        ha="left", va="top", fontsize=8, color="#666666")
fig.text(0.01, -0.06, "D1 is 1.7B; others are 0.6B. Source: FINAL_RESULTS_20261130.md §1.",
         fontsize=8, color="#666666")
save(fig, "fig1_p1_peft_cdev.png")
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 2: P5 0.6B methods across four benchmarks
# ---------------------------------------------------------------------------
methods = ["SFT A2", "DPO 0.6B", "GRPO 0.6B", "BC 0.6B", "PPO 0.6B"]
benchmarks = ["GSM8K", "MATH-500", "GSM-Symbolic", "LiveMathBench"]
data = {
    "SFT A2":      [0.6156, 0.348, 0.578, 0.080],
    "DPO 0.6B":    [0.2676, 0.162, 0.196, 0.060],
    "GRPO 0.6B":   [0.6224, 0.366, 0.546, 0.075],
    "BC 0.6B":     [0.6194, 0.390, 0.554, 0.080],
    "PPO 0.6B":    [0.0000, 0.000, 0.000, 0.000],
}
colors = [BLUE, ORANGE, GREEN, TEAL, GREY]

x = np.arange(len(benchmarks))
width = 0.16
fig, ax = plt.subplots(figsize=(10.2, 4.6))
for i, m in enumerate(methods):
    bars = ax.bar(x + (i - 2) * width, data[m], width,
                  label=m, color=colors[i], edgecolor="white")
    annotate_bars(ax, bars, fmt="{:.3f}", dy=0.004, fontsize=7)
ax.set_xticks(x)
ax.set_xticklabels(benchmarks)
ax.set_ylim(0, 0.72)
ax.set_ylabel("pass@1")
ax.set_title("P5: 0.6B post-training methods on public benchmarks")
ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.5, 1.02), fontsize=8)
fig.text(0.01, -0.06, "PPO collapsed (all 0); this is a negative result, not a plotting omission. "
                      "Source: FINAL_RESULTS_20261130.md §3.", fontsize=8, color="#666666")
save(fig, "fig2_p5_06b_methods.png")
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 3: 1.7B comparison (SFT / DPO / GRPO)
# ---------------------------------------------------------------------------
labels = ["D1 SFT\n1.7B", "1.7B DPO", "1.7B GRPO"]
gsm = [0.7862, 0.4261, 0.7703]
math = [0.484, 0.250, 0.526]
x = np.arange(len(labels))
width = 0.34
fig, ax = plt.subplots(figsize=(7.4, 4.2))
b1 = ax.bar(x - width/2, gsm, width, label="GSM8K", color=BLUE, edgecolor="white")
b2 = ax.bar(x + width/2, math, width, label="MATH-500", color=ORANGE, edgecolor="white")
annotate_bars(ax, b1, fmt="{:.3f}", dy=0.004, fontsize=8)
annotate_bars(ax, b2, fmt="{:.3f}", dy=0.004, fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.set_ylim(0, 0.9)
ax.set_ylabel("pass@1")
ax.set_title("P4/P5: 1.7B comparison (GSM8K vs MATH-500)")
ax.legend(ncols=2, loc="upper left")
fig.text(0.01, -0.06, "1.7B GRPO: GSM8K slightly below D1, MATH-500 above D1; mixed result. "
                      "Source: FINAL_RESULTS_20261130.md §3–§4.", fontsize=8, color="#666666")
save(fig, "fig3_p5_17b_compare.png")
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 4: pass@1 vs pass@8 (GSM8K / MATH-500)
# ---------------------------------------------------------------------------
methods = ["SFT A2", "GRPO 0.6B", "DPO 0.6B", "PPO 0.6B"]
colors = [BLUE, GREEN, ORANGE, GREY]
p1_gsm = [0.6156, 0.6224, 0.2676, 0.0000]
p8_gsm = [0.8461, 0.8560, 0.5830, 0.00076]
p1_math = [0.348, 0.366, 0.162, 0.000]
p8_math = [0.558, 0.598, 0.408, 0.002]

fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.0), sharey=True)
for ax, title, p1, p8 in [
    (axes[0], "GSM8K", p1_gsm, p8_gsm),
    (axes[1], "MATH-500", p1_math, p8_math),
]:
    x = np.arange(len(methods))
    width = 0.34
    bars1 = ax.bar(x - width/2, p1, width, label="pass@1", color="#9ECAE1", edgecolor="white")
    bars8 = ax.bar(x + width/2, p8, width, label="pass@8", color=colors, edgecolor="white")
    # pass@8 colors by method, pass@1 all light blue
    for i, b in enumerate(bars8):
        b.set_color(colors[i])
    annotate_bars(ax, bars1, fmt="{:.3f}", dy=0.01, fontsize=7)
    annotate_bars(ax, bars8, fmt="{:.3f}", dy=0.01, fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(methods, rotation=15, ha="right")
    ax.set_title(title)
    ax.set_ylim(0, 1.02)
axes[0].set_ylabel("score")
axes[1].legend(ncols=2, loc="upper right")
fig.suptitle("P5: pass@1 vs pass@8 (0.6B)", fontsize=13, fontweight="bold")
fig.text(0.01, -0.04, "PPO pass@8 is ~0.0008/0.002 and visually indistinguishable from 0. "
                      "Source: FINAL_RESULTS_20261130.md §3.", fontsize=8, color="#666666")
save(fig, "fig4_pass1_pass8.png")
plt.close(fig)

# ---------------------------------------------------------------------------
# Fig 5: PPL on F group
# ---------------------------------------------------------------------------
names = ["GRPO", "Selected SFT", "DPO", "BC", "PPO"]
vals = [16.451, 16.475, 16.478, 16.815, 17.301]
colors = [GREEN, BLUE, ORANGE, TEAL, GREY]
fig, ax = plt.subplots(figsize=(8.2, 3.9))
bars = ax.barh(names, vals, color=colors, edgecolor="white")
for b, v in zip(bars, vals):
    ax.text(v + 0.02, b.get_y() + b.get_height() / 2, f"{v:.3f}",
            va="center", fontsize=9)
ax.set_xlim(16.0, 17.55)
ax.set_xlabel("PPL (lower is better)")
ax.set_title("P5: perplexity on F group (MATH-PPL)")
fig.text(0.01, -0.08, "SFT/DPO/GRPO nearly identical; PPO worse (collapsed). "
                      "Source: FINAL_RESULTS_20261130.md §3.", fontsize=8, color="#666666")
save(fig, "fig5_ppl.png")
plt.close(fig)

print("done:", OUT)

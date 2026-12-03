"""Generate SFT multi-seed figures from project2 seed43/44 results."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "figures" / "sft_3seed"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 200
plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False

# pass@1 from server results (seed43/44)
P5 = {
    "a2_lora_r64": {
        43: {"gsm8k": 0.6209249431387415, "math500": 0.318, "gsmsymbolic": 0.576, "livemathbench": 0.070},
        44: {"gsm8k": 0.6027293404094011, "math500": 0.324, "gsmsymbolic": 0.574, "livemathbench": 0.060},
    },
    "a3_dora_r16": {
        43: {"gsm8k": 0.6027293404094011, "math500": 0.338, "gsmsymbolic": 0.562, "livemathbench": 0.095},
        44: {"gsm8k": 0.6087945413191812, "math500": 0.314, "gsmsymbolic": 0.544, "livemathbench": 0.060},
    },
    "d1_qwen17b_lora_r16": {
        43: {"gsm8k": 0.7702805155420773, "math500": 0.490, "gsmsymbolic": 0.762, "livemathbench": 0.110},
        44: {"gsm8k": 0.7778620166793025, "math500": 0.490, "gsmsymbolic": 0.750, "livemathbench": 0.100},
    },
}
C_DEV = {
    "a1_lora_r16": {43: 0.1200, 44: 0.1300},
    "a2_lora_r64": {43: 0.1000, 44: 0.0967},
    "a3_dora_r16": {43: 0.0833, 44: 0.1000},
    "a4_qlora_r16": {43: 0.0967, 44: 0.0933},
    "a6_gsm8k_lora_r16": {43: 0.0733, 44: 0.1133},
    "a6p_ot3_lora_r16": {43: 0.0933, 44: 0.1067},
    "d1_qwen17b_lora_r16": {43: 0.1333, 44: 0.1333},
}
A6 = {43: {"gsm8k": 0.5367702805155421, "ppl": 20.247224774655688},
      44: {"gsm8k": 0.5291887793783169, "ppl": 20.252435397879797}}
BENCHES = ["gsm8k", "math500", "gsmsymbolic", "livemathbench"]
LABEL = {
    "a2_lora_r64": "A2 0.6B LoRA r64",
    "a3_dora_r16": "A3 0.6B DoRA r16",
    "d1_qwen17b_lora_r16": "D1 1.7B LoRA r16",
}
COLORS = {"a2_lora_r64": "#2b6cb0", "a3_dora_r16": "#dd6b20", "d1_qwen17b_lora_r16": "#2f855a"}

# summary json
summary = {"p5": P5, "c_dev": C_DEV, "a6": A6, "note": "seed43/44; D1 is 1.7B; C dev missing d1 seed44"}
(OUT / "sft_3seed_metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

# 1. grouped benchmark pass@1, seed mean + range
fig, ax = plt.subplots(figsize=(10.5, 5.4))
x = np.arange(len(BENCHES))
w = 0.25
for i, (cfg, vals) in enumerate(P5.items()):
    means = [np.mean([vals[s][b] for s in vals]) for b in BENCHES]
    lows = [min(vals[s][b] for s in vals) for b in BENCHES]
    highs = [max(vals[s][b] for s in vals) for b in BENCHES]
    err = [np.array(means) - np.array(lows), np.array(highs) - np.array(means)]
    bars = ax.bar(x + (i - 1) * w, means, w, label=LABEL[cfg], color=COLORS[cfg],
                  yerr=err, capsize=3, error_kw={"elinewidth": 1, "ecolor": "#444"})
    for bar, m in zip(bars, means):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.012,
                f"{m:.1%}", ha="center", va="bottom", fontsize=7.5)
ax.set_xticks(x)
ax.set_xticklabels(["GSM8K", "MATH-500", "GSM-Symbolic", "LiveMathBench"])
ax.set_ylabel("pass@1")
ax.set_ylim(0, 0.9)
ax.set_title("SFT pass@1 by benchmark（seed43/44 均值，error bar=min–max）")
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(OUT / "01_p5_pass1_by_benchmark.png", bbox_inches="tight")
plt.close(fig)

# 2. macro average with seed points
fig, ax = plt.subplots(figsize=(8.6, 5.0))
cfgs = list(P5)
xs = np.arange(len(cfgs))
for i, cfg in enumerate(cfgs):
    seed_means = [np.mean(list(P5[cfg][s].values())) for s in P5[cfg]]
    ax.bar(i, np.mean(seed_means), width=0.5, color=COLORS[cfg], alpha=0.9)
    ax.scatter([i] * len(seed_means), seed_means, color="black", zorder=3, s=28)
    for s, y in zip(P5[cfg], seed_means):
        ax.annotate(f"s{s}", (i, y), textcoords="offset points", xytext=(8, 0), fontsize=8, va="center")
    ax.text(i, np.mean(seed_means) + 0.012, f"{np.mean(seed_means):.1%}", ha="center", fontsize=9, fontweight="bold")
ax.set_xticks(xs)
ax.set_xticklabels([LABEL[c] for c in cfgs], rotation=12)
ax.set_ylabel("macro pass@1")
ax.set_ylim(0, 0.62)
ax.set_title("SFT 四 benchmark 宏平均（点=单 seed）")
ax.grid(axis="y", alpha=0.25)
ax.text(0.02, 0.95, "D1 是 1.7B，不与 0.6B 直接比较", transform=ax.transAxes,
        fontsize=8, color="#555", va="top")
fig.tight_layout()
fig.savefig(OUT / "02_p5_macro_pass1.png", bbox_inches="tight")
plt.close(fig)

# 3. C dev
fig, ax = plt.subplots(figsize=(9.0, 5.4))
labels = [f"{k}  s{s}" for k in C_DEV for s in C_DEV[k]]
vals = [C_DEV[k][s] for k in C_DEV for s in C_DEV[k]]
colors = ["#2b6cb0" if k.startswith("a2") else "#dd6b20" if k.startswith("a3") else "#2f855a" if k.startswith("d1") else "#718096" for k in C_DEV for s in C_DEV[k]]
ax.barh(labels, vals, color=colors)
for y, v in enumerate(vals):
    ax.text(v + 0.002, y, f"{v:.1%}", va="center", fontsize=7.5)
ax.set_xlabel("C dev pass@1")
ax.set_xlim(0, 0.17)
ax.set_title("C dev（DeepMath held-out，300 题；缺 D1 seed44）")
ax.grid(axis="x", alpha=0.25)
fig.tight_layout()
fig.savefig(OUT / "03_c_dev_pass1.png", bbox_inches="tight")
plt.close(fig)

# 4. A6 control
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.4))
seeds = sorted(A6)
gsm = [A6[s]["gsm8k"] for s in seeds]
ppl = [A6[s]["ppl"] for s in seeds]
axes[0].bar([f"seed{s}" for s in seeds], gsm, color="#4a5568")
for i, v in enumerate(gsm):
    axes[0].text(i, v + 0.01, f"{v:.1%}", ha="center", fontsize=9)
axes[0].set_ylim(0, 0.65)
axes[0].set_ylabel("GSM8K accuracy")
axes[0].set_title("A6 full：GSM8K 数据源对照")
axes[0].grid(axis="y", alpha=0.25)
axes[1].bar([f"seed{s}" for s in seeds], ppl, color="#805ad5")
for i, v in enumerate(ppl):
    axes[1].text(i, v + 0.4, f"{v:.2f}", ha="center", fontsize=9)
axes[1].set_ylim(0, 24)
axes[1].set_ylabel("PPL")
axes[1].set_title("A6 full：F 组 PPL")
axes[1].grid(axis="y", alpha=0.25)
fig.suptitle("A6 数据源对照（非 PEFT 主实验）", y=1.02)
fig.tight_layout()
fig.savefig(OUT / "04_a6_control.png", bbox_inches="tight")
plt.close(fig)

print("saved", OUT)
for p in sorted(OUT.glob("*.png")):
    print(p.name)

# 项目 1：PEFT / SFT 消融（Qwen3-0.6B-Base）

> 状态：**已完成、只读归档**。数据：GSM8K 1319 题，base 模型 Qwen3-0.6B-Base；完整细节见
> [`reports/report_v2.md`](reports/report_v2.md) 与 [`docs/项目1_PEFT_SFT消融_实验手册.md`](docs/项目1_PEFT_SFT消融_实验手册.md)。

## 1. 一句话结论

SFT 的第一收益是**格式对齐**（基座 92.4% 输出没有 `####`，A1 后格式错误率 1.9%、长度 291→128、准确率 39.88%→53.68%）；LoRA/DoRA/全参在 n=2、SE≈1.4 点下**未观察到显著差异**；AdaLoRA 与 QLoRA 是明确的负向/权衡结果。

## 2. 主结果（greedy，seed 42）

| 配置     | 方法              |                  GSM8K | Δ vs A1 均值 |  格式错误率 |   通用 ppl ↓ |    训练时长 |       峰值显存 |
| ------ | --------------- | ---------------------: | ---------: | -----: | ---------: | ------: | ---------: |
| A0     | base（只评测）       |                 39.88% |     −13.23 | 92.42% |     19.970 |       — |     2.44GB |
| **A1** | LoRA r16        |             **53.68%** |      +0.57 |  1.90% |     20.405 | 15.2min |     5.82GB |
| A1₂    | LoRA r16 seed43 |                 52.54% |      −0.57 |  2.20% |          — | 14.0min |     5.82GB |
| A2     | LoRA r64        |                 53.53% |      +0.42 |  1.14% |     21.166 | 20.1min |     6.27GB |
| A3     | DoRA r16        | 52.62%（merge 后 53.22%） |      −0.49 |  1.97% |     20.403 | 25.5min |     5.82GB |
| A4     | AdaLoRA 32→16   |                 48.82% |  **−4.28** |  2.05% | **20.064** | 39.9min |     6.19GB |
| A5     | QLoRA r16       |                 50.34% |      −2.77 |  3.56% |     20.838 | 29.6min | **3.58GB** |
| A6     | 全参              |                 52.54% |      −0.57 |  2.27% |     20.252 | 14.9min |     6.78GB |
| B1     | LoRA q,v        |                 49.36% |      −3.75 |  2.50% |     20.466 | 28.5min |     5.70GB |
| B2     | LoRA attn       |                 50.95% |      −2.16 |  1.82% |     20.448 | 16.8min |     5.73GB |
| B3     | LoRA MLP        |                 52.77% |      −0.34 |  2.05% |     20.160 | 13.1min |     5.75GB |

A1 两 seed 均值 **53.11%**，σ≈0.80；1319 题 SE≈1.4 点。

## 3. 关键结论

1. **格式收益远大于方法差异**：base→A1 主要来自格式/长度对齐；
2. **LoRA r16、r64、DoRA、全参未观察到显著差异**；A2 rank 饱和且遗忘最多；
3. **AdaLoRA 是有效负结果**：修正剪枝后 48.82%（相对 A1 均值 −4.28，约 3×SE），训练 2.6× A1；
4. **QLoRA 是显存-效果权衡**：3.58GB（−39%），但 50.34%（−2.77）；
5. **MLP 适配是关键**：只加 MLP 52.77%（−0.34），只加 attention −2.16，只加 q,v −3.75；
6. **“LoRA 比全参忘得少”不成立**：rank 越大 ppl 漂移越大；
7. **loss 与 pass@1 不同步**：A2 loss 最低但准确率不最高，必须生成式评测。

## 4. 目录

```text
sft-peft-lab/
├─ README.md              # 本文件（简洁入口）
├─ requirements.txt
├─ configs/               # 8 组训练配置
├─ src/                   # 训练/评测/复算代码
├─ scripts/               # 批量运行脚本
├─ data/                  # 数据（raw/processed 不入库）
├─ outputs/               # 训练产物（gitignored）
├─ results/               # 指标/评测 JSON/主结果表
├─ reports/
│  ├─ report_v2.md        # 完整实验报告
│  ├─ report_template.md
│  └─ figures/            # ★ 实验图表
├─ docs/                  # 实验手册
└─ archive/               # 历史审计/旧 README（只读）
   ├─ README.md
   ├─ audits/
   └─ legacy_README.md
```

## 5. 图表

| 图 | 文件 |
|---|---|
| GSM8K 准确率 | [`reports/figures/fig1_gsm8k_accuracy.png`](reports/figures/fig1_gsm8k_accuracy.png) |
| 通用 PPL / 遗忘 | [`reports/figures/fig2_ppl.png`](reports/figures/fig2_ppl.png) |
| 格式错误率 / 输出长度 | [`reports/figures/fig3_format_length.png`](reports/figures/fig3_format_length.png) |
| 训练时长 / 显存 | [`reports/figures/fig4_efficiency.png`](reports/figures/fig4_efficiency.png) |

重新生成：

```powershell
cd projects\sft-peft-lab
E:\anaconda\envs\qwen\python.exe scripts\make_figures.py
```

## 6. 复现

```powershell
cd projects\sft-peft-lab
E:\anaconda\envs\qwen\python.exe src\train_sft.py --config configs\a1_lora_r16_all.yaml
E:\anaconda\envs\qwen\python.exe src\eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a1_lora_r16_all
E:\anaconda\envs\qwen\python.exe src\summarize_results.py
```

完整结果表：[`results/main_table.md`](results/main_table.md)；历史审计与复算：[`archive/audits/`](archive/audits/)。

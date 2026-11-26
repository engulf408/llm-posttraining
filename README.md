# 大模型后训练实习 · 项目工作区

> 从会话 `session-3592bf59-1cfa-4da1-8d04-99be99a3f14c` 迁移而来（2026-11-24）。
> 本工作区用于：准备大模型后训练（SFT / RLHF / RL）方向实习的项目与投递材料。

## 目录结构

```
大模型后训练实习/
├── README.md                       ← 本文件：工作区说明与当前状态
├── 对话上下文.md                    ← 从上一轮对话迁移的完整背景、决策与待办
├── docs/
│   ├── 大模型后训练实习项目路线图.md   ← 7 周计划、项目设计、算力预算、投递策略
│   └── 项目1_PEFT_SFT消融_实验手册.md  ← 项目 1 的可执行手册（配置/代码/指标/坑）
├── projects/
│   ├── sft-peft-lab/               ← 项目 1 代码（待搭建）
│   └── grpo-lora-lab/              ← 项目 2 代码（待搭建）
└── notes/                          ← 面试笔记、公式手推、面经摘录
```

## 当前状态（2026-11-24）

| 项 | 状态 |
|---|---|
| 环境 | conda env `qwen`：Python 3.11.18 + torch 2.11.0+cu128，RTX 5070 12G（sm_120），已确认可用 |
| 底座模型 | 已定 `Qwen/Qwen3-0.6B-Base`（备选 `Qwen/Qwen2.5-1.5B-Instruct`），决策与下载命令见项目 1 手册 §2.1 |
| 路线图 | v2 已完成（7 周寒假冲刺版） |
| 项目 1 手册 | 已完成，随时可以开跑 |
| 项目 1 代码 | **全部完成并整理**：A0–A6 + B1–B3 + 第二 seed + 遗忘 ppl + merge 评测；README 已重写（代码逐块讲解 + debug 手册），中间产物已清理，保留 A1 适配器给项目 2 冷启动 |
| 项目 2 设计 | 已在路线图中，待项目 1 完成后细化 |
| 投递 | 计划 12 月上旬用简历 v1 开始投日常实习 |

## 下一步（按顺序）

1. **明天先跑 A4 重训**（配置已修正 `tfinal` 语义，命令见下），约 45 分钟：
   ```powershell
   conda activate qwen
   cd projects/sft-peft-lab
   python src/train_sft.py --config configs/a4_adalora.yaml
   python src/eval_gsm8k.py --model D:/models/Qwen3-0.6B-Base --adapter outputs/a4_adalora_r32to16 --tag a4_adalora --save-preds
   python src/eval_ppl.py  --model D:/models/Qwen3-0.6B-Base --adapter outputs/a4_adalora_r32to16 --file data/general_holdout.jsonl --tag a4_adalora
   python src/summarize_results.py
   ```
   跑完更新 `results/main_table.md` 与 `reports/report_v2.md` 的 AdaLoRA 部分。
2. 读 `reports/report_v2.md`，把简历 bullet 落到简历；准备项目 1 的 3/10 分钟讲稿与手撕（MHA/LoRA/GRPO loss）。
3. 启动项目 2（GRPO × LoRA）：用项目 1 的 A1 SFT 模型做冷启动，沿用手册的评测与记录流程。
4. 12 月上旬投递日常实习（用简历 v1 + 项目 1 结果）；项目 2 出第一版后更新简历 v2。

## 关键约束（写进所有决策）

- **算力**：本机 5070 12G；可租 4090（¥1.2–1.9/时，项目总预算 ¥100–300）。
- **时间**：希望 2027 年寒假（约 1 月中）到岗；7 周内要出简历 v1。
- **知识**：Transformer 结构、ReLU/GeLU/SwiGLU、RoPE、PEFT（LoRA/QLoRA/DoRA/AdaLoRA）已掌握；强化学习、数据工程需补。
- **方向**：后训练算法/数据均可，项目设计以 PEFT 为实验轴、GRPO 为算法内核。

## 使用方式

- 在 DSH 中把本目录设为工作区即可继续，`对话上下文.md` 里有全部背景与决策记录。
- 原工作区（课程课件目录）中的这两份文档已迁移到本工作区 `docs/`，原目录不再保留。
- 课程代码仍在旧目录：`C:\Users\33709\Desktop\ai系统课课件\14-9节 Qwen3架构拆解与从零手写大模型\大模型构建三阶段：Pretrain、SFT与RLHF\code_3`（SFT loss_mask、DDP 预训练、手写 Qwen3 结构可作参考）。

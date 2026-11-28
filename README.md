# 大模型后训练实习 · 项目工作区

> 从会话 `session-3592bf59-1cfa-4da1-8d04-99be99a3f14c` 迁移而来（2026-11-24）；2026-11-28 完成设计冻结与目录重排。
> 用途：准备大模型后训练（SFT / RLHF / RL）方向实习的项目与投递材料。

## 当前状态（2026-11-28）

| 项 | 状态 |
|---|---|
| **总体** | **项目暂停中**：设计已冻结，**不租卡、不跑 GPU**（等用户开放优云智算权限） |
| 环境 | conda env `qwen`：Python 3.11.18 + torch 2.11.0+cu128，RTX 5070 12G（sm_120），已确认可用 |
| 项目 1 | **已完成、只读**：A0–A6 + B1–B3 + 双 seed + 统一 ppl + A4 修复重跑；两轮审计通过（第二轮无阻塞项） |
| 项目 2.0 设计 | **已冻结**（2026-11-28）：数学主线 v0.5.3 → 主实验方案 **B3c v2（100h）** + **调参协议 v4（软上限 116h）** + Phase C v1.6（Tier-2） |
| 项目 2.0 代码 | **仅骨架**（`projects/project2-posttrain/`，无实验代码/结果；P0 未启动） |
| 架构 | 已完成设计审查 + 目录重排（`docs/architecture/项目架构审查_v1.md`）；冻结声明 `docs/design/FROZEN.md` |
| 投递 | 12 月上旬用简历 v1 投日常实习（项目 1 数字）；项目 2.0 出 Tier-1 结果后再写简历 |

> **入口**：`docs/00_index.md`（5 分钟导读）→ `docs/design/FROZEN.md`（权威/禁改/变更流程）。新会话恢复背景：`docs/notes/对话上下文.md`。

## 目录结构

```
大模型后训练实习/
├── README.md                       ← 本文件：工作区说明与当前状态
├── TEAM.md                         ← 协作规则（Lead + Auditor + Architect；审计闭环/写权限）
├── docs/
│   ├── 00_index.md                 ← 5 分钟新人入口（项目1/项目2/审计/面试/架构）
│   ├── architecture/               ← 项目架构审查_v1.md + Markdown 链接检查脚本
│   ├── design/
│   │   ├── FROZEN.md               ← 冻结声明（权威文档/冻结日期/变更流程）
│   │   ├── current/                ← 4 份冻结权威设计（v0.5.3 / B3c v2 / 调参 v4 / Phase C v1.6）
│   │   └── archive/                ← 18 份历史版本（只读）
│   ├── roadmap/                    ← 路线图 + 方案评估 v1–v3（历史规划，非执行权威）
│   ├── interview/                  ← 面试防守_联合评估_v1.md（冻结）
│   ├── project1/                   ← 项目 1 实验手册
│   └── notes/                      ← 对话上下文（迁移存档）
├── projects/
│   ├── sft-peft-lab/               ← 项目 1 代码（已完成、只读；路径不变）
│   ├── project2-posttrain/         ← 项目 2.0 骨架（configs/src/scripts/data/results/reports）
│   └── archive/                    ← 旧项目归档（dpo-pref-align、空目录 grpo-lora-lab）
└── reviews/                        ← 34 份审计报告 + 12 辅助文件 + INDEX.md（索引）
```

## 下一步（按顺序）

1. **等用户解除暂停/开放算力**（当前不租卡、不跑 GPU）。解除后从 P0 本地开始：数据卡/题级切分/两套 verifier/单测/冒烟，交付到 `projects/project2-posttrain/`。
2. **面试准备**（暂停期可做）：读 `docs/interview/面试防守_联合评估_v1.md`；项目 1 讲稿/手撕（MHA/LoRA/DPO loss）与简历 bullet。
3. 项目 2.0 出 Tier-1 结果后更新简历 v2；未出结果前**不写**结果型表述（见面试防守 R1 红线）。

## 关键约束（写进所有决策）

- **算力**：本机 5070 12G；可租 4090（¥1.2–1.9/时）；项目 2.0 预算上限 100h（软上限 116h）、总成本 ≤¥400。
- **时间**：希望 2027 年寒假（约 1 月中）到岗；12 月上旬出简历 v1。
- **知识**：Transformer 结构、ReLU/GeLU/SwiGLU、RoPE、PEFT（LoRA/QLoRA/DoRA/AdaLoRA）已掌握；强化学习、数据工程需补。
- **方向/边界**：PEFT 为实验轴；RLHF 只用标准 **DPO/PPO/GRPO**（不实现变体、不训练 RM/不微调 judge）；项目 2.0 定位"工程选型 + 证据链 + 失败分析"，不宣称创新/排名/可外推。

## 使用方式

- 在 DSH 中把本目录设为工作区继续；新会话先读 `docs/00_index.md`，恢复背景读 `docs/notes/对话上下文.md`。
- 修改任何**设计内容**前先读 `docs/design/FROZEN.md`（须新建版本 + 审计通过，禁止原地改 current）。
- 目录/文档新增遵守 `docs/architecture/项目架构审查_v1.md` §4 命名规范；改完跑 `python docs/architecture/check_links.py`。
- 历史路径说明：2026-11-28 前文档在 `docs/` 平铺、旧项目在 `projects/` 顶层；旧→新映射见架构审查 §5，历史报告内的旧路径不修（历史证据）。
- 课程代码仍在旧目录：`C:\Users\33709\Desktop\ai系统课课件\14-9节 Qwen3架构拆解与从零手写大模型\大模型构建三阶段：Pretrain、SFT与RLHF\code_3`（SFT loss_mask、DDP 预训练、手写 Qwen3 结构可作参考）。

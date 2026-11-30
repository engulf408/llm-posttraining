# 大模型后训练实习 · 项目工作区

> 公开仓库：https://github.com/engulf408/llm-posttraining

> 2026-11-30 更新：**4090 + A100 实验全部结束**；工作区已整理为「**两个独立项目 + 共享 docs/reviews + 只读归档**」。
> 仓库按**公开作品集**维护（当前文件已脱敏；历史 commit 不改写）。用途：大模型后训练（SFT / RLHF / RL）方向实习的项目与投递材料。

## 当前状态（2026-11-30）

| 项 | 状态 |
|---|---|
| **总体** | 实验已结束，**无训练在跑、不租卡**；进入「结果整理 → 简历/面试」阶段 |
| 项目 1 | **已完成、只读**：Qwen3-0.6B / GSM8K 上 PEFT-SFT 消融（A0–A6 + B1–B3 + 双 seed + ppl），两轮独立审计通过 |
| 项目 2.0 | **已完成**：新公开数据主线 → SFT 选优 → 0.6B DPO/PPO/GRPO+BC → 1.7B DPO/GRPO；4090（0.6B 全部 + D1 1.7B）+ A100 80G（1.7B GRPO） |
| 项目 2.0 设计 | 冻结版：v0.5.3 数学主线 + B3c v2 主实验（100h）+ 调参协议 v4（软上限 116h）+ Phase C v1.6（Tier-2，**未执行**） |
| 证据 | 关键 JSON + aggregated metrics 已入库（`projects/project2-posttrain/results/aggregated/`）；服务器原始 preds/大 JSON 不入库（见 `projects/project2-posttrain/artifacts/MANIFEST.md`） |
| 审计 | 根 `reviews/` 只放**跨项目**架构/整改/面试评估；项目级审计在各自 `projects/<proj>/reports/audits/`（索引见 `reviews/INDEX.md`） |
| 下一步 | 简历 v2 + 面试防守更新（项目 2 已有结果，按"工程选型+证据链+失败分析"讲）；Phase C 为可选 Tier-2，暂不排期 |

> **入口**：`docs/00_index.md`（5 分钟导读）→ `docs/design/FROZEN.md`（设计权威/禁改/变更流程）。新会话背景：`docs/notes/对话上下文.md`。

## 关键结果（数字均可在仓库内溯源）

**项目 1（0.6B / GSM8K PEFT SFT 消融）**：A1 LoRA r16 53.11%，全参 A5 55.91%；A4 AdaLoRA 修正后 48.82%（有效负结果，Δ−4.28）；详见 `projects/sft-peft-lab/reports/report_v2.md`。

**项目 2（0.6B / 1.7B 数学后训练，pass@1）**：

| 实验臂 | GSM8K | MATH-500 | 说明 |
|---|---:|---:|---|
| 选中 SFT（A2 LoRA r64，0.6B） | 0.6156 | 0.348 | P1 selection 选中 |
| GRPO 0.6B | **0.6224** | 0.366 | 与 SFT/BC 接近（pass@8 略高） |
| DPO 0.6B | 0.2676 | 0.162 | **明显负结果** |
| PPO 0.6B | 0.0000 | 0.0000 | **策略坍缩，失败负结果** |
| BC 0.6B | 0.6194 | 0.390 | 归因对照 |
| D1 SFT（1.7B） | **0.7862** | 0.484 | — |
| P4 1.7B DPO | 0.4261 | 0.250 | **DPO 破坏 1.7B 能力** |
| 1.7B GRPO（A100） | 0.7703 | **0.526** | 混合结果：MATH-500 高于 D1，GSM8K 略低 |

**边界**：不写 SOTA/首次/人类偏好对齐/规模有效；PPO 为失败负结果，DPO 为负结果，GRPO 只能写"接近 SFT/BC，未观察到稳定提升"。详见 `projects/project2-posttrain/reports/FINAL_RESULTS_20261130.md` 与 `projects/project2-posttrain/results/aggregated/FINAL_ALL_RESULTS.json`。

## 目录结构（成项分开）

```
大模型后训练实习/
├── README.md                     ← 本文件：工作区状态与导航
├── TEAM.md                       ← 协作规则（Lead/Auditor/Architect；审计闭环与放置规则）
├── .gitignore                    ← 公开仓库卫生：凭据/大件/IDE/服务器原始产物不入库
├── docs/                         ← 跨项目共享：设计冻结、路线图、面试、治理
│   ├── 00_index.md               ← 5 分钟新人入口
│   ├── design/{FROZEN.md,current/,archive/}
│   ├── architecture/             ← 架构审查 + Markdown 链接检查脚本
│   ├── roadmap/  interview/  project1/  notes/
├── projects/
│   ├── sft-peft-lab/             ← 项目 1（独立成项，已完成只读；路径保持不变）
│   │   └── reports/audits/       ← 项目 1 的 3 份审计 + 复算脚本
│   ├── project2-posttrain/       ← 项目 2（独立成项，已完成）
│   │   ├── README.md             ← 项目 2 总入口（结果/目录/复现/边界）
│   │   ├── configs/ src/ scripts/ tests/
│   │   ├── data/                 ← DATA_CARD + processed/raw（不入库）+ fixtures/
│   │   ├── outputs/              ← 训练产物（不入库）
│   │   ├── results/              ← aggregated/（入库证据）+ raw/（说明）+ local/（不入库）
│   │   ├── reports/              ← 实验报告 + INDEX.md + audits/（33 份项目级审计）
│   │   └── artifacts/            ← MANIFEST.md + local/（小结果）+ server/（原始大件，不入库）
│   └── archive/                  ← 历史归档（只读：旧 DPO 设计）
└── reviews/                      ← 根 reviews：仅跨项目（架构审查/整改/面试评估）+ INDEX.md
```

## 下一步（按顺序）

1. **简历 v2**：用项目 2 的 8 个工作臂结果写 bullet（必须落在"工程选型 + 证据链 + 失败分析"，PPO/DPO 负结果如实写）。
2. **面试防守更新**：`docs/interview/面试防守_联合评估_v1.md` 基于 v0.5.3 写于结果之前，需按实际结果更新（另开版本，不改原文）。
3. **可选**：Phase C（RLAIF，Tier-2）——预算与冻结设计见 `docs/design/current/`；当前不执行。
4. 需要新实验时：先走 `docs/design/FROZEN.md` 变更流程（新版本 + 审计），不原地改冻结设计。

## 关键约束（写进所有决策）

- **算力**：本机 RTX 5070 12G；租用 4090 24G / A100 80G 均已结束；项目 2 预算口径 100h（软上限 116h）、总成本 ≤¥400。
- **时间**：目标 2027 年寒假（约 1 月中）到岗；12 月上旬简历 v1，现已可出 v2。
- **方向/边界**：PEFT 为实验轴；RLHF 只用标准 **DPO/PPO/GRPO**（不实现变体、不训练 RM/不微调 judge）；不宣称创新/排名/可外推。
- **公开仓库纪律**：凭据、`.env`、私钥、`.idea/`、`.run/`、服务器原始大件一律不入库；当前文件已脱敏，**历史 commit 不改写**（旧 commit 中可能残留已移除的本地脚本，属已知限制）。

## 使用方式

- 新会话先读 `docs/00_index.md`，再读 `docs/design/FROZEN.md`；项目细节读各项目 `README.md`。
- 修改任何**设计内容**前先读 `docs/design/FROZEN.md`（须新建版本 + 审计通过，禁止原地改 `docs/design/current/`）。
- 目录/文档规范见 `docs/architecture/项目架构审查_v1.md` §4；改完跑 `python docs/architecture/check_links.py`。
- 课程代码仍在旧目录：`C:\Users\33709\Desktop\ai系统课课件\14-9节 Qwen3架构拆解与从零手写大模型\大模型构建三阶段：Pretrain、SFT与RLHF\code_3`（仅本地参考，不在本仓库）。

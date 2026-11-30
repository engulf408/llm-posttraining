# 工作区入口 · 5 分钟导读（docs/00_index.md）

> 更新：2026-11-30（项目分项 + 结果归档后）。
> **当前状态：实验全部结束**——项目 1 已完成（只读）；项目 2.0 已完成（4090 0.6B 全流程 + A100 1.7B GRPO）；**无训练在跑、不租卡**。
> 权威声明：`docs/design/FROZEN.md`。找东西前先看本页。

---

## 0. 这个仓库是什么

一位学生冲刺"大模型后训练（SFT / RLHF / RL）"实习的**公开作品集仓库**，包含两个独立项目 + 共享文档：
- **项目 1**（`projects/sft-peft-lab/`）：Qwen3-0.6B / GSM8K 上的 PEFT-SFT 消融（A0–A6 + B1–B3 + 双 seed + ppl），两轮独立审计通过；
- **项目 2.0**（`projects/project2-posttrain/`）：公开新数据主线 → SFT 选优 → 0.6B DPO/PPO/GRPO+BC → 1.7B DPO/GRPO；4090 + A100 完成；
- 共享：设计冻结（`docs/design/`）、路线图/历史规划、面试防守、架构治理、跨项目审计（根 `reviews/`）。

**如果只读 3 个文件**：`README.md` → 本页 → `docs/design/FROZEN.md`。

---

## 1. 五分钟阅读路径

| 顺序 | 读什么 | 为什么 |
|---|---|---|
| 1 | `README.md` | 工作区状态、两个项目的关键结果与边界（1 分钟） |
| 2 | 本页 | 找到你要的入口（1 分钟） |
| 3 | `docs/design/FROZEN.md` | 哪些文档是权威设计、哪些是历史、改动流程（2 分钟） |
| 4 | 按角色选：项目 1 → `projects/sft-peft-lab/README.md`；项目 2 → `projects/project2-posttrain/README.md`；面试 → `docs/interview/面试防守_联合评估_v1.md`（1 分钟定位） |

---

## 2. 按入口查找

### 2.1 项目 1（已完成、只读）

| 内容 | 路径 |
|---|---|
| 代码与说明（结果表/复现命令） | `projects/sft-peft-lab/README.md` |
| 结果报告 / 主表 / 汇总 | `projects/sft-peft-lab/reports/report_v2.md`、`projects/sft-peft-lab/results/main_table.md`、`projects/sft-peft-lab/results/summary.md` |
| 实验手册（设计/执行/坑/讲稿） | `docs/project1/项目1_PEFT_SFT消融_实验手册.md` |
| 评测口径说明 | `projects/sft-peft-lab/docs/评测指标与评测任务构建.md` |
| **项目 1 审计**（两轮闭环 + 复算脚本） | `projects/sft-peft-lab/reports/audits/`（3 份报告 + 10 个辅助文件） |

> 项目 1 路径**保持不变**（冻结），不要移动/改写；数字对账以 `projects/sft-peft-lab/results/` 原始文件为准。

### 2.2 项目 2.0（已完成：4090 0.6B + A100 1.7B GRPO）

**先读项目入口**：`projects/project2-posttrain/README.md` → 报告索引 `projects/project2-posttrain/reports/INDEX.md`。

| 内容 | 路径 |
|---|---|
| **最终结果汇总（推荐先读）** | `projects/project2-posttrain/reports/FINAL_RESULTS_20261130.md` |
| 机器可读汇总（全实验数字） | `projects/project2-posttrain/results/aggregated/FINAL_ALL_RESULTS.json` |
| 4090 P1–P5 聚合表 | `projects/project2-posttrain/results/aggregated/P1_P5_summary.md` |
| A100 1.7B GRPO 关键 JSON | `projects/project2-posttrain/results/aggregated/a100/`（train_record + GSM8K/MATH-500 eval） |
| **项目 2 审计**（33 份：设计评审 + P0 4 份 + 结果评估） | `projects/project2-posttrain/reports/audits/` |
| 服务器产物清单（原始大件不入库） | `projects/project2-posttrain/artifacts/MANIFEST.md` |
| 数据卡 / 数据库说明 | `projects/project2-posttrain/data/DATA_CARD.md`、`projects/project2-posttrain/data/README.md` |
| 配置与路径约定 | `projects/project2-posttrain/configs/README.md` |

**冻结设计（执行依据，共 4 份）**：

| # | 文档 | 角色 |
|---|---|---|
| 1 | `docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` | 数学主线基线（数据/license/revision、DATA_CARD、题级切分、统一口径、评测标准） |
| 2 | `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md` | 主实验方案（RQ1–RQ4、实验矩阵、100h 预算与砍序） |
| 3 | `docs/design/current/项目2.0_PlanB3c_调参协议_v4.md` | 等 GPU 预算调参协议（软上限 116h） |
| 4 | `docs/design/current/项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` | Tier-2 Phase C（**未执行**）+ 五层架构/P0–P6 定义 |

- 历史版本（18 份，只读）：`docs/design/archive/`
- 早期方案（已 superseded）：`docs/roadmap/`（路线图 + 方案评估 v1–v3）

### 2.3 架构与治理

| 内容 | 路径 |
|---|---|
| **架构审查（现状/目录设计/迁移映射/风险）** | `docs/architecture/项目架构审查_v1.md` |
| **公开仓库整改依据/方案** | `reviews/architecture_audit_20261130-1503_three_projects.md`、`reviews/architecture_remediation_plan_20261130.md` |
| **整改执行记录（阶段 0+1+2）** | `reviews/architecture_remediation_execution_20261130-1745.md` |
| 设计冻结声明（权威/禁改/变更流程） | `docs/design/FROZEN.md` |
| Markdown 链接检查脚本 | `docs/architecture/check_links.py`（`python docs/architecture/check_links.py`） |
| 协作规则 / 写权限 / 审计放置规则 | `TEAM.md` |

### 2.4 审计与评估

| 内容 | 路径 |
|---|---|
| **总索引（根跨项目 + 两个项目级审计）** | `reviews/INDEX.md` |
| 根 `reviews/`（仅跨项目） | 架构审计、整改方案/执行记录、面试联合评估 2 份 |
| 项目 1 审计 | `projects/sft-peft-lab/reports/audits/` |
| 项目 2 审计 | `projects/project2-posttrain/reports/audits/`（33 份，含 P0 4 份） |

> 历史报告中的 `docs/…`/`reviews/…` 旧路径属历史证据，不修；旧→新对照见架构审查 §5 与 `reviews/INDEX.md`。

### 2.5 面试准备

| 内容 | 路径 |
|---|---|
| **面试防守与项目叙事（联合评估 v1；写于结果之前）** | `docs/interview/面试防守_联合评估_v1.md` |
| 原始两份审计视角报告 | `reviews/interview_defense_auditor_20261127-2255.md`（方法论）、`reviews/interview_defense_auditor2_20261127-2252.md`（外部/招聘） |
| 项目 1 讲稿素材 | `projects/sft-peft-lab/reports/report_v2.md`（§8 叙事/边界） |

> 注意：面试文档写于项目 2 出结果之前，**下一步应按实际结果更新为 v2**（PPO 失败/DPO 负结果/GRPO 混合结论）。

### 2.6 路线图与历史决策

| 内容 | 路径 |
|---|---|
| 路线图（含大量已 superseded 的 GRPO 内容，注意横幅） | `docs/roadmap/大模型后训练实习项目路线图.md` |
| 新数据双模型重启方案评估 v1–v3 | `docs/roadmap/方案评估_新数据双模型重启_v1.md`、`v2.md`、`v3.md` |
| 迁移存档（上一会话上下文/决策/待办） | `docs/notes/对话上下文.md` |
| 旧 DPO 设计（v0.3，已被 v0.5 取代） | `projects/archive/dpo-pref-align/README.md` |

---

## 3. 目录速查

```
大模型后训练实习/
├── README.md / TEAM.md / .gitignore
├── docs/
│   ├── 00_index.md（本页）
│   ├── architecture/       ← 架构审查 + 链接检查脚本
│   ├── design/{FROZEN.md,current/,archive/}
│   ├── roadmap/ interview/ project1/ notes/
├── projects/
│   ├── sft-peft-lab/       ← 项目 1（只读）
│   ├── project2-posttrain/ ← 项目 2（README/configs/src/scripts/tests/data/outputs/results/reports/artifacts）
│   └── archive/            ← 只读归档
└── reviews/                ← 仅跨项目审计 + INDEX.md
```

## 4. 常见任务：先看哪份

| 你要做什么 | 先读 |
|---|---|
| 讲/写项目 1 | `projects/sft-peft-lab/reports/report_v2.md` + 项目 1 README |
| 讲/写项目 2 | `projects/project2-posttrain/reports/FINAL_RESULTS_20261130.md` + 项目 2 README |
| 查某实验臂的数字 | `results/aggregated/FINAL_ALL_RESULTS.json` → 报告 → `results/aggregated/P1_P5_summary.md` |
| 查某轮审计结论 | `reviews/INDEX.md` → 对应项目 `reports/audits/` |
| 复现项目 2（本地 CPU 测试） | 项目 2 README「复现」段 + `requirements.txt`；`pytest tests -q` |
| 改设计/加实验 | 先读 `docs/design/FROZEN.md`：必须新版本 + 审计通过（当前无 GPU 计划） |
| 改目录/加文档 | 先读 `docs/architecture/项目架构审查_v1.md` §4 命名规范；改完跑链接检查 |

## 5. 路径与链接说明

- 入口/索引/冻结设计/项目 README 的链接**必须可解析**（由 `docs/architecture/check_links.py` 检查）。
- 历史审计报告（各项目 `reports/audits/`）与 `docs/design/archive/`、`docs/roadmap/`、`projects/archive/` 中的旧路径属历史链接债（保留原样），查旧→新用 `reviews/INDEX.md`。

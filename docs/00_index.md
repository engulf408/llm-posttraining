# 工作区入口 · 5 分钟导读（docs/00_index.md）

> 更新：2026-11-28（架构重排后）。
> **当前状态：项目暂停中**——设计已冻结（B3c v2 + 调参 v4 + v0.5.3 + Phase C v1.6），**不租卡、不跑 GPU**；项目 1 已完成、只读。
> 权威声明：`docs/design/FROZEN.md`。找东西前先看本页。

---

## 0. 这个仓库是什么

一位学生冲刺"大模型后训练（SFT / RLHF / RL）"实习的项目工作区，包含：
- **项目 1**（已完成）：Qwen3-0.6B 上 PEFT/SFT 消融（A0–A6 + B1–B3 + 双 seed + ppl + 主表/报告），两轮审计通过；
- **项目 2.0**（设计中、已冻结、未执行）：新公开数据主线 → SFT 重跑选优 → DPO/PPO/GRPO 三方法对比（0.6B/1.7B）+ Phase C（RLAIF，Tier-2）；
- 配套：路线图、方案评估、面试防守、审计报告（34 份）与架构治理文档。

**如果只读 3 个文件**：`README.md` → 本页 → `docs/design/FROZEN.md`。

---

## 1. 五分钟阅读路径

| 顺序 | 读什么 | 为什么 |
|---|---|---|
| 1 | `README.md` | 工作区状态、目录、约束（1 分钟） |
| 2 | 本页 | 找到你要的入口（1 分钟） |
| 3 | `docs/design/FROZEN.md` | 哪些文档是权威、哪些是历史、改动流程（2 分钟） |
| 4 | 按角色选：项目 1 → `projects/sft-peft-lab/README.md`；项目 2 → `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md`；面试 → `docs/interview/面试防守_联合评估_v1.md`（1 分钟定位） |

---

## 2. 按入口查找

### 2.1 项目 1（已完成、只读）

| 内容 | 路径 |
|---|---|
| 代码与说明（结果表/复现命令） | `projects/sft-peft-lab/README.md` |
| 结果报告 / 主表 / 汇总 | `projects/sft-peft-lab/reports/report_v2.md`、`projects/sft-peft-lab/results/main_table.md`、`projects/sft-peft-lab/results/summary.md` |
| 实验手册（设计/执行/坑/讲稿） | `docs/project1/项目1_PEFT_SFT消融_实验手册.md` |
| 评测口径说明 | `projects/sft-peft-lab/docs/评测指标与评测任务构建.md` |
| 两轮审计记录 | `reviews/audit_20261126-1937_project1_state.md`、`reviews/audit_20261126-2118_a4_rerun_round2.md` |

> 项目 1 路径**保持不变**（冻结），不要移动/改写；其数字对账以 `projects/sft-peft-lab/results/` 原始文件为准。

### 2.2 项目 2.0 主线（设计冻结、暂停、未执行）

**执行顺序（读设计时按此顺序）**：

| # | 文档 | 角色 |
|---|---|---|
| 1 | `docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md` | 数学主线基线：数据来源/license/revision、DATA_CARD、题级切分、统一口径表、评测标准 |
| 2 | `docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md` | **当前主实验方案**：RQ1/RQ1b/RQ2/RQ3/RQ4、A1–A6′、D/G/P/BC、D1、1.7B DPO/GRPO、100h 预算与砍序 |
| 3 | `docs/design/current/项目2.0_PlanB3c_调参协议_v4.md` | **等 GPU 预算调参**：每方法 2.5 GPU-h ±10%、G/H 调参集、150×k=2+CI、1.7B 迁移 pilot、软上限 116h |
| 4 | `docs/design/current/项目2.0_PhaseC_RLAIF与整体架构_v1.6.md` | **Tier-2**：Phase C（RLAIF/人类偏好/混合三种 pipeline 对照 + BC 归因）+ 五层架构/P0–P6/接口定义 |

- 代码骨架（当前只有骨架，**无实验代码/结果**）：`projects/project2-posttrain/README.md`
- 历史版本（18 份，只读）：`docs/design/archive/`
- 早期方案（已 superseded）：`docs/roadmap/方案评估_新数据双模型重启_v1.md`、`docs/roadmap/方案评估_新数据双模型重启_v2.md`、`docs/roadmap/方案评估_新数据双模型重启_v3.md`、`docs/roadmap/大模型后训练实习项目路线图.md`

### 2.3 架构与治理

| 内容 | 路径 |
|---|---|
| **架构审查 + 目录设计 + 迁移映射 + 风险回滚** | `docs/architecture/项目架构审查_v1.md` |
| 设计冻结声明（权威/禁改/变更流程） | `docs/design/FROZEN.md` |
| Markdown 链接检查脚本 | `docs/architecture/check_links.py`（`python docs/architecture/check_links.py`） |
| 协作规则 / 写权限 | `TEAM.md` |

### 2.4 审计与评估（reviews/）

| 内容 | 路径 |
|---|---|
| **审计索引**（按主题/时间/结论，46 文件） | `reviews/INDEX.md` |
| 项目 1 审计 | `reviews/audit_20261126-*.md` |
| 项目 2.0 设计评审（v0.1–v0.5.3） | `reviews/eval_20261127-21*.md` |
| Phase C 评审（v1–v1.6） | `reviews/eval_20261127-23*.md` |
| PlanB2/B3c/调参评审 | `reviews/eval_20261127-2350_*`、`reviews/eval_20261128-15*.md` |
| 面试联合评估原始报告 | `reviews/interview_defense_auditor*_*.md` |

> 历史报告中的 `docs/…` 路径是重排前旧路径（不可修改，属历史证据）；旧→新对照见架构审查 §5。

### 2.5 面试准备

| 内容 | 路径 |
|---|---|
| **面试防守与项目叙事（联合评估 v1，冻结）** | `docs/interview/面试防守_联合评估_v1.md` |
| 原始两份审计视角报告 | `reviews/interview_defense_auditor_20261127-2255.md`（方法论）、`reviews/interview_defense_auditor2_20261127-2252.md`（外部/招聘） |

### 2.6 路线图与历史决策

| 内容 | 路径 |
|---|---|
| 7 周路线图（含大量已 superseded 的 GRPO 内容，阅读注意横幅） | `docs/roadmap/大模型后训练实习项目路线图.md` |
| 新数据双模型重启方案评估 v1–v3 | `docs/roadmap/方案评估_新数据双模型重启_v1.md`、`v2.md`、`v3.md` |
| 迁移存档（上一会话上下文/决策/待办） | `docs/notes/对话上下文.md` |
| 旧 DPO 设计（v0.3，已被 v0.5 取代） | `projects/archive/dpo-pref-align/README.md` |

---

## 3. 目录速查

```
docs/00_index.md            ← 本页
docs/design/FROZEN.md       ← 冻结声明（权威/禁改/变更流程）
docs/design/current/        ← 4 份冻结权威设计
docs/design/archive/        ← 18 份历史版本（只读）
docs/architecture/          ← 架构审查 + 链接检查脚本
docs/roadmap/               ← 路线图 + 方案评估 v1–v3
docs/interview/             ← 面试防守 v1
docs/project1/              ← 项目 1 实验手册
docs/notes/                 ← 对话上下文（迁移存档）
projects/sft-peft-lab/      ← 项目 1 代码（已完成、只读）
projects/project2-posttrain/← 项目 2.0 骨架（暂无代码/结果）
projects/archive/           ← 旧项目归档（只读）
reviews/                    ← 34 份审计报告 + 12 辅助文件 + INDEX.md
README.md / TEAM.md         ← 工作区说明 / 协作规则
```

## 4. 常见任务：先看哪份

| 你要做什么 | 先读 |
|---|---|
| 继续项目 2.0 的 P0（数据/verifier/切分/冒烟） | FROZEN → v0.5.3 §2–§3 → B3c v2 §3–§4 → `projects/project2-posttrain/README.md` |
| 校核预算/调参方案 | 调参协议 v4 → B3c v2 §3–§4 |
| 准备面试/写简历 | 面试防守 v1 → 项目 1 `report_v2.md`/`main_table.md` |
| 查历史决策/为什么砍某个实验 | `reviews/INDEX.md` → 对应 `eval_*` 报告 → `docs/design/archive/` 对应版本 |
| 改设计/加实验 | **先读 FROZEN §3–§4**：必须新版本 + 审计通过（当前暂停，不跑 GPU） |
| 改目录/加文档 | 先读架构审查 §4 命名规范；新文档用新路径，历史文档不改 |

## 5. 路径与链接说明

- 本页与 `README.md`、`TEAM.md`、`docs/design/`、`reviews/INDEX.md`、各项目 README 的链接**必须可解析**（由 `docs/architecture/check_links.py` 检查）。
- `reviews/` 历史报告、`docs/design/archive/`、`docs/roadmap/`、`projects/archive/` 中的旧 `docs/…` 路径**保留历史原样**（链接债），查旧→新路径用 `docs/architecture/项目架构审查_v1.md` §5。

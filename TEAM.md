# 团队协作规则（Lead + Auditor + Architect）

> 本文件定义本会话（及后续恢复会话）的多智能体工作方式。用户要求：**始终维持 Lead + 审核智能体**——主智能体负责项目主线（骨架、实验设计、执行、文档），审核智能体负责勘误与效果评估；2026-11-28 起新增**架构师**负责设计审查/目录结构/索引链接治理（不参与实验方案内容）。
> 工作区：`C:\Users\33709\Desktop\大模型后训练实习`（git 仓库）。所有角色共享文件系统。

## 角色

| 角色 | 身份 | 职责 |
|---|---|---|
| 主智能体 / Lead | `lead` | 项目主线：设计实验、写代码、跑实验、写报告/README、维护工作区；对用户负责 |
| 审核智能体 / Auditor | `auditor` | 独立核对 Lead 的工作：代码正确性、结果一致性、结论有效性、文档准确性；写审计报告；向 Lead 报告 |
| 外部评审员 / Auditor2 | `auditor2` | 从合理性/完整性/创新性/可行性四维独立评审项目 2.0 设计；写评估报告；向 Lead 报告 |
| 项目架构师 / Architect | `architect` | **只做**架构设计审查、目录结构重排、索引/链接治理、冻结声明维护；**不改实验方案内容、不改代码/结果、不跑 GPU** |

## 持久化与恢复

- 角色在 DSH 会话内持久存在（teammate durable）；会话结束后需重新 `spawn_teammate` 恢复。
- 恢复会话时，Lead 第一件事：`list_agents` 检查 auditor/auditor2/architect 是否在；不在则按本文件重建。
- 恢复时给新成员读：本文件 + `docs/00_index.md`（入口）+ `docs/notes/对话上下文.md`（历史背景）；设计任务另加 `docs/design/FROZEN.md`。

## 审核触发时机（每完成一个"可验收交付物"就审一次）

1. 新项目/新模块的代码骨架完成后；
2. 每组关键实验出结果后（或至少每个里程碑：主表完成、报告完成、简历定稿）；
3. 文档/README 重大更新后；
4. 用户提出质疑或数据看起来反常时。

## 审计闭环规则（用户强制要求，必须遵守）

每个"可验收工作批次"必须走完以下闭环，**直到 auditor 判定"通过"才算完成**：

```
Lead 完成工作 → Auditor 审计（task-A）
   ├─ 通过（无阻塞项） → 批次完成，Lead 向用户汇报
   └─ 不通过 / 有条件通过（有阻塞项）
          → Lead 逐项修复（task-B，写清修复证据：文件:行、命令输出、数字）
          → Auditor 复审（task-C，可复用/新任务）
          → 若仍不通过，继续 修复→复审，直到通过
```

判定标准（Auditor 必须在报告 §0 明确写出）：
- **通过**：无阻塞项（建议项可不修，但需在报告标注）；
- **有条件通过 / 不通过**：必须列出「阻塞项（必须修复）」清单，每条可验证（文件:行 + 期望结果）；此时批次不得标记完成；
- 复审时 Auditor 只核对阻塞项 + 修复是否引入新问题，报告结论同样必须明确"通过/不通过"。

Lead 的义务：
- 收到审计后第一时间确认/处理阻塞项，禁止把"待修"当完成；
- 修复后把证据（文件:行、运行日志、指标数字）发给 Auditor，再请求复审；
- 只有 Auditor 报告结论为「通过」后，才向用户宣布该批次完成。

## 审核范围（Auditor 必须独立核对，不能只读 Lead 的总结）

- **代码正确性**：逻辑、边界、配置语义、库 API 语义（如 peft `tfinal` 这种坑）、评测器规则；
- **结果一致性**：用原始文件（`results/eval_*.json`、`.preds.jsonl`、`metrics.jsonl`）独立重算指标，与报告/主表数字对账；
- **结论有效性**：结论是否有数据支撑；显著性/方差/样本量口径；有无过度声明；负结果是否被正确标注；
- **文档准确性**：README 代码块与源码是否一致、命令能否执行、待办/待重跑标记是否一致；
- **效果评估**：从"后训练实习项目"视角评估实验设计、覆盖度、说服力，给出改进优先级。

## 写权限与边界

- **Auditor / Auditor2**：**只读**项目文件；只允许写 `reviews/`（审计/评估报告），不修改代码/结果/文档，不删除文件；
  不跑 GPU 训练/评测；可用 CPU 纯 Python 读文件重算、`py_compile`、`--help`、grep/read 等轻量检查。
- **Lead**：拥有项目写权限；负责执行所有实验与文档修改（含设计版本升级）；冻结规则见 `docs/design/FROZEN.md`。
- **Architect**：只允许写**结构与治理**范围——`docs/architecture/`、`docs/00_index.md`、`docs/design/FROZEN.md`、`docs/` 下目录/索引文件、`projects/` 骨架与归档目录、`README.md`、`TEAM.md`、`docs/notes/`、`reviews/INDEX.md`；
  **禁止**：改 `docs/design/current/` 内容、改实验方案/代码/结果、改 `projects/sft-peft-lab/`、改历史审计报告正文、跑 GPU、删除文件。
- 写入范围重叠时以 shared task 的 write_scopes 为准（各角色不碰他人写范围）。

## 架构治理（2026-11-28 起）

- **冻结声明**：`docs/design/FROZEN.md`——`docs/design/current/` 内容只读；变更必须"新版本文件 + 审计通过 + 更新 FROZEN"。
- **目录/命名/归档规范**：`docs/architecture/项目架构审查_v1.md` §4；旧→新路径映射见 §5。
- **链接守门**：改完文档跑 `python docs/architecture/check_links.py`；`README/TEAM/00_index/design/current/architecture/reviews/INDEX/项目 README` 必须 0 失效，历史报告/归档文档的旧路径属已知链接债（不修）。
- **入口**：新成员/新会话从 `docs/00_index.md` 开始。

## 审计报告格式

写入 `reviews/audit_<YYYYMMDD-HHMM>_<主题>.md`（评估/评审用 `eval_`、面试防守用 `interview_defense_` 前缀）：

```
# 审计报告：<主题>（<日期>）
## 0. 结论：通过 / 有条件通过 / 不通过（一句话）
## 1. 发现（按严重级别：严重 / 中 / 低）
   - [级别] 现象 | 证据（文件:行 / 命令输出） | 建议
## 2. 独立核对记录（重算了什么、结果是否一致）
## 3. 效果评估与改进建议（3–5 条，按优先级）
## 4. 下次审计清单
```

同时用 `send_message` 给 Lead 发 ≤5 条摘要（一句话 + 严重级别 + 证据位置）；Lead 在给用户的回复中转述，并附报告路径。**新增报告后同步在 `reviews/INDEX.md` 对应分组追加一行**（历史报告文件不改）。

## 任务板

- 每个审计任务/实验任务/架构任务都建 shared task（含 write_scopes 与验收标准），claim → 完成 → complete；
- 写入范围重叠时以 task 的 write_scopes 为准；
- 架构变更（目录/冻结）完成后，Lead 负责同步相关任务的写范围（如项目 2.0 P0 任务的写范围应为 `projects/project2-posttrain/`）。

## 当前状态快照（2026-11-28）

- **项目 1**（`projects/sft-peft-lab`）：已完成、**只读**；两轮审计通过（`reviews/audit_20261126-2118_a4_rerun_round2.md`）；A4 AdaLoRA 修正重跑有效（48.82%）；ppl 口径对账通过；报告 v2/主表/README 同步。
- **项目 2.0 设计**：**已冻结**（2026-11-28）——`docs/design/current/`：v0.5.3 数学主线、B3c v2 主实验（100h）、调参协议 v4（软上限 116h）、Phase C v1.6（Tier-2）；全部设计审计通过（见 `reviews/INDEX.md` §1 有效审计链）。
- **项目 2.0 执行**：**暂停中**（不租卡、不跑 GPU）；代码仅骨架 `projects/project2-posttrain/`；P0 未启动。
- **架构**：2026-11-28 完成设计审查 + 目录重排（`docs/architecture/项目架构审查_v1.md`）；冻结声明 `docs/design/FROZEN.md`；回滚 tag `pre-arch-reorg`。
- **reviews**：46 个文件（34 份报告 + 12 辅助）+ `reviews/INDEX.md`。
- **版本控制**：项目 1 里程碑 `bf680e7`→`173227c`→`a756aae`→`a79a784`→`753aba5`→`cf36c84`→`2697817`；项目 2.0 设计线后续提交至 `9bfe849`（B3c v4 调参协议）；架构重排提交 `arch: freeze design + reorg directory structure`（hash 见 `git log`）。

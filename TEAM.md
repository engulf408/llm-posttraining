# 团队协作规则（Lead + Auditor + Architect + Doc Maintainer）

> 本文件定义本会话（及后续恢复会话）的多智能体工作方式。用户要求：**始终维持 Lead + 审核智能体**——主智能体负责项目主线，审核智能体负责独立核对；架构师负责结构/索引/链接治理。
> 工作区：**本仓库根目录**（公开仓库 `engulf408/llm-posttraining`，git 仓库，**按公开作品集维护**；本地目录名可能不同，以实际挂载路径为准）。所有角色共享文件系统。
> 2026-11-30 起：**项目 1 / 项目 2 成项分开**，根目录只放共享内容；审计报告按「跨项目 vs 项目级」分开放置（见下）。

## 角色

| 角色 | 身份 | 职责 |
|---|---|---|
| 主智能体 / Lead | `lead` | 项目主线：设计实验、写代码、跑实验、写报告/README、维护工作区；对用户负责 |
| 审核智能体 / Auditor | `auditor` | 独立核对 Lead 的工作：代码正确性、结果一致性、结论有效性、文档准确性；写审计报告；向 Lead 报告 |
| 外部评审员 / Auditor2 | `auditor2` | 从合理性/完整性/创新性/可行性四维独立评审设计；写评估报告；向 Lead 报告 |
| 项目架构师 / Architect | `architect` | **只做**架构/目录/索引/链接治理、设计审查、整改执行；**不改实验方案内容、不改代码逻辑、不跑 GPU** |
| 过程文档维护员 / Doc Maintainer | `doc-maintainer` | 随版本维护 README、CURRENT_STATUS、reports/reviews INDEX；S 级证据保留；旧文档归档；冗余清理候选；跑 check_links；**不改代码/数据、不跑 GPU、不启动 full** |

## 持久化与恢复

- 角色在 DSH 会话内持久存在（teammate durable）；会话结束后需重新 `spawn_teammate` 恢复。
- 恢复会话时，Lead 第一件事：`list_agents` 检查 auditor/auditor2/architect/auditor3/doc-maintainer 是否在；不在则按本文件重建。

## 审核触发时机（每完成一个"可验收交付物"就审一次）

1. 新项目/新模块的代码骨架完成后；
2. 每组关键实验出结果后（或至少每个里程碑：主表完成、报告完成、报告定稿）；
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

- **代码正确性**：逻辑、边界、配置语义、库 API 语义、评测器规则；
- **结果一致性**：用原始文件（`projects/<proj>/results/` 的 json/preds/metrics）独立重算指标，与报告/主表数字对账；
- **结论有效性**：结论是否有数据支撑；显著性/方差/样本量口径；有无过度声明；负结果是否被正确标注；
- **文档准确性**：README 代码块与源码是否一致、命令能否执行、待办/待重跑标记是否一致；
- **效果评估**：从"后训练项目"视角评估实验设计、覆盖度、说服力，给出改进优先级。

## 写权限与边界

- **Auditor / Auditor2**：**只读**项目代码/数据/结果；只允许写审计报告（位置见下），不改代码/结果/文档正文，不删除文件；不跑 GPU。
- **Lead**：拥有项目写权限；负责执行所有实验与文档修改（含设计版本升级）；提交 git。
- **Architect**：只允许写结构与治理范围——`README.md`、`TEAM.md`、`.gitignore`、`docs/`（非冻结内容）、`projects/` 的目录骨架/索引/README、各项目 `projects/<proj>/archive/audits/` 的索引与迁移、`reviews/INDEX.md`、迁移/整改执行记录；
  **禁止**：改 `docs/design/current/` 内容、改实验结论/代码逻辑、改 `projects/sft-peft-lab/` 代码与数据、改历史审计报告正文、跑 GPU、删除数据。
- 写入范围重叠时以 shared task 的 write_scopes 为准（各角色不碰他人写范围）。

## 审计报告放置规则（2026-11-30 起）

| 类型 | 放置位置 | 索引 |
|---|---|---|
| **项目 1 级**（项目 1 代码/结果/文档审计） | `projects/sft-peft-lab/archive/audits/` | 根 `reviews/INDEX.md` §3 链接 |
| **项目 2 级**（设计评审、P0、结果审计） | `projects/project2-posttrain/archive/audits/` | 根 `reviews/INDEX.md` §4 + `projects/project2-posttrain/reports/INDEX.md` |

- **不改历史报告正文**（迁移只做 `git mv`）；新增报告后更新 `reviews/INDEX.md`（或项目 reports/INDEX）。
- 历史报告中的旧 `docs/…`、`reviews/…` 路径是历史证据，不修；旧→新映射见 `docs/architecture/项目架构审查_v1.md` §5 与 `reviews/INDEX.md`。

## 审计报告格式

```
# 审计报告：<主题>（<日期>）
## 0. 结论：通过 / 有条件通过 / 不通过（一句话）
## 1. 发现（按严重级别：严重 / 中 / 低）
   - [级别] 现象 | 证据（文件:行 / 命令输出） | 建议
## 2. 独立核对记录（重算了什么、结果是否一致）
## 3. 效果评估与改进建议（3–5 条，按优先级）
## 4. 下次审计清单
```

同时用 `send_message` 给 Lead 发 ≤5 条摘要（一句话 + 严重级别 + 证据位置）；Lead 在给用户的回复中转述，并附报告路径。

## 公开仓库纪律（2026-11-30 起）

- 凭据/私钥/`.env`/`credentials*.json`/`.ssh` 一律不入库；`.gitignore` 已覆盖。
- 服务器原始大件（adapter、原始 preds/大 JSON）不入库；仅提交 `projects/project2-posttrain/results/aggregated/` 的关键 JSON + 汇总 + `projects/project2-posttrain/artifacts/MANIFEST.md`。
- IDE/运行配置（如 .idea/、.run/）、项目产物与数据目录（outputs/、data/raw、data/processed、artifacts/server/）均忽略，见各 `.gitignore`。
- 当前文件中的服务器 IP/账号已脱敏；**历史 commit 不改写**（已知限制）。
- 提交前检查：`git status` 无非预期未跟踪大件、`grep` 无凭据、`python docs/architecture/check_links.py` 通过、项目 2 `pytest tests -q` 通过（本地 CPU）。

## 任务板

- 每个审计/实验/架构任务都建 shared task（含 write_scopes 与验收标准），claim → 完成 → complete；
- 写入范围重叠时以 task 的 write_scopes 为准。

## 当前状态快照（2026-12-03）

- **项目 1**（`projects/sft-peft-lab`）：已完成、只读；两轮审计通过（现位于 `projects/sft-peft-lab/archive/audits/`）；报告 `projects/sft-peft-lab/reports/report_v2.md`。
- **项目 2.0 设计**：current 以 `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md` 为准，见 `docs/design/FROZEN.md`；历史审计在 `projects/project2-posttrain/archive/audits/`。
- **项目 2.0 执行**：SFT 多 seed 完成；RL v2.3.7 gate 重跑中；**full 未启动**；当前状态见 `projects/project2-posttrain/reports/CURRENT_STATUS.md`；旧批次结果在 `projects/project2-posttrain/reports/archive/`。
- **架构**：2026-11-30 执行整改阶段 0+1+2（公开仓库/项目分项）；执行记录 `reviews/archive/architecture_remediation_execution_20261130-1745.md`；依据 `reviews/archive/architecture_audit_20261130-1503_three_projects.md`。
- **架构（后续）**：stage3 `configs/{local,server}` 物理分离（commit `c6fe086`，scripts/configs 路径已同步）；privacy 脱敏（commit `0e64ffd`：删除历史文档/个人笔记两类文档，全树去目的性措辞）。


## 文档维护规则（doc-maintainer）

1. 每个版本变更后，更新：`README.md`、`docs/00_index.md`、`projects/project2-posttrain/reports/CURRENT_STATUS.md`、`projects/project2-posttrain/reports/INDEX.md`、`reviews/INDEX.md`。
2. S 级证据绝不删除：PREREG、FROZEN、current 方案、gate/evidence、DATA_CARD/manifests、最终审计。
3. 旧版本只归档，不删除；中间过程评审放 `reviews/archive/`，最终审计放 `reviews/final/`。
4. 每次整理后跑 `python docs/architecture/check_links.py`，必须 PASS。
5. 文档状态必须与真实实验状态一致；full 未启动就不得写“实验完成”。


## 持续角色任务（2026-12-03）

审核团队与文档维护员均改为**持续角色任务**，不再一次性完成：

| 成员 | task | 持续职责 | 完成条件 |
|---|---|---|---|
| auditor | `task-75` | 每版本独立技术审计 | 项目最终 sign-off 才 complete |
| auditor2 | `task-76` | 每版本设计/统计/公平性评审 | 项目最终 sign-off 才 complete |
| architect | `task-77` | 每版本工件/路径/版本链审计 | 项目最终 sign-off 才 complete |
| auditor3 | `task-78` | 每重大版本/gate/full 二次确认 | 项目最终 sign-off 才 complete |
| doc-maintainer | `task-74` | 随版本维护文档/索引/归档 | 持续角色，不 complete |

规则：

1. 每次版本变更/Lab 结果更新，Lead 给对应角色发维护/审计请求；
2. 角色只读、不跑 GPU、不改实验逻辑；
3. 每个 milestone 写 `reviews/final/` 报告；
4. 只有项目最终 sign-off 后，审核角色任务才 complete；
5. doc-maintainer 继续维护索引/状态/归档。

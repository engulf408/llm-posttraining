# 审计与评估报告索引（reviews/INDEX.md）

> 2026-11-30 整改后结构：**根 `reviews/` 只放跨项目**（架构/整改/联合面试评估）；**项目级审计**移入各项目 `projects/<proj>/reports/audits/`（`git mv` 迁移，**报告正文未改**）。
> 共 **56 个文件** = **42 份 Markdown（40 报告 + 本索引 + 本次整改执行记录）** + **14 个辅助脚本/输出**。
> 结论口径：按 `TEAM.md` 审计闭环规则——「通过 = 无阻塞项；有条件通过/不通过 = 列出可验证阻塞项」。
> ⚠️ 历史报告正文中的旧 `docs/…`、`reviews/…` 路径是**历史证据，不修改**；位置迁移见 §5。

---

## 1. 当前有效审计链（谁把哪版设计/实验审过了）

| 对象 | 通过链（文件位置见 §2–§4） |
|---|---|
| 项目 1（PEFT/SFT 消融） | `audit_20261126-1937`（有条件）→ `audit_20261126-2114`（有条件）→ **`audit_20261126-2118`（通过）** |
| 项目 2.0 数学主线 | v0.1–v0.5.2 多轮 → **`eval_20261127-2157_project2_0_design_v53.md`（v0.5.3 通过）** |
| Phase C + 整体架构 | v1–v1.5 多轮 → **`eval_20261127-2335_phaseC_architecture_v16.md`（v1.6 通过）** |
| Plan B2 | **`eval_20261127-2350_planB2_dual_1.7b_dpo.md`（通过）** |
| Plan B3c 主实验 | v1 不通过 → **`eval_20261128-1543_planB3c_logic_100h_v2.md`（v2 通过）** |
| B3c 调参协议 | v3 不通过 → **`eval_20261128-1556_planB3c_tuning_v4.md`（v4 通过）** |
| **项目 2.0 P0（数据/verifier/RL 实现）** | `audit_20261128-1745` → `-1752`（round2）→ `-1756`（round3）→ **`audit_20261128-1808`（final 通过）** |
| 面试防守（跨项目） | `interview_defense_auditor_20261127-2255.md` + `interview_defense_auditor2_20261127-2252.md` → 汇总 `docs/interview/面试防守_联合评估_v1.md` |
| 架构/治理（跨项目） | `architecture_audit_20261130-1503_three_projects.md` → `architecture_remediation_plan_20261130.md` → **`architecture_remediation_execution_20261130-1745.md`（本轮执行记录）** |

> 冻结版本清单见 `docs/design/FROZEN.md`；项目 2 结果见 `projects/project2-posttrain/reports/FINAL_RESULTS_20261130.md`。

---

## 2. 根 `reviews/`：跨项目（4 份报告 + 执行记录）

| 文件 | 类型 | 说明 |
|---|---|---|
| [architecture_audit_20261130-1503_three_projects.md](architecture_audit_20261130-1503_three_projects.md) | 架构审计 | 三项目目录结构只读审计（P0×3/P1×8/P2×10；服务器 IP 已脱敏） |
| [architecture_remediation_plan_20261130.md](architecture_remediation_plan_20261130.md) | 整改方案 | 阶段 0–3 方案（用户确认执行 0+1+2） |
| [architecture_remediation_execution_20261130-1745.md](architecture_remediation_execution_20261130-1745.md) | 执行记录 | 本轮整改执行清单/验证结果（P0/P1 闭环情况、未做项） |
| [interview_defense_auditor_20261127-2255.md](interview_defense_auditor_20261127-2255.md) | 面试评估 | 方法论/证据链视角（跨项目） |
| [interview_defense_auditor2_20261127-2252.md](interview_defense_auditor2_20261127-2252.md) | 面试评估 | 外部/招聘视角（跨项目） |

---

## 3. 项目 1 审计（`projects/sft-peft-lab/reports/audits/`，3 报告 + 10 辅助）

| 报告 | 审计对象 | 结论 |
|---|---|---|
| [audit_20261126-1937_project1_state.md](../projects/sft-peft-lab/reports/audits/audit_20261126-1937_project1_state.md) | 项目 1 现状 + A4 AdaLoRA 修复正确性 | **有条件通过**：评测数字逐条对账一致；A4 新结果未出、ppl 口径/统计/文档 5 处不一致 |
| [audit_20261126-2114_a4_rerun.md](../projects/sft-peft-lab/reports/audits/audit_20261126-2114_a4_rerun.md) | A4 修正后结果 + ppl 口径 + 文档同步（第二轮） | **有条件通过**：A4 数据四路验证成立；文档/统计口径仍有阻塞项 |
| [audit_20261126-2118_a4_rerun_round2.md](../projects/sft-peft-lab/reports/audits/audit_20261126-2118_a4_rerun_round2.md) | `a756aae` 整改核对（第二轮·复审） | **通过（无阻塞项）**：P1–P10 全部核实修复 → 项目 1 闭环定稿 |

辅助（同目录，10 个）：`_recompute.py`、`_recompute_out.txt`、`_recompute2.py`、`_recompute2_out.txt`、`_recompute3.py`、`_recompute3_out.txt`、`_recompute4.py`、`_recompute4_out.txt`、`_grep_out.txt`、`_grep_round2.txt`（项目 1 eval/ppl 独立重算与旧串扫描）。

---

## 4. 项目 2 审计（`projects/project2-posttrain/reports/audits/`，33 报告 + 4 辅助）

### 4.1 设计评审（24 份）

| 组 | 报告（相对 `projects/project2-posttrain/reports/audits/`） | 结论摘要 |
|---|---|---|
| 旧 DPO 设计 | `audit_20261126-2130_project2_dpo_design.md`、`-2134_..._round2.md`、`-2136_..._round3.md` | v0.1 不通过（11 阻塞）→ v0.2 不通过（3）→ **v0.3 通过**（已被 v0.5 取代） |
| 项目 2.0 新数据主线 | `eval_20261127-2102/2105/2110/2107_*.md`、`eval_20261127-2122_project2_0_design_external_review.md`、`eval_20261127-2148/2152/2155/2157_*.md` | v0.1–v0.5.2 多轮不通过 → **v0.5.3 通过**（数学主线冻结） |
| Phase C + 整体架构 | `eval_20261127-2315/2318/2320/2322/2323_*.md`、`eval_20261127-2335_phaseC_architecture_v15.md`、`eval_20261127-2335_phaseC_architecture_v16.md` | v1–v1.5 多轮不通过 → **v1.4/v1.6 通过**（Tier-2，未执行） |
| Plan B2 / B3c / 调参 | `eval_20261127-2350_planB2_dual_1.7b_dpo.md`、`eval_20261128-1541_planB3c_logic_100h.md`、`eval_20261128-1543_planB3c_logic_100h_v2.md`、`eval_20261128-1554_planB3c_tuning_v3.md`、`eval_20261128-1556_planB3c_tuning_v4.md` | B2 通过；B3c v1 不通过→v2 通过；调参 v3 不通过→**v4 通过** |
| 重启方案评估 | `eval_20261126-2215/2222/2225_restart_plan_*.md` | v1 有条件值得做 → v2 不通过 → **v3 通过** |
| RLHF 对比设计（历史） | `eval_20261126-2227_rlhf_dpo_vs_grpo_design.md`、`eval_20261126-2230_rlhf_dpo_vs_grpo_design_round2.md` | v0.1 不通过 → **v0.2 通过** |

### 4.2 P0 执行审计（4 份，闭环通过）

`audit_20261128-1745_project2_p0.md`（点 1）→ `audit_20261128-1752_project2_p0_round2.md`（B1–B6）→ `audit_20261128-1756_project2_p0_round3.md`（B7/B8，通过）→ `audit_20261128-1808_project2_p0_final.md`（LiveMathBench + 1.7B 前向，最终点验）。
辅助（同目录，4 个）：`_p0_audit_verify.py`、`_p0_audit_verify_out.json`（P0 独立复算）、`_eval_restart_budget.py`、`_eval_restart_budget_out.txt`（重启方案预算复算）。

> 项目 2 全部审计的详细映射见 `projects/project2-posttrain/reports/INDEX.md` §3。

---

## 5. 位置迁移说明（2026-11-30，阶段 2）

- 使用 `git mv` 迁移 **50 个文件**（内容零改动）：项目 1 → `projects/sft-peft-lab/reports/audits/`（13 个）；项目 2 → `projects/project2-posttrain/reports/audits/`（37 个）。
- 旧路径（平铺）例如 `reviews/audit_20261126-2118_a4_rerun_round2.md` 现为 `projects/sft-peft-lab/reports/audits/audit_20261126-2118_a4_rerun_round2.md`；`reviews/eval_20261127-2157_...v53.md` 现为 `projects/project2-posttrain/reports/audits/...`。
- 历史报告**正文**里引用的 `reviews/xxx.md` / `docs/xxx.md` 旧路径保留原样（历史证据，不改）；查旧→新用本索引 + `docs/architecture/项目架构审查_v1.md` §5。
- 根 `reviews/` 不再新增项目级报告；新增审计按 `TEAM.md`「审计报告放置规则」处理。

---

## 6. 维护规则

1. **新增跨项目报告**（架构/工作区/联合评估）写根 `reviews/`，在本索引 §2 追加一行；
2. **新增项目级报告**写对应 `projects/<proj>/reports/audits/`，在项目 `projects/project2-posttrain/reports/INDEX.md`（或对应项目 reports/INDEX）与本索引 §3/§4 追加；
3. 命名保持：`audit_` / `eval_` / `interview_defense_` + `YYYYMMDD-HHMM` + 主题；辅助脚本 `_` 前缀跟随报告放置；
4. **不改历史报告正文**（迁移只做 `git mv`）；本索引链接随迁移更新；
5. 结论检索：先看 §1，再看对应分组；"不通过"报告用于追溯修订历史，不代表当前状态。

# 审计与评估报告索引

> 最后更新：2026-12-03。  
> 结构：`final/` 只放最终有效审计；`archive/` 放过程轮次/历史审计；`gate_fail_20261203/` 放 gate 首次 FAIL 原始工件（证据，禁止删）。  
> 历史报告正文不修改；路径迁移后以本索引为准。  
> 文档维护记录：[`final/doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md)（非审计，按版本更新）。

## 1. 当前最终审计（`reviews/final/`）

| 文件 | 作用 |
|---|---|
| [`audit_20261203-1840_dapo_mechanisms.md`](final/audit_20261203-1840_dapo_mechanisms.md) | DAPO 四机制实现审计 |
| [`joint_review_20261203-1835_dpo_ppo_grpo_design.md`](final/joint_review_20261203-1835_dpo_ppo_grpo_design.md) | DPO/PPO/GRPO 设计审计 |
| [`architecture_audit_20261203-1855_v236_final_preflight.md`](final/architecture_audit_20261203-1855_v236_final_preflight.md) | Full Preflight 工件审计（v2.3.6 技术侧通过） |
| [`final_crosscheck_20261203-1845_v236_v237_auditor3.md`](final/final_crosscheck_20261203-1845_v236_v237_auditor3.md) | auditor3 最终交叉确认：**v2.3.6/v2.3.7 均不放行 full** |
| [`hr_interview_score_20261203-2030.md`](final/hr_interview_score_20261203-2030.md) | 面试官百分制评分（72/100） |
| [`doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md) | 过程文档维护记录（doc-maintainer） |

## 2. 当前结论摘要

```text
DAPO 四机制：实现通过（不得写“四机制均有效”）
DPO/PPO/GRPO：单方法设计基本合理；DPO B_band P0 已修
Full Preflight：技术侧 READY（v2.3.6）
Full 放行：未放行——v2.3.6/v2.3.7 gate PASS 证据链与 full 配置不一致，待 v2.3.7 gate 重跑
Gate：v2.3.7 重跑中
Full：未启动
面试评分：72/100
```

## 3. 过程/历史审计（`reviews/archive/`）

包含（49 份过程评审 + `README.md`）：

```text
v2.3 secondary round1–6
v2.3.6 preflight 复审/会签（过程轮次）
gate entry 多轮确认
旧架构/整改审计
旧实验计划审计
```

这些是历史证据，不再作为当前结论入口。

## 4. 项目级审计

- 项目 1：`projects/sft-peft-lab/archive/audits/`（3 份）
- 项目 2：`projects/project2-posttrain/archive/audits/`（33 份 `.md` 审计 + 4 份辅助脚本/输出）

## 5. gate 首次 FAIL 原始证据（S 级，禁止删除）

```text
reviews/gate_fail_20261203/
```

含 `gate_decision.json`（decision=FAIL）、`gate_summary.json`、`versions.json`、四方法 `train_record.json`；`run_rl_gate.log`（46KB）**本地存在但因 `*.log` 忽略规则未入库**（待 Lead 决定是否 force-add，见维护报告）。根因与修订见 `projects/project2-posttrain/reports/archive/GATE_CRITERIA_AMENDMENT_20261203.md`。当前 gate 工件（`reports/gate/`）为 v2.3.6 旧 PASS，已作废待重跑替换。

## 6. 维护规则

1. 新最终审计写 `reviews/final/`；
2. 过程轮次写 `reviews/archive/`；
3. 不删除历史审计正文；
4. 本索引只列当前有效入口；
5. 每次版本变更由 doc-maintainer 同步本索引、`README.md`、`docs/00_index.md`、项目 2 `projects/project2-posttrain/reports/CURRENT_STATUS.md` 与 `projects/project2-posttrain/reports/INDEX.md`，并跑 `python docs/architecture/check_links.py`。

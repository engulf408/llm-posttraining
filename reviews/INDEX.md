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
| [`architecture_audit_20261203-1855_v236_final_preflight.md`](final/architecture_audit_20261203-1855_v236_final_preflight.md) | Full Preflight 工件审计（v2.3.6 技术侧通过；历史时点） |
| [`final_crosscheck_20261203-1845_v236_v237_auditor3.md`](final/final_crosscheck_20261203-1845_v236_v237_auditor3.md) | auditor3 交叉确认：v2.3.6/v2.3.7 均不放行 full（历史时点） |
| [`hr_interview_score_20261203-2030.md`](final/hr_interview_score_20261203-2030.md) | 面试官百分制评分（72/100） |
| [`architecture_baseline_v237_20261203-2049.md`](final/architecture_baseline_v237_20261203-2049.md) | architect v2.3.7 基线：canonical gate 清空/旧 PASS 归档、工件链 P0 清单 |
| [`audit_20261203-2050_v237_baseline.md`](final/audit_20261203-2050_v237_baseline.md) | auditor v2.3.7 基线：gate/full 放行 P0（stale PASS、provenance） |
| [`audit_20261203-2105_v237_contract_p0.md`](final/audit_20261203-2105_v237_contract_p0.md) | gate→full contract P0（GATE_TAG/COMMIT 默认；afef893 已修） |
| [`final_crosscheck_20261203-2052_v237_baseline_auditor3.md`](final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md) | auditor3 基线接管/即时 P0：stale PASS P0 已关闭、剩余 P0=gate 回传+sign-off（**工作区 20:50 更新版为准；304773c 提交旧版仅历史快照，待 Lead 提交**） |
| [`doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md) | 过程文档维护记录（doc-maintainer） |

## 2. 当前结论摘要

```text
SFT/RL 状态：SFT 多 seed 完成；v2.3.7 gate 重跑中（PASS 工件待回传）；full 未启动、未放行
DAPO 四机制：实现通过（不得写“四机制均有效”）
DPO/PPO/GRPO/DAPO 设计：基本合理；DPO B_band P0 已修（v2.3.7 gate 同步 band pairs）
旧 v2.3.6 gate PASS：已归档 reports/archive/gate_v236/（作废）；canonical reports/gate/ 已清空
放行门禁：scripts/check_gate_contract.py（tag/commit/pairs/B_band sha）——旧 PASS 必 FAIL，stale PASS P0 关闭
剩余 P0：v2.3.7 gate 重跑 PASS 工件回传核验；final sign-off / 用户 full 授权（外部）
预算：61–79（不含 gate）/ 65–85（含 gate）GPU h；current v2.3 §12 旧表 86–114→69–91 标历史、不引用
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

含 `gate_decision.json`（decision=FAIL）、`gate_summary.json`、`versions.json`、四方法 `train_record.json`；`run_rl_gate.log`（46KB）**本地存在但因 `*.log` 忽略规则未入库**（待 Lead 决定是否 force-add，见维护报告）。根因与修订见 `projects/project2-posttrain/reports/archive/GATE_CRITERIA_AMENDMENT_20261203.md`。**当前 gate 状态**：canonical `projects/project2-posttrain/reports/gate/` 已清空；v2.3.6 旧 PASS 归档 `projects/project2-posttrain/reports/archive/gate_v236/`（作废、只读）；**v2.3.7 gate PASS 工件待回传**。

## 6. 维护规则

1. 新最终审计写 `reviews/final/`；
2. 过程轮次写 `reviews/archive/`；
3. 不删除历史审计正文；
4. 本索引只列当前有效入口；
5. 每次版本变更由 doc-maintainer 同步本索引、`README.md`、`docs/00_index.md`、项目 2 `projects/project2-posttrain/reports/CURRENT_STATUS.md` 与 `projects/project2-posttrain/reports/INDEX.md`，并跑 `python docs/architecture/check_links.py`。

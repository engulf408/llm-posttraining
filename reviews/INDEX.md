# 审计与评估报告索引

> 最后更新：2026-12-03（22:40 维护）。  
> 结构：`final/` 只放最终有效审计/会签与持续角色基线；`archive/` 放过程轮次/历史审计；`gate_fail_20261203/` 与 `gate_v237_fail_20261203/` 放 gate FAIL 原始工件（S 级证据，禁止删）。  
> 历史报告正文不修改；路径迁移后以本索引为准。  
> 文档维护记录：[`final/doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md)（非审计，按版本更新）。

## 1. 当前最终审计（`reviews/final/`）

### 1.1 v2.3.8 EOS 修订 / gate 重跑（2026-12-03 22:30–22:50）

| 文件 | 作用/结论 |
|---|---|
| [`ppo_eos_diagnosis_20261203.md`](final/ppo_eos_diagnosis_20261203.md) | PPO EOS=0 诊断：last-step 4 条 rollout 噪声；不是 PPO 未学/EOS 配置错误 |
| [`ppo_eos_diagnosis_countersign_20261203.md`](final/ppo_eos_diagnosis_countersign_20261203.md) | auditor2 会签：有条件通过（统计方向正确；要求聚合实测后再重跑） |
| [`audit_20261203-2235_ppo_eos_review.md`](final/audit_20261203-2235_ppo_eos_review.md) | auditor 审计：有条件通过（须先冻结+归档 FAIL 再重跑） |
| [`architecture_eos_gate_amendment_20261203-2236.md`](final/architecture_eos_gate_amendment_20261203-2236.md) | architect 会签：有条件通过（判据一致性/版本链 P0） |
| [`audit_20261203-2238_ppo_eos_amendment_auditor3.md`](final/audit_20261203-2238_ppo_eos_amendment_auditor3.md) | auditor3 独立复核：有条件通过（原 P0 关闭过程） |
| [`eos_v238_countersign_20261203.md`](final/eos_v238_countersign_20261203.md) | auditor2 v2.3.8 修订会签：**通过** |
| [`audit_20261203-2245_v238_eos_signoff.md`](final/audit_20261203-2245_v238_eos_signoff.md) | auditor v2.3.8 最终会签：**通过**（可 tag 后只重跑一次完整四方法 gate） |
| [`architecture_v238_eos_chain_countersign_20261203-2249.md`](final/architecture_v238_eos_chain_countersign_20261203-2249.md) | architect 工件/版本链会签：有条件通过（tag/VERSIONS/contract 切换项） |
| [`audit_20261203-2240_v238_eos_final_auditor3.md`](final/audit_20261203-2240_v238_eos_final_auditor3.md) | auditor3 最终二次确认（快照 db5f56f）：有条件通过 |
| [`audit_20261203-2242_v238_eos_addendum_auditor3.md`](final/audit_20261203-2242_v238_eos_addendum_auditor3.md) | auditor3 收尾更新（tag `rl-v23.8`=42a69dc、gate source commit=7bfe04f）：**通过（附 P1）**；gate v2.3.8 已启动 |

### 1.2 之前的最终审计 / 持续角色基线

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
| [`final_crosscheck_20261203-2052_v237_baseline_auditor3.md`](final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md) | auditor3 基线接管/即时 P0（stale PASS P0 已关闭） |
| [`doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md) | 过程文档维护记录（doc-maintainer） |

## 2. 当前结论摘要

```text
SFT/RL 状态：SFT 多 seed 完成；v2.3.8 gate 重跑中（PASS 工件待回传）；full 未启动、未放行
v2.3.7 gate：FAIL（唯一失败 ppo:eos>0.05，last-step 4 rollout 噪声）；原始工件归档 reviews/gate_v237_fail_20261203/
v2.3.8 EOS 修订：GRPO/PPO/DAPO 统一 last20 加权（K=20、阈值 0.05 不降），last-step/trunc 仅诊断；auditor/auditor3/architect 会签通过（P1 项待 gate 后补）
版本映射：release tag rl-v23.8 = 42a69dc；gate source commit = 7bfe04f（contract 校验用后者）
checks：v2.3.8 预期 46（旧 40 + 三方法 2 项诊断各 3）；PASS 后以 gate_decision 实际为准
放行门禁：scripts/check_gate_contract.py（tag/commit/pairs/B_band sha）——旧 PASS 必 FAIL
旧 PASS/FAIL 归档：v2.3.6 PASS→reports/archive/gate_v236/；v2.3.7 FAIL→reviews/gate_v237_fail_20261203/（均不删）
剩余 P0：v2.3.8 gate 重跑 PASS 工件回传核验；final sign-off / 用户 full 授权（外部）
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

## 5. gate FAIL 原始证据（S 级，禁止删除）

```text
reviews/gate_fail_20261203/          # v2.3.5 修订前首次 FAIL
reviews/gate_v237_fail_20261203/     # v2.3.7 FAIL（唯一失败 ppo:eos>0.05）
```

- `gate_v237_fail_20261203/` 含 `gate_decision.json`（FAIL，40 checks）、`gate_summary.json`、`versions.json`（commit 9d1bec6/tag rl-v23.7、band pairs sha 0866…）、四方法 `train_record.json`、PPO `train_log.jsonl`、`run_rl_gate_v237.log`（已 force-add 入库）；根因/修订见 `projects/project2-posttrain/reports/GATE_CRITERIA_AMENDMENT_V238.md`。
- `gate_fail_20261203/`（首次 FAIL）：原始 `run_rl_gate.log` 仍因 `*.log` 未入库（本地存在）；其余工件入库。
- 当前 gate 状态：canonical `projects/project2-posttrain/reports/gate/` 已清空；v2.3.6 PASS 归档 `projects/project2-posttrain/reports/archive/gate_v236/`；**v2.3.8 gate PASS 工件待回传**。

## 6. 维护规则

1. 新最终审计写 `reviews/final/`；
2. 过程轮次写 `reviews/archive/`；
3. 不删除历史审计正文与 gate 原始证据；
4. 本索引只列当前有效入口；
5. 每次版本变更由 doc-maintainer 同步本索引、`README.md`、`docs/00_index.md`、项目 2 `projects/project2-posttrain/reports/CURRENT_STATUS.md` 与 `projects/project2-posttrain/reports/INDEX.md`，并跑 `python docs/architecture/check_links.py`。

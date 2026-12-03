# 审计与评估报告索引

> 最后更新：2026-12-04（01:58 维护，v2.3.8 gate PASS 收口；full 运行中）。  
> 结构：`final/` 只放最终有效审计/会签与持续角色基线；`archive/` 放过程轮次/历史审计；`gate_fail_20261203/` 与 `gate_v237_fail_20261203/` 放 gate FAIL 原始工件（S 级证据，禁止删）。  
> 历史报告正文不修改；路径迁移后以本索引为准。  
> 文档维护记录：[`final/doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md)（非审计，按版本更新）。

## 1. 当前最终审计（`reviews/final/`）

### 1.1 v2.3.8 gate PASS / full-launch 签核与 full 启动监控（2026-12-04 01:38–01:58）

| 文件 | 角色/结论 |
|---|---|
| [`full_signoff_v238_20261204.md`](final/full_signoff_v238_20261204.md) | auditor2 首轮：**不通过**（工件未入库/tag 不一致/dirty；设计要求不变） |
| [`architecture_v238_final_signoff_20261204-0140.md`](final/architecture_v238_final_signoff_20261204-0140.md) | architect 首轮：**不通过**（gate 内容通过；工件/版本链未冻结） |
| [`audit_20261204-0145_v238_gate_signoff.md`](final/audit_20261204-0145_v238_gate_signoff.md) | auditor：gate PASS/contract PASS，但 provenance 旧值 → final sign-off 暂缓 |
| [`architecture_v238_final_resign_20261204-0145.md`](final/architecture_v238_final_resign_20261204-0145.md) | architect re-sign：**有条件通过**（仅余 release tag/VERSIONS full-tag 对齐；已由 `rl-v23.9=52badc0` 落实） |
| [`audit_20261204-0148_v238_full_launch_signoff.md`](final/audit_20261204-0148_v238_full_launch_signoff.md) | auditor 最终：**通过（gate / full-launch sign-off）** |
| [`final_signoff_20261204-0150_auditor3.md`](final/final_signoff_20261204-0150_auditor3.md) | auditor3 独立终签：**通过（gate / full-launch）**；46/0、contract、provenance、工件、raw log、tag 均核 |
| [`full_signoff_v238_final_20261204.md`](final/full_signoff_v238_final_20261204.md) | auditor2 最终：**通过（设计/统计层）**；gate 只是初步信号 |
| [`architecture_v239_final_resign_20261204-0155.md`](final/architecture_v239_final_resign_20261204-0155.md) | architect 最终 re-sign（HEAD=`rl-v23.9`=52badc0）：**通过（技术/工件侧）**；唯一剩余=用户 full 启动授权 |
| [`full_launch_audit_20261204.md`](final/full_launch_audit_20261204.md) | auditor2 full 启动审计（01:47）：启动记录可接受，无 P0 |
| [`audit_20261204-0150_v239_full_launch.md`](final/audit_20261204-0150_v239_full_launch.md) | auditor full 启动即时审计（01:50）：前置门禁 PASS；记录 full launch provenance 不一致 P0 |
| [`full_monitoring_auditor3_20261204.md`](final/full_monitoring_auditor3_20261204.md) | auditor3 full 运行监控基线（01:52）：启动 provenance/前置独立复核通过；无必须中止 full 的 P0 |
| [`architecture_full_monitor_20261204-0158.md`](final/architecture_full_monitor_20261204-0158.md) | architect full 运行监控基线（01:58）：启动 provenance 无异常；运行中，待服务器侧同步 versions/log/marker |

> 结论：**gate/full-launch sign-off 已收口；full 已启动运行中（2026-12-04 01:47，PID 1060586），结果未出**；启动监控基线 4 份已收录（auditor/auditor2/auditor3/architect）。这不是项目最终结果 sign-off（full 完成后另做）。

### 1.2 v2.3.8 EOS 修订 / gate 重跑（2026-12-03 22:30–22:50）

| 文件 | 作用/结论 |
|---|---|
| [`ppo_eos_diagnosis_20261203.md`](final/ppo_eos_diagnosis_20261203.md) | PPO EOS=0 诊断：last-step 4 条 rollout 噪声；不是 PPO 未学/EOS 配置错误 |
| [`ppo_eos_diagnosis_countersign_20261203.md`](final/ppo_eos_diagnosis_countersign_20261203.md) | auditor2 会签：有条件通过 |
| [`audit_20261203-2235_ppo_eos_review.md`](final/audit_20261203-2235_ppo_eos_review.md) | auditor 审计：有条件通过 |
| [`architecture_eos_gate_amendment_20261203-2236.md`](final/architecture_eos_gate_amendment_20261203-2236.md) | architect 会签：有条件通过 |
| [`audit_20261203-2238_ppo_eos_amendment_auditor3.md`](final/audit_20261203-2238_ppo_eos_amendment_auditor3.md) | auditor3 独立复核：有条件通过 |
| [`eos_v238_countersign_20261203.md`](final/eos_v238_countersign_20261203.md) | auditor2 v2.3.8 修订会签：通过 |
| [`audit_20261203-2245_v238_eos_signoff.md`](final/audit_20261203-2245_v238_eos_signoff.md) | auditor v2.3.8 最终会签：通过 |
| [`architecture_v238_eos_chain_countersign_20261203-2249.md`](final/architecture_v238_eos_chain_countersign_20261203-2249.md) | architect 工件/版本链会签：有条件通过 |
| [`audit_20261203-2240_v238_eos_final_auditor3.md`](final/audit_20261203-2240_v238_eos_final_auditor3.md) | auditor3 最终二次确认：有条件通过 |
| [`audit_20261203-2242_v238_eos_addendum_auditor3.md`](final/audit_20261203-2242_v238_eos_addendum_auditor3.md) | auditor3 收尾更新：通过（附 P1）；后追加 gate PASS 收口（tag rl-v23.8=7bfe04f / rl-v23.9=52badc0） |

### 1.3 之前的最终审计 / 持续角色基线

| 文件 | 作用 |
|---|---|
| [`audit_20261203-1840_dapo_mechanisms.md`](final/audit_20261203-1840_dapo_mechanisms.md) | DAPO 四机制实现审计 |
| [`joint_review_20261203-1835_dpo_ppo_grpo_design.md`](final/joint_review_20261203-1835_dpo_ppo_grpo_design.md) | DPO/PPO/GRPO 设计审计 |
| [`architecture_audit_20261203-1855_v236_final_preflight.md`](final/architecture_audit_20261203-1855_v236_final_preflight.md) | Full Preflight 工件审计（v2.3.6 技术侧通过；历史时点） |
| [`final_crosscheck_20261203-1845_v236_v237_auditor3.md`](final/final_crosscheck_20261203-1845_v236_v237_auditor3.md) | auditor3 交叉确认（v2.3.6/v2.3.7 均不放行 full；历史时点） |
| [`hr_interview_score_20261203-2030.md`](final/hr_interview_score_20261203-2030.md) | 面试官百分制评分（72/100） |
| [`architecture_baseline_v237_20261203-2049.md`](final/architecture_baseline_v237_20261203-2049.md) | architect v2.3.7 基线 |
| [`audit_20261203-2050_v237_baseline.md`](final/audit_20261203-2050_v237_baseline.md) | auditor v2.3.7 基线 |
| [`audit_20261203-2105_v237_contract_p0.md`](final/audit_20261203-2105_v237_contract_p0.md) | gate→full contract P0 |
| [`final_crosscheck_20261203-2052_v237_baseline_auditor3.md`](final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md) | auditor3 v2.3.7 基线接管 |
| [`doc_maintenance_20261203.md`](final/doc_maintenance_20261203.md) | 过程文档维护记录（doc-maintainer） |

## 2. 当前结论摘要

```text
Gate：v2.3.8 PASS（46 checks / 0 failed）；canonical reports/gate/ 9 件已入库
VERSIONS：status=full_running（gate 段=gate_pass；含 full 块 status=running）；runs_index 3 条（v2.3.8 gate PASS/46 + full_launch_v239_52badc0_20261204-0147 running + 旧 40-check 历史）
版本映射：gate source tag rl-v23.8=7bfe04f；gate artifacts commit 22cead7；release/full tag rl-v23.9=52badc0
Sign-off：auditor 0148 通过 / auditor2 final 通过 / auditor3 0150 通过 / architect 0155 通过（技术/工件侧）；用户已授权
D1（n=150）：SFT .1733 / DPO .16 / GRPO .20 / PPO .18 / DAPO .22 —— 仅链路+初步信号，不构成方法结论
Full：运行中（2026-12-04 01:47 启动；launch tag rl-v23.9=52badc0；PID 1060586；out /workspace/outputs/rl_full；log /workspace/logs/rl_full/run_rl_full_v239.log）；结果未出
预算：BUDGET_FREEZE.md 61–79（不含 gate）/ 65–85（含 gate）/ cap100；§12 旧表标历史
历史证据：v2.3.7 FAIL（reviews/gate_v237_fail_20261203/）、首次 FAIL（reviews/gate_fail_20261203/）、v2.3.6 PASS（reports/archive/gate_v236/）均保留
边界：DAPO 显著/方法结论由 full 2 seed + CI/MDE 决定；PPO/DPO 只写弱 baseline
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
reviews/gate_fail_20261203/          # v2.3.5 修订前首次 FAIL（run log 已 force-add 入库）
reviews/gate_v237_fail_20261203/     # v2.3.7 FAIL（唯一失败 ppo:eos>0.05；run log 已入库）
```

- `gate_v237_fail_20261203/`：`gate_decision.json`（FAIL，40 checks）、`gate_summary.json`、`versions.json`（commit 9d1bec6/tag rl-v23.7、band pairs sha 0866…）、四方法 `train_record.json`、PPO `train_log.jsonl`、`run_rl_gate_v237.log`。
- `gate_fail_20261203/`：首次 FAIL 工件；`run_rl_gate.log` 已由 `d871014` force-add 入库。
- 根因/修订见 `projects/project2-posttrain/reports/GATE_CRITERIA_AMENDMENT_V238.md`；**均不删除、不覆盖**。

## 6. 维护规则

1. 新最终审计写 `reviews/final/`；
2. 过程轮次写 `reviews/archive/`；
3. 不删除历史审计正文与 gate 原始证据；
4. 本索引只列当前有效入口；
5. 每次版本变更由 doc-maintainer 同步本索引、`README.md`、`docs/00_index.md`、项目 2 `projects/project2-posttrain/reports/CURRENT_STATUS.md` 与 `projects/project2-posttrain/reports/INDEX.md`，并跑 `python docs/architecture/check_links.py`。

# 项目 2.0 报告与证据索引

> 最后更新：2026-12-04（01:55 维护，v2.3.8 gate PASS 收口；full 运行中）。  
> 当前：SFT 多 seed 已完成；**RL v2.3.8 gate PASS（46 checks / 0 failed）已收口**；**full 运行中（2026-12-04 01:47 启动，PID 1060586，结果未出）**。  
> Gate canonical：`gate/` **9 件已入库**（decision/summary/versions/B_band_manifest/四方法 record/`run_rl_gate_v238.log`）；`VERSIONS_MANIFEST.status=full_running`（gate 段=gate_pass）；`runs_index` 已追加 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0）。  
> 版本映射：gate source tag **`rl-v23.8` = `7bfe04f`**；gate artifacts commit **`22cead7`**；release/full tag **`rl-v23.9` = `52badc0`**（full 启动 tag）。  
> full 运行记录：[`FULL_LAUNCH_20261204.md`](FULL_LAUNCH_20261204.md)（launch tag / gate source / PID / out `/workspace/outputs/rl_full` / log `/workspace/logs/rl_full/run_rl_full_v239.log`）。  
> 预算冻结：`BUDGET_FREEZE.md`（full 61–79 GPU h / 含 gate 65–85 / cap 100h）；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，勿引用。  
> 旧批次（2026-11-30）结果仅作历史，不再作为当前 RL 结论。  
> 文档维护：doc-maintainer；维护记录 [`../../../reviews/final/doc_maintenance_20261203.md`](../../../reviews/final/doc_maintenance_20261203.md)。

## 1. 当前入口

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | 项目入口 | [`../README.md`](../README.md) |
| 2 | 当前状态 / 预注册 | [`CURRENT_STATUS.md`](CURRENT_STATUS.md)、[`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| 3 | **Gate canonical 工件（9 件，PASS 46/0）** | [`gate/`](gate/)：`gate_decision.json` / `gate_summary.json` / `versions.json` / `B_band_manifest.json` / 四方法 `train_record.json` / `run_rl_gate_v238.log` |
| 4 | **Full 启动记录（运行中）** | [`FULL_LAUNCH_20261204.md`](FULL_LAUNCH_20261204.md)：launch tag `rl-v23.9`=`52badc0`；gate source `rl-v23.8`=`7bfe04f`；PID 1060586；out/log 路径 |
| 5 | Gate 判据修订 v2.3.8（EOS last20） | [`GATE_CRITERIA_AMENDMENT_V238.md`](GATE_CRITERIA_AMENDMENT_V238.md) |
| 6 | 预算冻结（full 前唯一口径） | [`BUDGET_FREEZE.md`](BUDGET_FREEZE.md) |
| 7 | Full Preflight（v2.3.6 快照 + v2.3.8 状态段 §10） | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| 8 | SFT 多 seed 结果 | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 9 | 当前 RL 方案 | [`../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`](../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md) |
| 10 | 版本/运行清单 | [`VERSIONS_MANIFEST.json`](VERSIONS_MANIFEST.json)（`status=full_running`，含 `full` 块）、[`../results/runs/runs_index.json`](../results/runs/runs_index.json)（3 条：2 gate + full_launch running） |

## 2. 证据（禁止删除）

| 内容 | 路径/要点 |
|---|---|
| **Gate canonical 工件（v2.3.8 PASS）** | [`gate/`](gate/)：9 件；decision=**PASS，46 checks/0 failed**；versions：`git_tag=rl-v23.8`、`git_commit=7bfe04f`、pairs=band 503/sha `086627fa…`、B_band sha `04c85336…` |
| Gate 历史 PASS（v2.3.6，已作废） | [`archive/gate_v236/`](archive/gate_v236/)：旧 DPO pairs=2655/40 checks 口径，**不得作为 full 放行依据**（含 force-add `run_rl_gate.log`） |
| Gate 历史 FAIL（v2.3.7） | [`../../../reviews/gate_v237_fail_20261203/`](../../../reviews/gate_v237_fail_20261203/)：decision=FAIL（唯一失败 `ppo:eos>0.05`）、四方法 record、PPO train log、`run_rl_gate_v237.log` |
| Gate 首次 FAIL（v2.3.5 修订前） | [`../../../reviews/gate_fail_20261203/`](../../../reviews/gate_fail_20261203/)（日志已 force-add 入库） |
| C dev 证据 | [`evidence/`](evidence/)：C JSON（n=300、pass@1=13.33%）/ marker / `C_after_gate.log`（log 本地存在） |
| SFT 图（当前） | [`figures/sft_3seed/`](figures/sft_3seed/) |
| Gate run index | [`../results/runs/runs_index.json`](../results/runs/runs_index.json)：v2.3.8 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0）+ v2.3.6 旧条目（历史） |
| Gate contract guard（full 放行校验） | [`../scripts/check_gate_contract.py`](../scripts/check_gate_contract.py)：tag `rl-v23.8` / commit `7bfe04f` / band pairs sha `086627fa` / B_band sha `04c85336` |

## 3. 当前核心文档

| 内容 | 路径 |
|---|---|
| RL 预注册（v2.3.8 见 §10.9） | [`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| Gate 判据修订 v2.3.8 | [`GATE_CRITERIA_AMENDMENT_V238.md`](GATE_CRITERIA_AMENDMENT_V238.md) |
| 预算冻结（唯一口径） | [`BUDGET_FREEZE.md`](BUDGET_FREEZE.md) |
| Full Preflight（v2.3.6 快照；v2.3.8 PASS 状态见 §10） | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| SFT 多 seed | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 实验设计原则 | [`EXPERIMENT_DESIGN_PRINCIPLES.md`](EXPERIMENT_DESIGN_PRINCIPLES.md) |
| 公式（Obsidian） | [`RL_FORMULAS_OBSIDIAN.md`](RL_FORMULAS_OBSIDIAN.md) |
| 方法对比（Obsidian） | [`RL_METHOD_COMPARISON_OBSIDIAN.md`](RL_METHOD_COMPARISON_OBSIDIAN.md) |
| 踩坑与教训 | [`BUGS_AND_LESSONS.md`](BUGS_AND_LESSONS.md) |
| DAPO full smoke（技术证据，2026-12-02） | [`DAPO_FULL_SMOKE.md`](DAPO_FULL_SMOKE.md) |
| RL 数据切分人读摘要（详细 JSON 见 `data/manifests/`） | [`RL_DATA_SPLIT_MANIFEST.md`](RL_DATA_SPLIT_MANIFEST.md) |
| 文档清理基线（已执行，历史参考） | [`DOC_CLEANUP_PLAN_20261203.md`](DOC_CLEANUP_PLAN_20261203.md) |

## 4. 历史归档（只读）

旧 plan / preflight / P0 / 旧批次结果（13 文件）：

```text
reports/archive/
  EXPERIMENT_PLAN_V2.md / EXPERIMENT_PLAN_FINAL_20261202.md / EXPERIMENT_PLAN_V2_3_REVISION.md
  FULL_PREFLIGHT_20261203.md / GATE_CRITERIA_AMENDMENT_20261203.md
  P0.md / P0_data.md / P0_verifier.md / LOCAL_DEBUG.md
  RL_FIX_PLAN.md / RL_DIAGNOSIS_20261130.md
  FINAL_RESULTS_20261130.md / ALL_4090_EXPERIMENTS_DONE.json
  gate_v236/            # v2.3.6 gate PASS（已作废，只读；不得作放行依据）
```

旧的 2026-11-30 结果与旧批次图（`figures/fig1`–`fig5` 为旧批次图，当前 SFT 图在 `figures/sft_3seed/`）：

```text
reports/archive/FINAL_RESULTS_20261130.md
```

## 5. gate PASS 收口记录（2026-12-04，已完成）

1. canonical `reports/gate/` 回传 **9 件**（含 raw log `run_rl_gate_v238.log`），旧 PASS/FAIL 归档保持不动；
2. `VERSIONS_MANIFEST.json`：`status=full_running`（gate 段=gate_pass）；`git.commit=7bfe04f`/`tag=rl-v23.8`；`gate_artifacts_commit=22cead7`；`release_tag=rl-v23.9`；gate 段 PASS/46/0/run_id；full 块（pid/log/out/note）；
3. `results/runs/runs_index.json` 追加 `gate_gate_s42_7bfe04f_20261204-0112`（PASS/46/0/tag/commit）与 `full_launch_v239_52badc0_20261204-0147`（running）；旧 40-check 条目保留为历史；
4. `check_gate_contract.py` 校验通过（tag/commit/pairs/B_band）；旧 v2.3.7/v2.3.6 PASS 会被拒绝；
5. 预算冻结：`BUDGET_FREEZE.md`（61–79 / 65–85 / cap100）；
6. 团队 gate/full-launch sign-off：auditor 0148 / auditor2 final / auditor3 0150 / architect 0155（**均通过**；architect 0155 为 HEAD=`rl-v23.9` 最终 re-sign）；唯一剩余=用户明确 full 启动授权；
7. **full 已于 2026-12-04 01:47 启动（运行中）**：launch tag `rl-v23.9`（=52badc0）、gate source tag `rl-v23.8`/commit `7bfe04f`、gate artifacts `22cead7`；PID 1060586；out `/workspace/outputs/rl_full`；log `/workspace/logs/rl_full/run_rl_full_v239.log`；结果未出（见 §6）。

## 6. full 运行记录（2026-12-04 01:47 起）

| 项 | 值 |
|---|---|
| 状态 | **运行中**（结果未出；E 未评） |
| 启动时间 | 2026-12-04 01:47 CST |
| launch tag / commit | `rl-v23.9` = `52badc0` |
| gate source tag / commit | `rl-v23.8` = `7bfe04f` |
| gate artifacts commit | `22cead7` |
| gate 结论 | PASS，46 checks / 0 failed |
| server PID | **1060586** |
| full out | `/workspace/outputs/rl_full` |
| full log | `/workspace/logs/rl_full/run_rl_full_v239.log` |
| 前置校验 | `GATE_CONTRACT_PASS`、`ALL_SEEDS3_DONE`、C 14/14、BC adapter 复用、full 目录启动前为空 |
| 方法/seed | 主方法 2 seed（42/43）；控制 1 seed；BC 复用；E 只评一次；DAPO LOO 4×1 |
| 记录文件 | [`FULL_LAUNCH_20261204.md`](FULL_LAUNCH_20261204.md)、`VERSIONS_MANIFEST.json` 的 `full` 块 |
| 后续 | full 完成后回传 out/log、更新 `full` 块（status/results）与 `runs_index` full_launch 条目（run_id 已有，补结果字段）、写最终报告与最终 sign-off |

## 7. 维护规则

1. 当前只保留一份 **current v2.3** 方案；
2. gate/evidence 原始证据不删（含 `reviews/gate_fail_20261203/`、`reviews/gate_v237_fail_20261203/`、`reports/archive/gate_v236/`、canonical `gate/`）；
3. 旧版本只归档，不删除；
4. 新增报告写本目录，历史 review 放 `reviews/archive/`；
5. 每次版本变更由 doc-maintainer 更新本索引、`CURRENT_STATUS.md` 与根入口/索引，并跑 `python docs/architecture/check_links.py`；full 启动/完成后追加维护记录。

## 8. 关联审计入口（reviews/final，摘要见 `reviews/INDEX.md`）

- **gate/full-launch 最终签核（2026-12-04 01:38–01:50）**：
  - auditor：`../../../reviews/final/audit_20261204-0145_v238_gate_signoff.md`（P0）→ `../../../reviews/final/audit_20261204-0148_v238_full_launch_signoff.md`（**通过**）
  - auditor2：`../../../reviews/final/full_signoff_v238_20261204.md`（不通过）→ `../../../reviews/final/full_signoff_v238_final_20261204.md`（**通过**）
  - auditor3：`../../../reviews/final/final_signoff_20261204-0150_auditor3.md`（**通过**）
  - architect：`../../../reviews/final/architecture_v238_final_signoff_20261204-0140.md`（不通过）→ `../../../reviews/final/architecture_v238_final_resign_20261204-0145.md`（有条件通过）→ `../../../reviews/final/architecture_v239_final_resign_20261204-0155.md`（**通过，技术/工件侧**）
- **full 启动/运行监控（2026-12-04 01:47–01:58，reviews/final）**：
  - auditor2：`../../../reviews/final/full_launch_audit_20261204.md`
  - auditor：`../../../reviews/final/audit_20261204-0150_v239_full_launch.md`
  - auditor3：`../../../reviews/final/full_monitoring_auditor3_20261204.md`
  - architect：`../../../reviews/final/architecture_full_monitor_20261204-0158.md`
- v2.3.8 EOS 修订：`../../../reviews/final/audit_20261203-2242_v238_eos_addendum_auditor3.md` 等（见 `reviews/INDEX.md §1.1`）
- 历史最终审计（v2.3.6 时点）：`../../../reviews/final/` 其余文件。

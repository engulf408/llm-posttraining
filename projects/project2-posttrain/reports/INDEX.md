# 项目 2.0 报告与证据索引

> 最后更新：2026-12-03（22:40 维护）。  
> 当前：SFT 多 seed 已完成；RL **v2.3.8** gate 重跑中（**PASS 工件待回传**）；**full 未启动、未放行**。  
> Gate 工件分层：canonical `gate/` **已清空**（只放 v2.3.8 回传工件）；v2.3.6 旧 PASS 归档 [`archive/gate_v236/`](archive/gate_v236/)（作废）；v2.3.7 gate FAIL 归档 [`../../../reviews/gate_v237_fail_20261203/`](../../../reviews/gate_v237_fail_20261203/)（只读证据）；`../scripts/check_gate_contract.py` 已接入 full guard（期望 tag `rl-v23.8` / commit `7bfe04f`，旧 PASS 必被拒绝）。  
> 版本映射：release tag **`rl-v23.8` = `42a69dc`**；gate source commit = **`7bfe04f`**（gate versions/contract 记录后者）。  
> checks 口径：v2.3.8 预期 **46**（旧 40 + GRPO/PPO/DAPO 各 2 项 last_step/trunc 诊断）；PASS 后以 `gate_decision.json` 实际为准。  
> 预算口径：只引用 **61–79（不含 gate）/65–85（含 gate）GPU h**；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，勿引用。  
> 旧批次（2026-11-30）结果仅作历史，不再作为当前 RL 结论。  
> 文档维护：doc-maintainer；维护记录 [`../../../reviews/final/doc_maintenance_20261203.md`](../../../reviews/final/doc_maintenance_20261203.md)。

## 1. 当前入口

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | 项目入口 | [`../README.md`](../README.md) |
| 2 | 当前状态 / 预注册 | [`CURRENT_STATUS.md`](CURRENT_STATUS.md)、[`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| 3 | Gate 判据修订 v2.3.8（EOS last20） | [`GATE_CRITERIA_AMENDMENT_V238.md`](GATE_CRITERIA_AMENDMENT_V238.md) |
| 4 | Full Preflight 最终版（v2.3.6 快照，含状态注记） | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| 5 | SFT 多 seed 结果 | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 6 | 当前 RL 方案 | [`../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`](../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md) |
| 7 | 版本清单 | [`VERSIONS_MANIFEST.json`](VERSIONS_MANIFEST.json)（v2.3.8：`commit=7bfe04f`、`tag=rl-v23.8`、`status=gate_rerun_ready`） |

## 2. 证据（禁止删除）

| 内容 | 路径 |
|---|---|
| Gate canonical 工件（**v2.3.8 gate PASS 待回传**；当前为空） | [`gate/`](gate/)：回传后应含 decision / summary / versions / B_band_manifest / 四方法 record / log |
| 旧 v2.3.6 gate PASS（已作废、只读归档） | [`archive/gate_v236/`](archive/gate_v236/)：旧 DPO pairs=2655 口径，**不得作为 full 放行依据**（含 force-add 的 `run_rl_gate.log`） |
| v2.3.7 gate FAIL 原始工件（S 级，禁止删） | [`../../../reviews/gate_v237_fail_20261203/`](../../../reviews/gate_v237_fail_20261203/)：decision=FAIL（唯一失败 `ppo:eos>0.05`）、四方法 record、PPO train log、`run_rl_gate_v237.log` |
| 首次 FAIL 原始工件（v2.3.5 修订前，S 级） | [`../../../reviews/gate_fail_20261203/`](../../../reviews/gate_fail_20261203/) |
| C dev 证据 | [`evidence/`](evidence/)：C JSON / marker / `C_after_gate.log`（log 本地存在、因 `*.log` 未入库） |
| SFT 图（当前） | [`figures/sft_3seed/`](figures/sft_3seed/) |
| Gate run index（待 v2.3.8 run 追加） | [`../results/runs/runs_index.json`](../results/runs/runs_index.json)（仍为 v2.3.6 run） |
| Gate contract guard（full 放行校验） | [`../scripts/check_gate_contract.py`](../scripts/check_gate_contract.py) |

## 3. 当前核心文档

| 内容 | 路径 |
|---|---|
| RL 预注册（v2.3.8 见 §10.9） | [`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| Gate 判据修订 v2.3.8 | [`GATE_CRITERIA_AMENDMENT_V238.md`](GATE_CRITERIA_AMENDMENT_V238.md) |
| Full Preflight 最终（v2.3.6 技术侧 READY；**full 未放行**） | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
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

## 5. v2.3.8 gate PASS 回传后的替换流程（维护约定）

1. 新 PASS 工件回传至 canonical `reports/gate/`：`gate_decision.json` / `gate_summary.json` / `versions.json` / `B_band_manifest.json` / 四方法 `train_record.json` / `run_rl_gate.log`；
2. **旧归档保持不动**：`reports/archive/gate_v236/` 与 `reviews/gate_v237_fail_20261203/` 均不删、不覆盖；canonical 不得混入旧 PASS/FAIL；
3. `../scripts/check_gate_contract.py` 校验：decision=PASS、`versions.git_tag=rl-v23.8`、`versions.git_commit=7bfe04f`、DPO pairs=`dpo_pairs_06b_band.jsonl`（sha 前缀 086627fa）、B_band sha 前缀 04c85336；
4. **checks 数量以 `gate_decision.json` 实际为准**（v2.3.8 预期 46；旧文档写 40 的为 v2.3.6/v2.3.7 口径），CURRENT_STATUS/FULL_PREFLIGHT 统一更新；
5. 同步更新 `VERSIONS_MANIFEST.json`（status→PASS/ready）、`../results/runs/runs_index.json`（追加 v2.3.8 run）、`CURRENT_STATUS.md`、`README.md`、`docs/00_index.md`、本索引、`reviews/INDEX.md`；
6. 跑 `python docs/architecture/check_links.py` 并在 `reviews/final/doc_maintenance_20261203.md` 追加维护记录；
7. 未回传/未校验前：**full 不得启动、不得写“gate PASS 已确认”**。

## 6. 维护规则

1. 当前只保留一份 **current v2.3** 方案；
2. gate/evidence 原始证据不删（含 `reviews/gate_fail_20261203/`、`reviews/gate_v237_fail_20261203/`、`reports/archive/gate_v236/`）；
3. 旧版本只归档，不删除；
4. 新增报告写本目录，历史 review 放 `reviews/archive/`；
5. 每次版本变更由 doc-maintainer 更新本索引、`CURRENT_STATUS.md` 与根入口/索引，并跑 `python docs/architecture/check_links.py`。

## 7. 关联审计入口（reviews/final，摘要见 `reviews/INDEX.md`）

- **v2.3.8 EOS 修订/gate 重跑（2026-12-03 22:30–22:50）**：
  - 诊断：`../../../reviews/final/ppo_eos_diagnosis_20261203.md`
  - auditor3 最终复核：`../../../reviews/final/audit_20261203-2242_v238_eos_addendum_auditor3.md`
  - auditor 最终会签：`../../../reviews/final/audit_20261203-2245_v238_eos_signoff.md`
  - architect 版本链会签：`../../../reviews/final/architecture_v238_eos_chain_countersign_20261203-2249.md`
- v2.3.7 基线接管与即时 P0（auditor3，工作区更新版）：`../../../reviews/final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md`
- v2.3.7 工件/版本链基线（architect）：`../../../reviews/final/architecture_baseline_v237_20261203-2049.md`
- 历史最终审计（v2.3.6 时点）：`../../../reviews/final/` 其余文件。

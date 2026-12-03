# 项目 2.0 报告与证据索引

> 最后更新：2026-12-03（20:52 维护）。  
> 当前：SFT 多 seed 已完成；RL v2.3.7 gate 重跑中（**PASS 工件待回传**）；**full 未启动、未放行**。  
> Gate 工件状态：canonical `gate/` **已清空**；v2.3.6 旧 PASS 已归档 [`archive/gate_v236/`](archive/gate_v236/)（标注“已作废”，不得作放行依据）；**v2.3.7 gate PASS 待回传**；`../scripts/check_gate_contract.py` 已接入 full guard，旧 PASS 会被拒绝。  
> 预算口径：只引用 **61–79（不含 gate）/65–85（含 gate）GPU h**；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，勿引用。  
> 旧批次（2026-11-30）结果仅作历史，不再作为当前 RL 结论。  
> 文档维护：doc-maintainer；维护记录 [`../../../reviews/final/doc_maintenance_20261203.md`](../../../reviews/final/doc_maintenance_20261203.md)。

## 1. 当前入口

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | 项目入口 | [`../README.md`](../README.md) |
| 2 | 当前状态 / 预注册 | [`CURRENT_STATUS.md`](CURRENT_STATUS.md)、[`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| 3 | Full Preflight 最终版（v2.3.6 快照，含状态注记） | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| 4 | SFT 多 seed 结果 | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 5 | 设计原则 | [`EXPERIMENT_DESIGN_PRINCIPLES.md`](EXPERIMENT_DESIGN_PRINCIPLES.md) |
| 6 | 当前 RL 方案 | [`../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`](../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md) |
| 7 | 版本清单 | [`VERSIONS_MANIFEST.json`](VERSIONS_MANIFEST.json) |

## 2. 证据（禁止删除）

| 内容 | 路径 |
|---|---|
| Gate canonical 工件（**v2.3.7 gate PASS 待回传**；当前为空） | [`gate/`](gate/)：回传后应含 decision / summary / versions / B_band_manifest / 四方法 record / log |
| 旧 v2.3.6 gate PASS（已作废、只读归档） | [`archive/gate_v236/`](archive/gate_v236/)：旧 DPO pairs=2655 口径，**不得作为 full 放行依据** |
| Gate 首次 FAIL 原始工件（S 级，禁止删） | [`../../../reviews/gate_fail_20261203/`](../../../reviews/gate_fail_20261203/) |
| C dev 证据 | [`evidence/`](evidence/)：C JSON / marker / `C_after_gate.log`（log 本地存在、因 `*.log` 未入库） |
| SFT 图（当前） | [`figures/sft_3seed/`](figures/sft_3seed/) |
| Gate run index（待 v2.3.7 run 追加） | [`../results/runs/runs_index.json`](../results/runs/runs_index.json) |
| Gate contract guard（full 放行校验） | [`../scripts/check_gate_contract.py`](../scripts/check_gate_contract.py) |

## 3. 当前核心文档

| 内容 | 路径 |
|---|---|
| RL 预注册 | [`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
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
```

旧的 2026-11-30 结果与旧批次图（`figures/fig1`–`fig5` 为旧批次图，当前 SFT 图在 `figures/sft_3seed/`）：

```text
reports/archive/FINAL_RESULTS_20261130.md
```

## 5. v2.3.7 gate PASS 回传后的替换流程（维护约定）

1. 新 PASS 工件回传至 canonical `reports/gate/`：`gate_decision.json` / `gate_summary.json` / `versions.json` / `B_band_manifest.json` / 四方法 `train_record.json` / `run_rl_gate.log`；
2. **`reports/archive/gate_v236/` 保持归档不动**（旧 v2.3.6 PASS 仅历史证据，不删、不覆盖）；canonical 路径不得混入旧 PASS；
3. `scripts/check_gate_contract.py` 校验：decision=PASS、`git_tag`/`git_commit` 匹配 v2.3.7、DPO pairs=`dpo_pairs_06b_band.jsonl`（sha 前缀 086627fa）、B_band sha 前缀 04c85336；
4. 同步更新 `VERSIONS_MANIFEST.json`、`../results/runs/runs_index.json`（追加 v2.3.7 run）、`CURRENT_STATUS.md`、`README.md`、`docs/00_index.md`、本索引、`reviews/INDEX.md`；
5. 跑 `python docs/architecture/check_links.py` 并在 `reviews/final/doc_maintenance_20261203.md` 追加维护记录；
6. 未回传/未校验前：**full 不得启动、不得写“gate PASS 已确认”**。

## 6. 维护规则

1. 当前只保留一份 **current v2.3** 方案；
2. gate/evidence 原始证据不删（含 `reviews/gate_fail_20261203/` 与 `archive/gate_v236/`）；
3. 旧版本只归档，不删除；
4. 新增报告写本目录，历史 review 放 `reviews/archive/`；
5. 每次版本变更由 doc-maintainer 更新本索引、`CURRENT_STATUS.md` 与根入口/索引，并跑 `python docs/architecture/check_links.py`。

## 7. 关联审计入口（reviews/final，摘要见 `reviews/INDEX.md`）

- v2.3.7 基线接管与即时 P0（auditor3，工作区更新版）：`../../../reviews/final/final_crosscheck_20261203-2052_v237_baseline_auditor3.md`
- v2.3.7 工件/版本链基线（architect）：`../../../reviews/final/architecture_baseline_v237_20261203-2049.md`
- v2.3.7 gate→full contract P0：`../../../reviews/final/audit_20261203-2105_v237_contract_p0.md`
- 历史最终审计（v2.3.6 时点）：`../../../reviews/final/` 其余文件。

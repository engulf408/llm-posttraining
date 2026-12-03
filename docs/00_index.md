# 工作区入口 · 5 分钟导读

> 更新：2026-12-04（01:55 维护，gate PASS 收口；full 运行中）。  
> 当前：项目 1 完成；项目 2 SFT 多 seed 完成；**RL v2.3.8 gate PASS（46 checks / 0 failed），full 运行中（01:47 启动，PID 1060586，结果未出）**。  
> 版本映射：gate source tag **`rl-v23.8` = `7bfe04f`**；gate artifacts commit **`22cead7`**；release/full tag **`rl-v23.9` = `52badc0`**。  
> 文档维护：doc-maintainer；每次版本变更同步本文件与各索引，维护记录见 [`../reviews/final/doc_maintenance_20261203.md`](../reviews/final/doc_maintenance_20261203.md)。

## 1. 先读 3 个文件

| 顺序 | 文件 | 作用 |
|---|---|---|
| 1 | [`../README.md`](../README.md) | 工作区总入口/当前状态 |
| 2 | [`design/FROZEN.md`](design/FROZEN.md) | 权威设计/变更流程 |
| 3 | [`../projects/project2-posttrain/reports/CURRENT_STATUS.md`](../projects/project2-posttrain/reports/CURRENT_STATUS.md) | 项目 2 当前状态 |

## 2. 项目 1（已完成、只读）

- 入口：`projects/sft-peft-lab/README.md`
- 报告：`projects/sft-peft-lab/reports/report_v2.md`
- 审计：`projects/sft-peft-lab/archive/audits/`

## 3. 项目 2（SFT 完成；v2.3.8 gate PASS；full 运行中）

| 内容 | 路径 |
|---|---|
| 当前状态 | `projects/project2-posttrain/reports/CURRENT_STATUS.md` |
| 当前 RL 方案 | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`（v2.3.8 见 §19/§20） |
| 预注册 | `projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md`（v2.3.8 见 §10.9） |
| Gate 判据修订 v2.3.8 | `projects/project2-posttrain/reports/GATE_CRITERIA_AMENDMENT_V238.md` |
| 预算冻结（唯一口径） | `projects/project2-posttrain/reports/BUDGET_FREEZE.md` |
| **Full 启动记录（运行中）** | `projects/project2-posttrain/reports/FULL_LAUNCH_20261204.md`（launch tag/gate source/PID/out/log） |
| Full Preflight | `projects/project2-posttrain/reports/FULL_PREFLIGHT_FINAL_20261203.md`（v2.3.6 快照 + v2.3.8 状态段 §10） |
| SFT 多 seed | `projects/project2-posttrain/reports/SFT_3SEED_RESULTS.md` |
| **Gate canonical 工件（9 件，PASS 46/0）** | `projects/project2-posttrain/reports/gate/` |
| Gate 版本/运行清单 | `projects/project2-posttrain/reports/VERSIONS_MANIFEST.json`（`status=full_running`，含 `full` 块；gate 段=gate_pass）、`projects/project2-posttrain/results/runs/runs_index.json` |
| Gate 旧 PASS（v2.3.6，已作废归档，不得放行） | `projects/project2-posttrain/reports/archive/gate_v236/` |
| Gate v2.3.7 FAIL 原始工件（S 级，禁止删） | `reviews/gate_v237_fail_20261203/` |
| Gate 首次 FAIL 原始工件（S 级，禁止删） | `reviews/gate_fail_20261203/` |
| C 证据 | `projects/project2-posttrain/reports/evidence/` |
| 报告索引 | `projects/project2-posttrain/reports/INDEX.md` |
| 最终审计（含 v2.3.8 gate/full-launch 签核与 full 启动监控） | `reviews/final/` |
| 历史审计 | `reviews/archive/`、`projects/project2-posttrain/archive/audits/` |

## 4. 当前权威设计

```text
docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md
```

v2.2 为历史基线；v2.1 草案（业务 + DAPO）已于 2026-12-03 维护中归档至 `docs/archive/design/`；旧 PlanB3c/PhaseC 只作参考，不与 v2.3 混用。

预算口径：唯一冻结口径见 `projects/project2-posttrain/reports/BUDGET_FREEZE.md`——full package **61–79 GPU h**（含 gate **65–85 GPU h**，cap 100h）；current v2.3 §12 旧表 86–114→69–91 为历史未砍上界，不再引用。

## 5. 归档

- `docs/archive/`：旧设计版本/路线图（含 2026-12-03 归档的 v2.1 草案）；
- `projects/project2-posttrain/reports/archive/`：旧 plan/preflight/P0/旧批次结果、旧 v2.3.6 gate PASS（`gate_v236/`，已作废）；
- `reviews/archive/`：过程评审；
- `reviews/gate_fail_20261203/`、`reviews/gate_v237_fail_20261203/`：gate 原始 FAIL 工件（证据，不归档不删）。

## 6. 维护规则

1. 当前只保留一份 v2.3 方案；
2. gate/evidence 原始证据不删；
3. 旧版本只归档，不删除；
4. 新最终审计放 `reviews/final/`，过程轮次放 `reviews/archive/`；
5. 每次版本变更由 doc-maintainer 更新本文件、`README.md`、`CURRENT_STATUS.md`、项目 2 `projects/project2-posttrain/reports/INDEX.md`、`reviews/INDEX.md`，并跑 `python docs/architecture/check_links.py`；维护记录写 `reviews/final/doc_maintenance_<日期>.md`。

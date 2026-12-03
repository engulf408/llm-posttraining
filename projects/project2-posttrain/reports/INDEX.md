# 项目 2.0 报告与证据索引

> 最后更新：2026-12-03。  
> 当前：SFT 多 seed 已完成；RL v2.3.7 gate 重跑中；**full 未启动**。  
> 旧批次（2026-11-30）结果仅作历史，不再作为当前 RL 结论。

## 1. 当前入口

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | 项目入口 | [`../README.md`](../README.md) |
| 2 | 当前状态 / 预注册 | [`CURRENT_STATUS.md`](CURRENT_STATUS.md)、[`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| 3 | Full Preflight 最终版 | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| 4 | SFT 多 seed 结果 | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 5 | 设计原则 | [`EXPERIMENT_DESIGN_PRINCIPLES.md`](EXPERIMENT_DESIGN_PRINCIPLES.md) |
| 6 | 当前 RL 方案 | [`../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md`](../../../docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md) |
| 7 | 版本清单 | [`VERSIONS_MANIFEST.json`](VERSIONS_MANIFEST.json) |

## 2. 证据（禁止删除）

| 内容 | 路径 |
|---|---|
| Gate PASS/FAIL 工件 | [`gate/`](gate/)：decision / summary / versions / B_band / 四方法 record / log |
| C dev 证据 | [`evidence/`](evidence/)：C JSON / marker / log |
| SFT 图 | [`figures/sft_3seed/`](figures/sft_3seed/) |
| Gate run index | [`../results/runs/runs_index.json`](../results/runs/runs_index.json) |

## 3. 当前核心文档

| 内容 | 路径 |
|---|---|
| RL 预注册 | [`PREREGISTRATION_RL_20261202.md`](PREREGISTRATION_RL_20261202.md) |
| Full Preflight 最终 | [`FULL_PREFLIGHT_FINAL_20261203.md`](FULL_PREFLIGHT_FINAL_20261203.md) |
| SFT 多 seed | [`SFT_3SEED_RESULTS.md`](SFT_3SEED_RESULTS.md) |
| 实验设计原则 | [`EXPERIMENT_DESIGN_PRINCIPLES.md`](EXPERIMENT_DESIGN_PRINCIPLES.md) |
| 公式（Obsidian） | [`RL_FORMULAS_OBSIDIAN.md`](RL_FORMULAS_OBSIDIAN.md) |
| 方法对比（Obsidian） | [`RL_METHOD_COMPARISON_OBSIDIAN.md`](RL_METHOD_COMPARISON_OBSIDIAN.md) |
| 踩坑与教训 | [`BUGS_AND_LESSONS.md`](BUGS_AND_LESSONS.md) |
| 文档清理计划 | [`DOC_CLEANUP_PLAN_20261203.md`](DOC_CLEANUP_PLAN_20261203.md) |

## 4. 历史归档（只读）

旧 plan / preflight / P0 / 旧批次结果：

```text
reports/archive/
```

旧的 2026-11-30 结果：

```text
reports/archive/FINAL_RESULTS_20261130.md
```

## 5. 维护规则

1. 当前只保留一份 **current v2.3** 方案；
2. gate/evidence 原始证据不删；
3. 旧版本只归档，不删除；
4. 新增报告写本目录，历史 review 放 `reviews/archive/`。

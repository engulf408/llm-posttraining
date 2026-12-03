# 工作区入口 · 5 分钟导读

> 更新：2026-12-03。  
> 当前：项目 1 完成；项目 2 SFT 多 seed 完成；**RL v2.3.7 gate 重跑中，full 未启动**。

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

## 3. 项目 2（SFT 完成；RL gate 重跑中）

| 内容 | 路径 |
|---|---|
| 当前状态 | `projects/project2-posttrain/reports/CURRENT_STATUS.md` |
| 当前 RL 方案 | `docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md` |
| 预注册 | `projects/project2-posttrain/reports/PREREGISTRATION_RL_20261202.md` |
| Full Preflight | `projects/project2-posttrain/reports/FULL_PREFLIGHT_FINAL_20261203.md` |
| SFT 多 seed | `projects/project2-posttrain/reports/SFT_3SEED_RESULTS.md` |
| Gate 证据 | `projects/project2-posttrain/reports/gate/` |
| C 证据 | `projects/project2-posttrain/reports/evidence/` |
| 报告索引 | `projects/project2-posttrain/reports/INDEX.md` |
| 最终审计 | `reviews/final/` |
| 历史审计 | `reviews/archive/`、`projects/project2-posttrain/archive/audits/` |

## 4. 当前权威设计

```text
docs/design/current/项目2.0_v2.3_RL实验方案_20261203.md
```

v2.2 为历史基线；旧 PlanB3c/PhaseC 只作参考，不与 v2.3 混用。

## 5. 归档

- `docs/archive/`：旧设计版本/路线图；
- `projects/project2-posttrain/reports/archive/`：旧 plan/preflight/P0/旧批次结果；
- `reviews/archive/`：过程评审。

## 6. 维护规则

1. 当前只保留一份 v2.3 方案；
2. gate/evidence 原始证据不删；
3. 旧版本只归档，不删除；
4. 新最终审计放 `reviews/final/`，过程轮次放 `reviews/archive/`。

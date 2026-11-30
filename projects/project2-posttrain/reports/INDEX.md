# 项目 2.0 报告与证据索引

> 项目 2.0 的「报告 / 结果 / 图表」入口。数字以 `results/aggregated/` 为准；服务器原始大件不入库（见 `../artifacts/MANIFEST.md`）。
> 最后更新：2026-11-30。

## 1. 先读

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | 项目总入口 | [`../README.md`](../README.md) |
| 2 | **最终结果汇总（人读）** | [`FINAL_RESULTS_20261130.md`](FINAL_RESULTS_20261130.md) |
| 3 | **全部实验数字（机读）** | [`../results/aggregated/FINAL_ALL_RESULTS.json`](../results/aggregated/FINAL_ALL_RESULTS.json) |
| 4 | 4090 P1–P5 自动聚合表 | [`../results/aggregated/P1_P5_summary.md`](../results/aggregated/P1_P5_summary.md) |
| 5 | 设计依据（冻结） | [`../../../docs/design/current/`](../../../docs/design/current/) |

## 2. 报告与图表

| 内容 | 路径 |
|---|---|
| 最终结果汇总 | [`FINAL_RESULTS_20261130.md`](FINAL_RESULTS_20261130.md) |
| P0：数据/verifier/RL 实现 | [`P0.md`](P0.md)、[`P0_data.md`](P0_data.md)、[`P0_verifier.md`](P0_verifier.md) |
| 踩坑与根因 | [`BUGS_AND_LESSONS.md`](BUGS_AND_LESSONS.md) |
| 本地调试 | [`LOCAL_DEBUG.md`](LOCAL_DEBUG.md) |
| 4090 完成 marker | [`ALL_4090_EXPERIMENTS_DONE.json`](ALL_4090_EXPERIMENTS_DONE.json) |
| **图表** | [`figures/README.md`](figures/README.md)：P1/P5/1.7B/pass@k/PPL 共 5 张 |
| **RL 诊断** | [`RL_DIAGNOSIS_20261130.md`](RL_DIAGNOSIS_20261130.md)：PPO 实现/DPO 配方/GRPO zero-var/协议限制 |

## 3. 结果与证据

| 目录 | 内容 | 入库 |
|---|---|---|
| `../results/aggregated/` | `FINAL_ALL_RESULTS.json`、`final_summary.json`、`P1_P5_summary.md`、`tuning_plan.json`、`a100/` | ✅ |
| `../results/smoke/` | P0 本地冒烟 JSON | ✅ |
| `../results/raw/` | 服务器原始 preds/大 JSON 说明 | ❌ 仅 README |
| `../results/local/` | 本地调试 metrics | ❌ gitignored |
| `../artifacts/server/` | 服务器回传原始件 | ❌ gitignored |
| `../artifacts/local/` | 本地小结果 | ✅ |

## 4. 历史归档（只读）

- 设计/P0 等 **37 份审计**：`../archive/audits/`（正文未改，仅迁移）；
- `../archive/README.md` 说明归档边界。

## 5. 维护规则

1. 新增实验报告放本目录；项目级审计放 `../archive/audits/`；
2. 轻量证据放 `../results/aggregated/`；大件放 `../artifacts/server/` 并在 MANIFEST 登记；
3. 图表由 `../scripts/make_figures.py` 生成，更新报告时同步更新 `figures/README.md`。

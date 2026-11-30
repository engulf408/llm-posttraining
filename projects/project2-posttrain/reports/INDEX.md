# 报告与证据索引（project2-posttrain/reports/INDEX.md）

> 项目 2.0 的「报告 / 结果 / 审计 / 运维」统一索引。数字以 `results/aggregated/` 入库文件为准；服务器原始大件不入库（见 `../artifacts/MANIFEST.md`）。
> 最后更新：2026-11-30（整改阶段 0+1+2）。

## 1. 总览（先读）

| 顺序 | 内容 | 路径 |
|---|---|---|
| 1 | **最终结果汇总（人读）** | [`FINAL_RESULTS_20261130.md`](FINAL_RESULTS_20261130.md) |
| 2 | **全部实验数字（机读）** | [`../results/aggregated/FINAL_ALL_RESULTS.json`](../results/aggregated/FINAL_ALL_RESULTS.json) |
| 3 | 4090 P1–P5 自动聚合表 | [`../results/aggregated/P1_P5_summary.md`](../results/aggregated/P1_P5_summary.md) |
| 4 | 项目总入口 | [`../README.md`](../README.md) |
| 5 | 设计依据（冻结） | [`../../../docs/design/current/`](../../../docs/design/current/) |

## 2. 分阶段报告与结果

| 阶段 | 报告/说明 | 结果/证据 |
|---|---|---|
| **P0**（本地数据/verifier/RL 实现） | [`P0.md`](P0.md)、[`P0_data.md`](P0_data.md)、[`P0_verifier.md`](P0_verifier.md) | `../data/DATA_CARD.md`、`../data/processed/splits_manifest.json`（本地生成，不入库）、`../results/smoke/` |
| **P1**（0.6B SFT/PEFT 选型） | [`../results/aggregated/P1_P5_summary.md`](../results/aggregated/P1_P5_summary.md) §训练/评测 | `../results/aggregated/final_summary.json`；selection 结果在 `FINAL_ALL_RESULTS.json` → `p1_selected_sft` |
| **P2**（selection + N1） | 同上（selection 行） | `FINAL_ALL_RESULTS.json`、`../results/aggregated/tuning_plan.json` |
| **P3**（0.6B DPO/GRPO/PPO/BC） | 同上 §训练/评测 | `FINAL_ALL_RESULTS.json` → `p5_pass1.*_06b`、pass@8 |
| **P4**（1.7B DPO / GRPO） | 同上 + [`FINAL_RESULTS_20261130.md`](FINAL_RESULTS_20261130.md) §4 | 0.6B 侧：`FINAL_ALL_RESULTS.json` → `p4_dpo_17b`；A100 GRPO：`../results/aggregated/a100/` |
| **P5**（公开评测 + ppl） | [`../results/aggregated/P1_P5_summary.md`](../results/aggregated/P1_P5_summary.md) | `FINAL_ALL_RESULTS.json` → `p5_pass1`/`p5_pass8` |
| **最终汇总** | [`FINAL_RESULTS_20261130.md`](FINAL_RESULTS_20261130.md) | `../results/aggregated/FINAL_ALL_RESULTS.json` |
| **A100（1.7B GRPO）** | 见最终汇总 §4 | `../results/aggregated/a100/a100_grpo_17b_{train_record,gsm8k,math500}.json` |

> 注：本项目的阶段编号沿用设计/历史报告中的 `P0/P1/P3/P4/P5`（与 B3c 的预算行 P1–P5 同符号不同义，历史 D1 债务）；映射见 `docs/architecture/项目架构审查_v1.md` §8，本目录不强行改名。

## 3. 项目级审计（`audits/`，33 份；正文未改）

| 组 | 份数 | 文件 |
|---|---:|---|
| 旧 DPO 设计（已被 v0.5 取代） | 3 | `audits/audit_20261126-2130_project2_dpo_design.md`、`-2134_..._round2.md`、`-2136_..._round3.md`（终审通过） |
| 重启方案评估（v1–v3） | 3 | `audits/eval_20261126-2215_restart_plan_v1.md`、`-2222_..._v2.md`、`-2225_..._v3.md`（终审通过）；辅助 `audits/_eval_restart_budget.py/.txt` |
| RLHF DPO vs GRPO 设计 | 2 | `audits/eval_20261126-2227_rlhf_dpo_vs_grpo_design.md`、`-2230_..._round2.md`（通过） |
| 项目 2.0 设计 v0.1–v0.5.3 | 9 | `audits/eval_20261127-2102/2105/2107/2110/2122/2148/2152/2155/2157_*.md`（v0.5.3 通过） |
| Phase C + 整体架构 v1–v1.6 | 7 | `audits/eval_20261127-2315/2318/2320/2322/2323/2335(v15)/2335(v16)_*.md`（v1.6 通过） |
| Plan B2 / B3c / 调参 | 5 | `audits/eval_20261127-2350_planB2_*.md`、`audits/eval_20261128-1541/1543_planB3c_*.md`、`audits/eval_20261128-1554/1556_planB3c_tuning_*.md` |
| **P0 审计（4 份，闭环通过）** | 4 | `audits/audit_20261128-1745_project2_p0.md` → `-1752_..._round2.md` → `-1756_..._round3.md` → `-1808_..._final.md`；辅助 `audits/_p0_audit_verify.py/.json` |

- 跨项目审计（架构整改等）在根 `reviews/`：见 [`../../../reviews/INDEX.md`](../../../reviews/INDEX.md)。
- 历史报告正文中的 `reviews/…`、`docs/…` 旧路径属历史证据，不修改。

## 4. 图表（reports/figures/）

由 `scripts/make_figures.py` 生成；数字以 `FINAL_RESULTS_20261130.md` / `results/aggregated/FINAL_ALL_RESULTS.json` 为准。

| 图 | 文件 | 内容 |
|---|---|---|
| 1 | [`fig1_p1_peft_cdev.png`](figures/fig1_p1_peft_cdev.png) | Phase A：SFT/PEFT 各臂 C dev pass@1 |
| 2 | [`fig2_p5_06b_methods.png`](figures/fig2_p5_06b_methods.png) | 0.6B：SFT/DPO/GRPO/BC/PPO 在 4 个 benchmark |
| 3 | [`fig3_p5_17b_compare.png`](figures/fig3_p5_17b_compare.png) | 1.7B：D1 SFT vs DPO vs GRPO |
| 4 | [`fig4_pass1_pass8.png`](figures/fig4_pass1_pass8.png) | 0.6B：pass@1 vs pass@8 |
| 5 | [`fig5_ppl.png`](figures/fig5_ppl.png) | F 组 PPL |

> 图表说明与重新生成命令：`figures/README.md`。

## 5. 运维/调试文档

| 内容 | 路径 |
|---|---|
| 踩坑与根因（P0–P5、Compshare、vLLM、SSH） | [`BUGS_AND_LESSONS.md`](BUGS_AND_LESSONS.md)（服务器 IP 已脱敏） |
| 本地 12G 调试流程（PyCharm/单测/冒烟） | [`LOCAL_DEBUG.md`](LOCAL_DEBUG.md) |
| 4090 实验完成 marker（含选中臂与偏好对路径） | [`ALL_4090_EXPERIMENTS_DONE.json`](ALL_4090_EXPERIMENTS_DONE.json)（服务器绝对路径为历史运行记录） |

## 6. 结果与证据目录

| 目录 | 内容 | 是否入库 |
|---|---|---|
| `../results/aggregated/` | `FINAL_ALL_RESULTS.json`、`final_summary.json`、`P1_P5_summary.md`、`tuning_plan.json`、`a100/` 关键 JSON | ✅ 入库（本索引指向这里） |
| `../results/smoke/` | P0 本地冒烟 JSON（历史证据） | ✅ 入库 |
| `../results/raw/` | 服务器原始 preds/大 JSON 说明（文件不入库） | ❌ 仅 README |
| `../results/local/` | 本地调试 metrics（如 local_metrics.jsonl） | ❌ gitignored |
| `../artifacts/server/` | 服务器回传原始件（adapter/大 JSON/评测输出） | ❌ gitignored |
| `../artifacts/local/` | 本地小结果（如本地 1-step SFT train_record） | ✅ 入库 |

## 7. 维护规则

1. 新增报告：实验报告放本目录（`reports/`），项目级审计放 `reports/audits/`；命名沿用现有前缀 + 日期。
2. 新增证据：可审计的轻量 JSON/汇总放 `results/aggregated/`；大件/原始 preds 放 `artifacts/server/`（不入库），在 `artifacts/MANIFEST.md` 登记。
3. 本索引与 `reviews/INDEX.md` 同步更新；**不改历史报告正文**（迁移只做 git mv）。

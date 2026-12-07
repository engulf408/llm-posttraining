# 大模型后训练项目 · 项目工作区

> 公开仓库：https://github.com/engulf408/llm-posttraining

> 2026-12-07 更新：项目 1/2 均已完成；项目 2 full 训练/评测完成；**E primary null（DAPO 未显著优于 GRPO）**；B_band held-out 描述性提升、未迁移到 E；**决策：不上线 DAPO**。
> 仓库按**公开作品集**维护（当前文件已脱敏；历史 commit 不改写）。用途：大模型后训练（SFT / RLHF / RL）项目与实验记录。

## 当前状态（2026-12-07 FINAL）

| 项 | 状态 |
|---|---|
| **总体** | 项目 2 已完成；E primary null；B_band 描述性、未迁移；**决策：不上线 DAPO** |
| 项目 1 | **已完成、只读**：PEFT-SFT 消融，两轮审计通过 |
| 项目 2 SFT | 训练完成；P5 24/24、A6 4/4；seed43/44 两 seed |
| 项目 2 RL | v2.3.8：DPO/PPO/GRPO/DAPO 同 B_band；**gate PASS 46/0**；C 14/14 |
| 项目 2 Full | **已完成**；E primary null；held-out/pass@k/abstention/1.7B 全部完成；最终入口见 `FINAL_RESULTS_SUMMARY_20261207.md` |
| 当前入口 | `projects/project2-posttrain/reports/CURRENT_STATUS.md`；`FINAL_RESULTS_SUMMARY_20261207.md`；`repro/README.md`；`reports/ppt_v2/` |


## 关键结果（历史 2026-11-30 批次；当前状态见 CURRENT_STATUS）

**项目 1（0.6B / GSM8K PEFT SFT 消融）**：A1 LoRA r16 两 seed 均值 53.11%（seed42 53.68%），全参 A6 52.54%（未观察到显著差异）；A4 AdaLoRA 修正后 48.82%（有效负结果，Δ−4.28）；详见 `projects/sft-peft-lab/reports/report_v2.md`。

**项目 2（0.6B / 1.7B 数学后训练，pass@1）**：

| 实验臂 | GSM8K | MATH-500 | 说明 |
|---|---:|---:|---|
| 选中 SFT（A2 LoRA r64，0.6B） | 0.6156 | 0.348 | P1 selection 选中 |
| GRPO 0.6B | **0.6224** | 0.366 | 与 SFT/BC 接近（pass@8 略高） |
| DPO 0.6B | 0.2676 | 0.162 | **明显负结果** |
| PPO 0.6B | 0.0000 | 0.0000 | **实现未按设计验证（全 0，不能归因于 PPO 方法）** |
| BC 0.6B | 0.6194 | 0.390 | 归因对照 |
| D1 SFT（1.7B） | **0.7862** | 0.484 | — |
| P4 1.7B DPO | 0.4261 | 0.250 | **DPO 破坏 1.7B 能力** |
| 1.7B GRPO（A100） | 0.7703 | **0.526** | 混合结果：MATH-500 高于 D1，GSM8K 略低 |

**边界**：不写 SOTA/首次/人类偏好对齐/规模有效；PPO 全 0 是**实现未按设计验证**（不能写成 PPO 方法失败），DPO 为负结果，GRPO 只能写"接近 SFT/BC，未观察到稳定提升"；单 seed 与预算偏离见项目 2 `projects/project2-posttrain/reports/archive/RL_DIAGNOSIS_20261130.md`。详见 `projects/project2-posttrain/reports/archive/FINAL_RESULTS_20261130.md` 与 `projects/project2-posttrain/results/aggregated/FINAL_ALL_RESULTS.json`。

## 目录结构（成项分开）

> 详细导航见 [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md)。

```
大模型后训练实习/
├── README.md                     ← 本文件：工作区状态与导航
├── TEAM.md                       ← 协作规则
├── PROJECT_STRUCTURE.md          ← 干净目录导航
├── .gitignore
├── docs/
│   ├── 00_index.md               ← 5 分钟入口
│   ├── design/{FROZEN.md,current/}
│   ├── architecture/             ← 架构审查 + 链接检查
│   └── archive/                  ← 历史设计版本/路线方案（只读）
├── projects/
│   ├── sft-peft-lab/             ← 项目 1（独立；已完成）
│   │   ├── README.md             ← 简洁入口 + 主结果
│   │   ├── reports/{report_v2.md,figures/}
│   │   └── archive/              ← 旧 README + 历史审计
│   ├── project2-posttrain/       ← 项目 2（独立；已完成：final null + no-go 决策）
│   │   ├── README.md
│   │   ├── results/aggregated/   ← 入库证据
│   │   ├── reports/              ← INDEX/CURRENT_STATUS/预注册/preflight/gate/evidence/figures/archive
│   │   └── archive/              ← 历史审计（只读）
│   └── archive/                  ← 旧项目归档
└── reviews/                      ← 跨项目审计：final/ 最终审计、archive/ 过程轮次、gate_fail_20261203/ 原始 FAIL 证据
```

## 下一步（按顺序）

1. 等待 full 完成（E 只评一次；超 100 GPU h 按 `BUDGET_FREEZE.md` 砍序；记录 launch tag `rl-v23.9`/gate source `rl-v23.8`）；
2. full 完成后收口结果工件（out `/workspace/outputs/rl_full`、server log: workspace/logs/rl_full/run_rl_full_v239.log），写最终报告；
3. 按预注册主表/CI 做项目最终 sign-off；历史 2026-11-30 结果只作旧批次。

## 关键约束（写进所有决策）

- **算力**：本机 RTX 5070 12G；租用 4090 24G / A100 80G 均已结束；项目 2 预算 cap 100h（本次 full package 61–79 GPU h、含 gate 65–85 GPU h，唯一口径见 `projects/project2-posttrain/reports/BUDGET_FREEZE.md`），总成本 ≤¥400。
- **时间**：目标 2027 年寒假（约 1 月中）交付；12 月上旬总结 v1，现已可出 v2。
- **方向/边界**：PEFT 为实验轴；RLHF 只用标准 **DPO/PPO/GRPO** + **DAPO 论文方法适配**（不训练 RM、不微调 judge）；不宣称创新/排名/可外推。
- **公开仓库纪律**：凭据、`.env`、私钥、`.idea/`、`.run/`、服务器原始大件一律不入库；当前文件已脱敏，**历史 commit 不改写**（旧 commit 中可能残留已移除的本地脚本，属已知限制）。

## 使用方式

- 新会话先读 `docs/00_index.md`，再读 `docs/design/FROZEN.md`；项目细节读各项目 `README.md`。
- 修改任何**设计内容**前先读 `docs/design/FROZEN.md`（须新建版本 + 审计通过，禁止原地改 `docs/design/current/`）。
- 查审计/整改记录先读 `reviews/INDEX.md`（根 `reviews/` 仅跨项目；项目级审计在 `projects/<proj>/archive/audits/`）。
- 目录/文档规范见 `docs/architecture/项目架构审查_v1.md` §4；改完跑 `python docs/architecture/check_links.py`。
- 过程文档维护记录（每次版本变更更新）：`reviews/final/doc_maintenance_20261203.md`。
- 课程代码在另一处本机目录（不在本仓库，仅本地参考）。

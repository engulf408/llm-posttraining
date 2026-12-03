# 项目结构总览（干净版）

> 目标：**两个独立项目 + 共享设计/审计 + 只读归档**；代码逻辑不变，历史资料进 `archive/`。

```text
大模型后训练实习/
├─ README.md                     # 工作区总入口
├─ TEAM.md                       # 协作规则
├─ PROJECT_STRUCTURE.md          # 本文件
├─ .gitignore
├─ docs/
│  ├─ 00_index.md                # 5 分钟导读
│  ├─ design/
│  │  ├─ FROZEN.md               # 设计冻结声明
│  │  └─ current/                # v2.3 当前 RL 方案 + 历史参考
│  ├─ architecture/              # 架构审查 + 链接检查
│  └─ archive/                   # 历史设计版本/路线方案（只读）
├─ projects/
│  ├─ sft-peft-lab/              # 项目 1：PEFT/SFT 消融
│  │  ├─ README.md               # 简洁入口 + 主结果表
│  │  ├─ configs/ src/ scripts/ tests/
│  │  ├─ data/ outputs/ results/
│  │  ├─ reports/
│  │  │  ├─ report_v2.md         # 完整报告
│  │  │  └─ figures/             # ★ 4 张结果图
│  │  ├─ docs/                   # 实验手册
│  │  └─ archive/                # 旧 README + 历史审计（只读）
│  ├─ project2-posttrain/        # 项目 2：SFT + DPO/PPO/GRPO/DAPO + abstention
│  │  ├─ README.md               # 入口（当前状态以 reports/CURRENT_STATUS.md 为准）
│  │  ├─ configs/{local,server}
│  │  ├─ src/ scripts/ tests/
│  │  ├─ data/ outputs/ results/
│  │  ├─ reports/
│  │  │  ├─ INDEX.md             # 当前报告/证据索引
│  │  │  ├─ CURRENT_STATUS.md    # 当前状态
│  │  │  ├─ PREREGISTRATION_RL_20261202.md
│  │  │  ├─ FULL_PREFLIGHT_FINAL_20261203.md
│  │  │  ├─ SFT_3SEED_RESULTS.md
│  │  │  ├─ GATE_CRITERIA_AMENDMENT_V238.md / BUDGET_FREEZE.md / FULL_LAUNCH_20261204.md
│  │  │  ├─ gate/ evidence/       # 证据（gate/ = v2.3.8 PASS 9 件；v2.3.6 PASS→archive/gate_v236/，v2.3.7 FAIL→reviews/）
│  │  │  ├─ figures/sft_3seed/    # SFT 图
│  │  │  └─ archive/              # 旧 plan/preflight/旧结果
│  │  ├─ results/aggregated/     # 入库证据
│  │  └─ archive/                # 历史审计（只读）
│  └─ archive/                   # 旧项目归档（只读）
└─ reviews/                      # 跨项目审计：final/ 最终审计、archive/ 过程轮次、gate_fail_20261203/ FAIL 原始件
```

## 每个项目的“先看什么”

| 项目 | 入口 | 结果图 | 完整细节 |
|---|---|---|---|
| 项目 1 | `projects/sft-peft-lab/README.md` | `reports/figures/` | `reports/report_v2.md` |
| 项目 2 | `projects/project2-posttrain/reports/CURRENT_STATUS.md` | `reports/figures/sft_3seed/` | `reports/PREREGISTRATION_RL_20261202.md` |

## 归档规则

- `docs/archive/`：旧设计版本、早期 roadmap（含 2026-12-03 归档的 v2.1 草案）；
- `projects/<proj>/archive/`：旧 README、历史审计（项目 2 为 `archive/audits/`）；
- `projects/archive/`：旧项目；
- `reviews/final/`：最终有效审计；`reviews/archive/`：过程轮次/历史审计；
- `reviews/gate_fail_20261203/`：gate 首次 FAIL 原始工件，S 级证据，不归档不删；
- 归档只读，不作为当前结论入口。

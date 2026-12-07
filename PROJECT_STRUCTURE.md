# 项目结构（2026-12-07 FINAL）

> 目标：两个独立项目 + 当前交付 + 证据 + 外部归档。
> 旧过程文档已归档到外部 `大模型后训练实习_archive_20261207`，不在当前树。

## 1. 顶层

```text
大模型后训练实习/
├── README.md                 # 工作区状态与导航
├── TEAM.md                   # 协作规则
├── PROJECT_STRUCTURE.md      # 本文件
├── docs/                     # 共享设计/计划/架构
├── projects/
│   ├── sft-peft-lab/         # 项目 1（已完成、只读）
│   └── project2-posttrain/   # 项目 2（已完成）
└── reviews/                  # 当前评审 + 原始证据
```

## 2. docs/

```text
docs/
├── 00_index.md
├── agents/
│   └── PPT_AGENT_PROMPT.md
├── architecture/
│   └── check_links.py
├── design/
│   ├── FROZEN.md
│   ├── DATA_NAMING.md
│   └── current/
│       ├── 项目2.0_v2.3_RL实验方案_20261203.md
│       ├── 项目2.0_PlanB3c_逻辑驱动_100h_v2.md
│       ├── 项目2.0_PlanB3c_调参协议_v4.md
│       ├── 项目2.0_v2.2_完整实验方案_20261202.md
│       └── 项目2.0_PhaseC_RLAIF与整体架构_v1.6.md
└── plan/
    └── 7DAY_IMPROVEMENT_PLAN.md
```

## 3. 项目 2

```text
projects/project2-posttrain/
├── README.md
├── configs/
├── src/
├── scripts/
├── data/
├── reports/
│   ├── INDEX.md
│   ├── CURRENT_STATUS.md
│   ├── FINAL_RESULTS_SUMMARY_20261207.md
│   ├── FINAL_REPORT_20261207.md
│   ├── DECISION_MEMO_20261207.md
│   ├── TRANSFER_ANALYSIS_20261207.md
│   ├── VERIFIER_SUBPROCESS_FIX.md
│   ├── HOLDOUT_HANG_ROOTCAUSE_20261206.md
│   ├── DATA_SPLIT_USAGE.md
│   ├── RL_DATA_SPLIT_MANIFEST.md
│   ├── PREREGISTRATION_RL_20261202.md
│   ├── GATE_CRITERIA_AMENDMENT_V238.md
│   ├── BUDGET_FREEZE.md
│   ├── SFT_3SEED_RESULTS.md
│   ├── EXPERIMENT_DESIGN_PRINCIPLES.md
│   ├── BUGS_AND_LESSONS.md
│   ├── PPT_TALK_SCRIPT_V2.md
│   ├── INTERVIEW_QA.md
│   ├── VERSIONS_MANIFEST.json
│   ├── gate/
│   ├── evidence/
│   ├── figures/
│   └── ppt_v2/
├── repro/
├── results/
└── artifacts/
```

## 4. reviews/

```text
reviews/
├── INDEX.md
├── final/                    # 当前评审 8 份
└── full_monitoring/
    ├── 20261204_0625/        # PPO s42 raw
    ├── 20261204_2312_hang/   # PPO s43 hang
    ├── 20261206_0222_eval/   # E aggregate/primary
    └── 20261206_loo/         # LOO raw
```

最终结果：

```text
reviews/final/final_results_20261207/
```

## 5. 项目 1

```text
projects/sft-peft-lab/
├── README.md
├── reports/report_v2.md
├── reports/figures/
├── docs/
└── src/ configs/ scripts/ tests/
```

已完成、只读；旧审计在外部 archive。

## 6. 归档

```text
C:\Users\33709\Desktop\大模型后训练实习_archive_20261207
```

规则：

```text
旧版本只归档，不删除
S 级证据（预注册/gate/最终结果）不删除
归档不作为当前入口
```

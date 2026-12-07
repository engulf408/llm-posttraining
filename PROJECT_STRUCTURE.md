# 项目结构（2026-12-07 FINAL）

> 目标：两个独立项目 + 当前交付 + 证据 + 外部归档。

## 1. 顶层

```text
大模型后训练实习/
├── README.md
├── TEAM.md
├── PROJECT_STRUCTURE.md
├── docs/
├── projects/
│   ├── sft-peft-lab/
│   └── project2-posttrain/
└── reviews/
```

## 2. docs/

```text
docs/
├── 00_index.md
├── agents/PPT_AGENT_PROMPT.md
├── architecture/check_links.py
├── design/
│   ├── FROZEN.md
│   ├── DATA_NAMING.md
│   └── current/
└── plan/7DAY_IMPROVEMENT_PLAN.md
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
│   ├── final/
│   │   ├── FINAL_RESULTS_SUMMARY_20261207.md
│   │   ├── FINAL_REPORT_20261207.md
│   │   ├── DECISION_MEMO_20261207.md
│   │   └── TRANSFER_ANALYSIS_20261207.md
│   ├── evidence/
│   │   ├── 顶层文档：PREREG / gate criteria / budget / SFT
│   │   ├── gate/
│   │   ├── figures/
│   │   ├── c/
│   │   └── ...
│   └── interview/
│       ├── PPT_TALK_SCRIPT_V2.md
│       ├── INTERVIEW_QA.md
│       └── ppt_v2/
├── repro/
└── results/
```

> `evidence/` 顶层文档 + `gate/`、`figures/`、`c/` 子目录；`c/` 放 C-dev 小证据。

## 4. reviews/

```text
reviews/
├── INDEX.md
├── final/          # 当前评审 8 份
└── evidence/
    ├── final_results_20261207/
    └── full_monitoring/
        ├── 20261204_0625/
        ├── 20261204_2312_hang/
        ├── 20261206_0222_eval/
        └── 20261206_loo/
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

已完成、只读。

## 6. 归档

```text
C:\Users\33709\Desktop\大模型后训练实习_archive_20261207
```

规则：

```text
旧版本只归档，不删除
S 级证据不删除
归档不作为当前入口
```

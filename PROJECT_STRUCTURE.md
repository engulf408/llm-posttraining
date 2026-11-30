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
│  │  └─ current/                # 4 份权威设计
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
│  ├─ project2-posttrain/        # 项目 2：SFT + DPO/GRPO/PPO/BC
│  │  ├─ README.md               # 入口 + 最终结果
│  │  ├─ configs/{local,server}
│  │  ├─ src/ scripts/ tests/
│  │  ├─ data/ outputs/ results/
│  │  ├─ reports/
│  │  │  ├─ INDEX.md             # 报告/图表/证据索引
│  │  │  ├─ FINAL_RESULTS_20261130.md
│  │  │  ├─ P0*.md / BUGS_AND_LESSONS.md
│  │  │  └─ figures/             # ★ 5 张结果图
│  │  ├─ results/aggregated/     # 入库证据
│  │  └─ archive/                # 历史审计（只读）
│  └─ archive/                   # 旧项目归档（只读）
└─ reviews/                      # 跨项目架构/整改记录
```

## 每个项目的“先看什么”

| 项目 | 入口 | 结果图 | 完整细节 |
|---|---|---|---|
| 项目 1 | `projects/sft-peft-lab/README.md` | `reports/figures/` | `reports/report_v2.md` |
| 项目 2 | `projects/project2-posttrain/README.md` | `reports/figures/` | `reports/FINAL_RESULTS_20261130.md` |

## 归档规则

- `docs/archive/`：旧设计版本、早期 roadmap；
- `projects/<proj>/archive/`：旧 README、历史审计；
- `projects/archive/`：旧项目；
- 归档只读，不作为当前结论入口。

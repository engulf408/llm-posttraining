# 项目 2.0 代码骨架（project2-posttrain）

> **状态：骨架 only；项目暂停中（不租卡、不跑 GPU、暂无实验代码与结果）。**
> 建立：2026-11-28（架构重排）；执行依据：`docs/design/current/` 的 4 份冻结设计（见 `docs/design/FROZEN.md`）。
> 本目录只提供**目录与接口落点**，不包含任何实验方案内容；方案以冻结设计为准。

---

## 1. 权威设计（先读）

| 顺序 | 文档 | 内容 |
|---|---|---|
| 1 | [`../../docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md`](../../docs/design/current/项目2.0设计_新数据主线_SFT重跑_RLHF三方法_v0.5.3.md) | 数据来源/license/revision、DATA_CARD、题级切分、统一口径表、评测标准（基线） |
| 2 | [`../../docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md`](../../docs/design/current/项目2.0_PlanB3c_逻辑驱动_100h_v2.md) | 当前主实验方案：RQ1–RQ4、实验矩阵、100h 预算、砍序 |
| 3 | [`../../docs/design/current/项目2.0_PlanB3c_调参协议_v4.md`](../../docs/design/current/项目2.0_PlanB3c_调参协议_v4.md) | 每方法等 GPU 预算调参、G/H 调参集、150×k=2 + CI |
| 4 | [`../../docs/design/current/项目2.0_PhaseC_RLAIF与整体架构_v1.6.md`](../../docs/design/current/项目2.0_PhaseC_RLAIF与整体架构_v1.6.md) | Tier-2 Phase C + 五层架构 / P0–P6 / 接口定义 |

其他入口：`../../docs/00_index.md`（5 分钟导读）、`../../docs/design/FROZEN.md`（冻结声明/变更流程）、`../../docs/architecture/项目架构审查_v1.md`（目录设计/命名规范/迁移映射）。

## 2. 五层架构 ↔ 本目录落点

| 层 | 落点 | P0/P1 起应产出的文件（待建；设计已定义，尚未实现） |
|---|---|---|
| **L1 数据层** | `data/`、`scripts/` | 待建：`data/DATA_CARD.md`、`scripts/split_*.py`（题级切分 + hash 交集断言）、数据统计 |
| **L2 SFT 层** | `configs/`、`src/`、`scripts/`、`results/` | 待建：`configs/global_frozen.yaml`、`configs/<臂>.yaml`、`src/train_sft.py`、`results/metrics.jsonl` |
| **L3 RL/对齐层** | `src/`、`configs/`、`results/` | 待建：`src/dpo_loss.py`（仅标准 DPO）、`src/grpo.py`、`src/ppo.py`、各臂 results |
| **L4 评测层** | `src/`、`scripts/`、`results/`、`reports/` | 待建：`src/eval_*.py`、`src/reward_verifier.py`、`src/eval_verifier.py`、`results/eval_*.json(.preds.jsonl)` |
| **L5 证据/审计/面试层** | `reports/`、`../../reviews/` | 实验报告（`reports/`）、审计报告（`reviews/`，走 `TEAM.md` 闭环） |

阶段/产物对照详见 `../../docs/architecture/项目架构审查_v1.md` §2（P0–P6 以 Phase C v1.6 §2.2 为准；注意 B3c v2 的 P1–P5 是预算行编号，不是阶段）。

## 3. 目录与命名约定

```
projects/project2-posttrain/
├── README.md        # 本文件
├── configs/         # YAML 实验配置（含全局冻结口径 global_frozen.yaml）
├── src/             # 模型/训练/verifier/评测代码（可复用项目 1 的 utils 思路，但需独立实现）
├── scripts/         # 数据切分/批量实验/评测/复算脚本
├── data/            # DATA_CARD.md + 切分产物；大文件（原始/processed）不入库（见根 .gitignore）
├── results/         # json/jsonl/preds/metrics/judge 缓存；大文件不入库
└── reports/         # 实验报告（每批次一份，含结论/失败分析/审计点）
```

- 产物命名建议（待建；P0 时按设计定稿）：`results/<臂>_<seed>_<tag>.json`、`configs/<臂>.yaml`、`data/DATA_CARD.md`。
- 与项目 1 的关系：可参考 `../sft-peft-lab/src/utils.py`、`../sft-peft-lab/src/eval_gsm8k.py` 等实现，但**本目录独立**，不复用其 results/outputs。

## 4. 当前不做的事（暂停期约束）

1. 不下载大数据集、不租卡、不跑 GPU 训练/评测；
2. 不提前写实验代码（待用户解除暂停 + P0 明确后按设计实现）；
3. 不改冻结设计（改动须走 `docs/design/FROZEN.md` §4 流程）；
4. 不在本目录放实验结果占位数字（防"未出结果先写结果"，见 `docs/interview/面试防守_联合评估_v1.md` R1）。

## 5. 旧项目去向

- 旧 DPO 设计稿（v0.3，已被项目 2.0 v0.5+ 取代）已归档到 [`../archive/dpo-pref-align/README.md`](../archive/dpo-pref-align/README.md)，**不要在此目录继续旧设计**。
- 归档说明见 [`../archive/README.md`](../archive/README.md)。

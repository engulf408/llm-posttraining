# 项目 2.0 代码骨架（project2-posttrain）

> **状态（2026-11-28）：P0 本地完成（真实数据 A–H/A6/A6′、1.7B 前向；唯一缺口 LiveMathBench 200 gated）；未租卡、未跑正式训练。**
> 建立：2026-11-28（架构重排）；执行依据：`docs/design/current/` 的 4 份冻结设计（见 `docs/design/FROZEN.md`）。
> P0 结果：`reports/P0.md`；数据卡：`data/DATA_CARD.md`；单测 200 passed；0.6B LoRA/QLoRA/DPO/GRPO-toy/PPO-toy 冒烟通过。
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

## 4. P0 术语/编号约定（冻结期登记；不修改设计）

> 依据：`docs/architecture/项目架构审查_v1.md` §8 D1–D8。
> 原则：**新文件/配置/报告一律用本表命名**；引用冻结设计或历史文档时保留其原文，并用括号注明旧名；本表不改变任何设计内容。

### 4.1 阶段 vs 预算编号（D1）

| 用途 | P0 约定 | 映射（冻结设计原文） |
|---|---|---|
| 阶段 | **S0–S6** | S0=P0 数据/verifier；S1=Phase A（0.6B SFT + D1）；S2=selection+N1；S3=0.6B Phase B；S4=1.7B DPO/GRPO；S5=评测；S6=报告/审计 |
| 预算行 | **BUD-*** | BUD-DATA、BUD-SFT06、BUD-SFT17、BUD-RL06、BUD-RL17、BUD-EVAL、BUD-N1、BUD-SEED、BUD-TUNE |
| 文件名 | `stage{N}_*.py` / `bud_*.yaml` | 不再用裸 `P1–P5` / `P0–P6` 作为文件名 |

### 4.2 实验臂命名（D2）

| 类别 | P0 约定 | 说明 |
|---|---|---|
| SFT | `SFT-A0`（基座，只评测）、`SFT-A1/A2/A3/A4/A6/A6′`、`SFT-D1` | **1.7B SFT 一律写 `SFT-D1`**；不再用 `C1` 表示 1.7B（v0.5.3 旧名） |
| 0.6B RL | `RL-D`、`RL-G`、`RL-P`、`RL-BC` | D=DPO、G=GRPO、P=PPO、BC=行为克隆 |
| 1.7B RL | `RL-D1-DPO`、`RL-D1-GRPO` | 不做 1.7B PPO/BC |
| Phase C | `PC-C0/C1/C2/C3/BC/C1′/BC-AI` | 仅 Tier-2；`C1` 只指 Phase C 臂，不指 1.7B |
| 学生约束 | `C1-约束` | 指"仅 PEFT+标准 RLHF"的约束，不指实验臂 |
| 调参组 | `TUNE-G`（SFT 200 条）、`TUNE-H`（RLHF 150 prompt） | 不再用裸 `G/H` 指数据组 |

### 4.3 数据组命名（D3）

| 数据线 | P0 全名 | 说明 |
|---|---|---|
| 数学主线 | `MATH-TRAIN`、`MATH-RLHF-TRAIN`、`MATH-SELDEV`、`MATH-RLHFDEV`、`MATH-TEST`、`MATH-PPL` | 对应 v0.5.3 的五路切分 |
| 调参 | `TUNE-G`、`TUNE-H` | G 不进训练；H 不进训练/N1/评测 |
| Phase C（若做） | `HELP-A` … `HELP-G`、`HELP-TEST` | 与数学线独立，不混用字母 |
| 断言 | `A–H` 仅作为"八组互斥"的集合称呼 | `DATA_CARD` 写全名；代码变量用 `MATH_*` / `TUNE_*` |

### 4.4 Phase C 预算（D4）

- 当前 B3c 软上限 **116h**；Phase C **不在 B3c 预算内**，旧 v0.5.3 的 80h 路径数字**不再引用**；
- 若未来要做 Phase C：先写 `PhaseC × B3c 预算对齐` 短文档并审计，再执行；P0 不实现 Phase C 代码。

### 4.5 A0 基座（D5）

- `SFT-A0` 为**只评测、不训练**的基座参照（0 GPU 训练预算）；
- P0/报告必须给 base 在 `MATH-SELDEV`/`MATH-RLHFDEV` 的 pass@1；若未评测，报告写"基座未评测"，且不得写"相对基座提升"。

### 4.6 DATA_CARD 字段并集（D6）

P0 建卡至少包含：
`repo_id`、`revision_commit`、`license`、`raw_sha256`、`split_script+seed`、`hash_intersection_report`、`row_counts`、`length_distribution`、`prompt_source`、`response_source`、`TUNE-G/H` 来源与排除声明；
若未来做 Phase C，再加 `judge_model/version/prompt/temperature/seed`、`cost_cap`。

### 4.7 Phase C 章节顺序（D7）

- Phase C v1.6 的 §1.8–§1.10 在 Part 2 之后，**引用时用章节标题**（如"Phase C §v1.5–v1.6 修订表"），不依赖编号；
- 阅读顺序以 `docs/00_index.md` 为准；P0 不引用 Phase C 代码。

### 4.8 历史审计记录（D8）

- 历史报告 `reviews/eval_20261127-2335_phaseC_architecture_v16.md` 记录的"v1.6 文件不存在/被覆盖"是**文件落地故障**，不是设计否决；
- v1.6 后续已由 task-14 复审通过；引用时以 `reviews/INDEX.md` 备注为准，**不引用旧判定的结论**。

---

## 5. 当前不做的事（暂停期约束）

1. 不下载大数据集、不租卡、不跑 GPU 训练/评测；
2. 不提前写实验代码（待用户解除暂停 + P0 明确后按设计实现）；
3. 不改冻结设计（改动须走 `docs/design/FROZEN.md` §4 流程）；
4. 不在本目录放实验结果占位数字（防"未出结果先写结果"，见 `docs/interview/面试防守_联合评估_v1.md` R1）。

## 6. 旧项目去向

- 旧 DPO 设计稿（v0.3，已被项目 2.0 v0.5+ 取代）已归档到 [`../archive/dpo-pref-align/README.md`](../archive/dpo-pref-align/README.md)，**不要在此目录继续旧设计**。
- 归档说明见 [`../archive/README.md`](../archive/README.md)。

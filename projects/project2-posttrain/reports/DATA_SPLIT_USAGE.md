# 数据集切分与实验使用表（v2.3.9 full，canonical v3）

> 命名规范：`docs/design/DATA_NAMING.md`；机器可读 alias：`data/data_aliases.json`。  
> 物理文件名仍保留 legacy 名；本表统一用 canonical v3。

## 1. 数据组

| Canonical v3 | Legacy | 行数 | 来源 | 角色 | 本轮 full 用途 |
|---|---|---:|---|---|---|
| `D-SFT-TRAIN-A` | A | 10,900 | OT3 math | SFT 主训练 | 训练 A2 LoRA r64 |
| `D-SFT-TRAIN-A6` | A6 | 7,473 | GSM8K train | SFT 数据量对照 | 不用于当前 RL |
| `D-SFT-TRAIN-A6P` | A6p | 1,599 | A 的 token 对齐子采样 | SFT token 对照 | 不用于当前 RL |
| `D-SFT-TUNE-G` | G | 200 | OT3 math 留出 | SFT lr 调参 | 不进训练/评测 |
| `D-RL-TRAIN-B` | B | 5,000 | DeepMath | RL prompt 候选池 | 只作 BBAND 候选 |
| `D-RL-TRAIN-BBAND` | B_band | 481 | B 过滤，A2 pass_rate 0.2–0.8 | RL 训练分布 | GRPO/PPO/DAPO full；gate |
| `D-RL-PAIRS-BBAND` | DPO pairs | 503 | BBAND 偏好对 | DPO 离线数据 | DPO full |
| `D-RL-TUNE-H` | H | 150 | DeepMath 留出 | RL lr 调参 | 不进 full |
| `D-SFT-DEV-C` | C | 300 | DeepMath held-out | SFT selection dev | SFT 选型 |
| `D-RL-DEV-D` | D | 300 | DeepMath 200 + MATH 100 | RLHF dev 父组 | 划分 D1/D2 |
| `D-RL-DEV-D1` | D1 | 150 | D 的子集 | RL dev / gate | gate；DPO dev/早停 |
| `D-GEN-DEV-D2` | D2 | 150 | D 的子集 | 通用对照 dev | 当前 full 主表不用 |
| `D-EVAL-TEST-E` | E | 2,519 | GSM8K test + MATH-500 + GSM-Symbolic + LiveMathBench | 最终 test | **只评一次**；primary |
| `D-EVAL-TEST-EGSM8K` | E_gsm8k | 1,319 | GSM8K test | E 子集 | E once |
| `D-EVAL-TEST-EMATH500` | E_math500 | 500 | MATH-500 | E 子集 | E once |
| `D-EVAL-TEST-EGSMSYM` | E_gsmsymbolic | 500 | GSM-Symbolic | E 子集 | E once |
| `D-EVAL-TEST-ELIVEMATH` | E_livemathbench | 200 | LiveMathBench | E 子集 | E once |
| `D-PPL-EVAL-F` | F | 2,000 | Wikipedia-zh | PPL | E 时附带 |
| `D-BIZ-CAL-K12` | K12 | 200 | GSM8K train 代理 | 业务阈值校准 | abstention/K12 待跑 |
| `D-BIZ-TEST-EBUSINESS` | E_business | 500 | 业务代理 | coverage/risk | abstention 待跑 |

## 2. 派生/子集关系

```text
D-SFT-TRAIN-A6P ⊂ D-SFT-TRAIN-A
D-RL-TRAIN-BBAND ⊂ D-RL-TRAIN-B
D-RL-PAIRS-BBAND derived from BBAND prompts（503 pairs，不是行子集）
D-RL-DEV-D1 / D-GEN-DEV-D2 ⊂ D-RL-DEV-D，且 D1∩D2=0
D-EVAL-TEST-* ⊂ D-EVAL-TEST-E
D-BIZ-TEST-EBUSINESS ⊂ D-EVAL-TEST-EGSM8K
D-BIZ-CAL-K12 ⊂ D-SFT-TRAIN-A6
```

## 3. 关键重叠声明

| 对 | 交集 | 含义 |
|---|---:|---|
| `D-BIZ-CAL-K12` ∩ `D-SFT-TRAIN-A6` | 200/200 | K12 是 A6 子集，**对 A6 不是 held-out**；业务表排除 A6 |
| `D-BIZ-TEST-EBUSINESS` ∩ `D-EVAL-TEST-EGSM8K` | 500/500 | E_business 是 E-GSM8K 的业务视图，**不是第二个 test**；E 只评一次 |
| `D-RL-DEV-D1` ∩ `D-GEN-DEV-D2` | 0 | D1/D2 互斥 |

## 4. 当前 full 方法使用

| 方法 | 训练数据 | 选型/早停 | 主评测 |
|---|---|---|---|
| SFT A2 | `D-SFT-TRAIN-A` | `D-SFT-DEV-C` | `D-EVAL-TEST-E` |
| BC | 旧 P3 adapter 复用 | 不重训 | `D-EVAL-TEST-E` |
| DPO | `D-RL-PAIRS-BBAND` 503 | `D-RL-DEV-D1` dev best | `D-EVAL-TEST-E` |
| PPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-EVAL-TEST-E` |
| GRPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-EVAL-TEST-E` |
| GRPO+KL0 | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-EVAL-TEST-E`（仅 s42） |
| DS control | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-EVAL-TEST-E`（仅 s42） |
| DAPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-EVAL-TEST-E` |
| DAPO LOO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | GSM8K + MATH-500（诊断） |

## 5. 重要边界

```text
D-RL-TRAIN-BBAND 是 A2 特定难度带，结论不外推到 D-RL-TRAIN-B 全池
D-*DEV* 是 dev，不是最终 test
D-EVAL-TEST-E* 只评一次；不能用于调参/选 checkpoint
D-SFT-TUNE-G / D-RL-TUNE-H 只调参，不进 full
D-BIZ-* 是 GSM8K 代理，不是线上用户数据
LOO 用 GSM8K/MATH-500 诊断，不能替代 E primary
```

## 6. 一句话

> **A 训 SFT，BBAND 训 RL，DPO pairs 来自 BBAND，C/D1 只做选择/早停，E 只在最后评一次；K12⊂A6、E_business⊂E 已显式声明。**


## 6. Post-full secondary（completed，不替代 E primary）

| Canonical | Legacy | 行数 | 用途 | 状态 |
|---|---|---:|---|---|
| `D-RL-EVAL-BHOLDOUTCAND` | B_holdout_candidates | 800 | 从 B\B_band 抽的候选 | completed；候选池 |
| `D-RL-EVAL-BHOLDOUT` | B_band_holdout | 204 | held-out 难度带诊断 | completed；DAPO s42 1 timeout；描述性 |
| `D-EVAL-TEST-EMATH500` | E_math500 | 500 | pass@k secondary | 只用 E-MATH500；E pass@1 仍只评一次 |

补充：

```text
B_band_holdout 已用完：204 条，来自 B\B_band 候选，不与 B_band 训练 prompt 重叠；结果 JSON 在 final_results_20261207；
pass@k 只作 secondary，不能用于选 checkpoint/阈值。
旧 dpo_pairs_06b.jsonl（2655）deprecated，不用于 v2.3.9 full。
13-gram 污染检查见 data/DATA_CARD.md（A&E 9 个近重复低于警告线）。
```


## 7. 权威 root

```text
authoritative root = /workspace/project2-posttrain/data/processed
```

D1/D2/K12 的本地文件可能 stale，manifest 标 server_only；最终以 server `PASS[SCHEMA+FILES]` 为准。

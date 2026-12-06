# 数据集切分与实验使用表（v2.3.9 full，canonical 命名）

> 命名规范：`docs/design/DATA_NAMING.md`。  
> 物理文件名仍保留 legacy 名；本表统一用 canonical 名，括号内为 legacy alias。

## 1. 数据组

| Canonical | Legacy | 行数 | 来源 | 角色 | 本轮 full 用途 |
|---|---|---:|---|---|---|
| `D-SFT-TRAIN-A` | A | 10,900 | OT3 math | SFT 主池 | 训练 A2 LoRA r64 |
| `D-SFT-TRAIN-A6` | A6 | 7,473 | GSM8K train | SFT 数据量对照 | 不用于当前 RL |
| `D-SFT-TRAIN-A6P` | A6′ | 1,599 | A 子采样，token 对齐 | SFT token 对照 | 不用于当前 RL |
| `D-SFT-TUNE-G` | G | 200 | OT3 math 留出 | SFT lr 调参 | 不进训练/评测 |
| `D-RL-TRAIN-B` | B | 5,000 | DeepMath | RL prompt 候选池 | 只作 B_band 候选 |
| `D-RL-TRAIN-BBAND` | B_band | 481 | B 过滤，A2 pass_rate 0.2–0.8 | RL 训练分布 | GRPO/PPO/DAPO full；gate |
| `D-RL-PAIRS-BBAND` | DPO pairs | 503 | B_band 偏好对 | DPO 离线数据 | DPO full |
| `D-RL-TUNE-H` | H | 150 | DeepMath 留出 | RL lr 调参 | 不进 full |
| `D-DEV-SFT-C` | C | 300 | DeepMath held-out | SFT selection dev | SFT 选型 |
| `D-DEV-RL-D1` | D1 | 150 | D 子集 | RL dev / gate | gate；DPO dev/早停 |
| `D-DEV-GEN-D2` | D2 | 150 | D 子集 | 通用对照 dev | 当前 full 主表不用 |
| `D-TEST-E` | E | 2,519 | GSM8K test + MATH-500 + GSM-Symbolic + LiveMathBench | 最终 test | **只评一次**；primary |
| `D-TEST-E-GSM8K` | E_gsm8k | 1,319 | GSM8K test | E 子集 | E once |
| `D-TEST-E-MATH500` | E_math500 | 500 | MATH-500 | E 子集 | E once |
| `D-TEST-E-GSMSYM` | E_gsmsymbolic | 500 | GSM-Symbolic | E 子集 | E once |
| `D-TEST-E-LIVEMATH` | E_livemathbench | 200 | LiveMathBench | E 子集 | E once |
| `D-PPL-F` | F | 2,000 | Wikipedia-zh | PPL | E 时附带 |
| `D-BIZ-CAL-K12` | K12 | 200 | GSM8K train 代理 | 业务阈值校准 | abstention/K12 待跑 |
| `D-BIZ-TEST-500` | E_business | 500 | 业务代理 | coverage/risk | abstention 待跑 |

## 2. 切分原则

```text
A/B/C/D/H/E 题级互斥
D1/D2 是 D 的子集，D1∩D2=0
E 绝不进入训练/选型/阈值
C 只做 SFT 选型
D1 只做 RL dev/早停
E 只在 full 结束后评一次
```

题级交集检查：A/B/C/D/H/E 两两为 0；13-gram 污染检查低于警告线。

## 3. 当前 full 方法使用

| 方法 | 训练数据 | 选型/早停 | 主评测 |
|---|---|---|---|
| SFT A2 | `D-SFT-TRAIN-A` | `D-DEV-SFT-C` | `D-TEST-E` |
| BC | 旧 P3 adapter 复用 | 不重训 | `D-TEST-E` |
| DPO | `D-RL-PAIRS-BBAND` 503 | `D-DEV-RL-D1` dev best | `D-TEST-E` |
| PPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-TEST-E` |
| GRPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-TEST-E` |
| GRPO+KL0 | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-TEST-E`（仅 s42） |
| DS control | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-TEST-E`（仅 s42） |
| DAPO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | `D-TEST-E` |
| DAPO LOO | `D-RL-TRAIN-BBAND` 481 | 无 D1 best | GSM8K + MATH-500（诊断） |

## 4. 重要边界

```text
D-RL-TRAIN-BBAND 是 A2 特定难度带，结论不外推到 D-RL-TRAIN-B 全池
D-DEV-* 是 dev，不是最终 test
D-TEST-E* 只评一次；不能用于调参/选 checkpoint
D-SFT-TUNE-G / D-RL-TUNE-H 只调参，不进 full
D-BIZ-* 是 GSM8K 代理，不是线上用户数据
LOO 用 GSM8K/MATH-500 诊断，不能替代 E primary
```

## 5. 一句话

> **A 训 SFT，B_band 训 RL，DPO pairs 来自 B_band，C/D1 只做选择/早停，E 只在最后评一次；canonical 名见 `DATA_NAMING.md`。**

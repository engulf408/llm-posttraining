# 数据集切分与实验使用表（v2.3.9 full）

> 目标：说明每个 split 的角色、行数、是否进入训练/评测，以及本轮 full 的实际使用。

## 1. 数据组

| 组 | 行数 | 来源 | 角色 | 本轮 full 用途 |
|---|---:|---|---|---|
| A | 10,900 | OT3 math | SFT 主池 | 训练 A2 LoRA r64（SFT 起点） |
| A6 | 7,473 | GSM8K train | SFT 数据量对照 | 不用于当前 RL 主实验 |
| A6′ | 1,599 | A 子采样，token 对齐 A6 | SFT token 对照 | 不用于当前 RL 主实验 |
| G | 200 | OT3 math 留出 | SFT lr 调参 | 不进入训练/评测 |
| B | 5,000 | DeepMath | RL prompt 池 | 只作为 B_band 的候选池 |
| **B_band** | **481** | B 过滤，A2 pass_rate 0.2–0.8 | RL 训练分布 | GRPO/PPO/DAPO full 训练；gate |
| DPO pairs | 503 | B_band 过滤后的偏好对 | DPO 离线数据 | DPO full（与 PPO/GRPO/DAPO 同分布） |
| C | 300 | DeepMath held-out | SFT selection dev | SFT 选型；不用于 RL 主结论 |
| D | 300 | DeepMath 200 + MATH-train 100 | RLHF dev | 划分为 D1/D2 |
| D1 | 150 | D 的子集 | RL dev / gate | gate 评测；DPO dev/早停 |
| D2 | 150 | D 的子集 | 通用对照 dev | 当前 full 主表不使用 |
| H | 150 | DeepMath 留出 | RL lr 调参 | 不进入 full |
| E | 2,519 | GSM8K test 1319 + MATH-500 500 + GSM-Symbolic 500 + LiveMathBench 200 | 最终 test | **只评一次**；primary |
| F | 2,000 | Wikipedia-zh | PPL | E 评测时附带 PPL |
| K12 | 200 | GSM8K train 代理 | 业务阈值校准 | abstention/K12（待跑） |
| E_business | 500 | 业务代理 | 业务 coverage/risk | abstention（待跑） |

## 2. 切分原则

```text
A/B/C/D/H/E 题级互斥
D1/D2 是 D 的子集，D1∩D2=0
E 绝不进入训练/选型/阈值
C 用于 SFT 选型
D1 用于 RL dev/早停
E 只在 full 结束后评一次
```

题级交集检查：A/B/C/D/H/E 两两为 0；13-gram 污染检查低于警告线。

## 3. 本轮方法用哪些数据

| 方法 | 训练数据 | 选型/早停 | 主评测 |
|---|---|---|---|
| SFT A2 | A | C | E（只评一次） |
| BC | 旧 P3 adapter 复用 | 不重训 | E |
| DPO | DPO pairs 503（B_band） | D1 dev best | E |
| PPO | B_band 481 | 无 D1 best | E |
| GRPO | B_band 481 | 无 D1 best | E |
| GRPO+KL0 | B_band 481 | 无 D1 best | E（控制臂 s42） |
| GRPO+DS control | B_band 481 | 无 D1 best | E（控制臂 s42） |
| DAPO | B_band 481 | 无 D1 best | E |
| DAPO LOO | B_band 481 | 无 D1 best | GSM8K + MATH-500（诊断） |

## 4. 重要边界

```text
C/D1 是 dev，不是最终 test
E 只评一次；不能用于调参/选 checkpoint
G/H 只调参，不进 full
K12/E_business 是业务代理，不是线上用户数据
B_band 是 A2 特定模型过滤出的难度带，结论不外推到全 B
LOO 用 GSM8K/MATH-500 诊断，不能替代 E primary
```

## 5. 一句话

> **A 训 SFT，B_band 训 RL，DPO pairs 来自 B_band，C/D1 只做选择/早停，E 只在最后评一次；这正是为了避免 E 泄漏、dev 选择和分布混杂。**

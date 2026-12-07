# 已跑完实验结果与数据集（2026-12-06）

> 范围：项目 2 SFT 多 seed + v2.3.9 full（gate/E/训练/LOO）。  
> 数据命名：canonical v3，见 `docs/design/DATA_NAMING.md`。  
> E 只评一次；PPO invalid；abstention 未完成；B_band held-out/pass@k 运行中。

## 1. 数据集与用途

| Canonical | Legacy | 行数 | 用途 | 状态 |
|---|---|---:|---|---|
| `D-SFT-TRAIN-A` | A | 10,900 | A2 SFT 训练 | 已用 |
| `D-SFT-TRAIN-A6` | A6 | 7,473 | SFT 数据量对照 | 已用 |
| `D-SFT-TRAIN-A6P` | A6p | 1,599 | SFT token 对齐对照 | 已用 |
| `D-SFT-TUNE-G` | G | 200 | SFT lr 调参 | 已用 |
| `D-RL-TRAIN-B` | B | 5,000 | RL prompt 候选池 | 已用 |
| `D-RL-TRAIN-BBAND` | B_band | 481 | RL 训练分布 | 已用 |
| `D-RL-PAIRS-BBAND` | DPO pairs | 503 | DPO 离线偏好对 | 已用 |
| `D-RL-TUNE-H` | H | 150 | RL lr 调参 | 已用 |
| `D-SFT-DEV-C` | C | 300 | SFT selection dev | 已用 |
| `D-RL-DEV-D` | D | 300 | RLHF dev 父组 | 已用 |
| `D-RL-DEV-D1` | D1 | 150 | gate / DPO dev | 已用 |
| `D-GEN-DEV-D2` | D2 | 150 | 通用 dev | 已用 |
| `D-EVAL-TEST-E` | E | 2,519 | 最终 test，只评一次 | 已用 |
| `D-EVAL-TEST-EGSM8K` | E_gsm8k | 1,319 | E 子集 | 已用 |
| `D-EVAL-TEST-EMATH500` | E_math500 | 500 | E 子集 / pass@k secondary | E 已用；pass@k 运行中 |
| `D-EVAL-TEST-EGSMSYM` | E_gsmsymbolic | 500 | E 子集 | 已用 |
| `D-EVAL-TEST-ELIVEMATH` | E_livemathbench | 200 | E 子集 | 已用 |
| `D-PPL-EVAL-F` | F | 2,000 | PPL | 已用 |
| `D-BIZ-CAL-K12` | K12 | 200 | 业务阈值校准 | 未完成 |
| `D-BIZ-TEST-EBUSINESS` | E_business | 500 | 业务 coverage/risk | 未完成 |
| `D-RL-EVAL-BHOLDOUTCAND` | B_holdout_candidates | 800 | held-out 候选 | 运行中 |
| `D-RL-EVAL-BHOLDOUT` | B_band_holdout | tbd | held-out 诊断 | 运行中 |

## 2. SFT 多 seed（P5 四 benchmark）

| 配置 | GSM8K | MATH-500 | GSM-Symbolic | LiveMathBench | macro |
|---|---:|---:|---:|---:|---:|
| A2 0.6B LoRA r64 | 61.18% | 32.10% | 57.50% | 6.50% | **39.32%** |
| A3 0.6B DoRA r16 | 60.58% | 32.60% | 55.30% | 7.75% | **39.06%** |
| D1 1.7B LoRA r16 | 77.41% | 49.00% | 75.60% | 10.50% | **53.13%** |

结论：

```text
A2 vs A3 宏平均 39.32% vs 39.06%，差 0.26pp
未观察到稳定差异
A2 选为 RL 起点
D1 1.7B 只作规模边界
```

C dev 14/14；A6 GSM8K 53.68%/52.92%，F PPL 20.25。

## 3. Gate v2.3.8（D1 n=150，46/0 PASS）

| 方法 | D1 pass@1 | format |
|---|---:|---:|
| SFT A2 | 17.33% | 64.67% |
| DPO best | 16.00% | 64.00% |
| GRPO | 20.00% | 72.00% |
| PPO | 18.00% | 55.33% |
| DAPO | **22.00%** | **73.33%** |

> gate 仅链路验证；单 seed、40–50 步，不能作方法结论。

## 4. Full E（四 benchmark，E once）

| Arm | seed | GSM8K | GSM-Sym | LiveMath | MATH-500 | macro |
|---|---:|---:|---:|---:|---:|---:|
| SFT A2 | 42 | 62.09% | 55.00% | 6.50% | 35.00% | 39.65% |
| BC | 42 | 60.96% | 54.40% | 7.00% | 36.40% | 39.69% |
| DPO | 42 | 62.32% | 57.60% | 8.50% | 34.60% | 40.75% |
| DPO | 43 | 62.70% | 54.20% | 8.00% | 34.20% | 39.77% |
| GRPO | 42 | 63.23% | 58.00% | 7.00% | 34.40% | 40.66% |
| GRPO | 43 | 63.53% | 56.00% | 5.00% | 37.80% | 40.58% |
| GRPO + KL0 | 42 | 62.32% | 55.80% | 8.00% | 36.40% | 40.63% |
| DS control | 42 | 64.44% | 56.00% | 7.50% | 34.80% | 40.69% |
| DAPO | 42 | 63.31% | 57.60% | 8.00% | 34.80% | 40.93% |
| DAPO | 43 | 63.23% | 56.20% | 7.00% | 36.60% | 40.76% |
| PPO | 42/43 | — | — | — | — | invalid（不评） |

## 5. 主比较（paired macro）

| 对比 | 差值 | 95% CI | 判定 |
|---|---:|---:|---|
| GRPO − DAPO, s42 | -0.269pp（DAPO 高 0.269pp） | [-1.844, +1.327] | 不显著 |
| GRPO − DAPO, s43 | -0.174pp（DAPO 高 0.174pp） | [-1.852, +1.418] | 不显著 |
| **GRPO − DAPO, 2seed** | **-0.222pp（DAPO 高 0.222pp）** | 两 seed CI 均跨 0 | **不显著** |
| DAPO vs SFT | +1.278pp | [-0.319, +2.881] | 不显著 |
| GRPO vs SFT | +1.009pp | [-0.603, +2.650] | 不显著 |

结论：

```text
DAPO 未显著优于 GRPO
DAPO vs SFT 只有方向性 +1.28pp，不显著
```

## 6. DAPO LOO（GSM8K/MATH-500，1 seed，诊断）

| Arm | GSM8K | MATH-500 |
|---|---:|---:|
| 完整 DAPO s42（E 参考） | 63.31% | 34.80% |
| no_ds | 61.71% | 32.20% |
| no_clip_high | 62.32% | 34.40% |
| no_token_level | 58.61% | 36.20% |
| no_overlong | 63.99% | 35.20% |

重要 caveat：

```text
LOO 只在 GSM8K + MATH-500 两 benchmark 评测
与完整 DAPO 的 E 主表不是同一评测表
LOO MATH-500 与完整 DAPO 同量级；GSM8K 上 no_token/no_ds 有方向性下降，但单 seed
不得据此写“机制显著有效”
```

## 7. 训练记录（已完成）

| Arm | steps | reward | EOS last20 | trunc last20 | KL | 状态 |
|---|---:|---:|---:|---:|---:|---|
| DPO s42 | 62（早停） | — | — | — | — | best_dev .2133 |
| DPO s43 | 62（早停） | — | — | — | — | best_dev .2533 |
| GRPO s42 | 250 | .4550 | .931 | .069 | .0042 | 完成 |
| GRPO s43 | 250 | — | .869 | .131 | .0083 | 完成 |
| GRPO + KL0 s42 | 250 | .4695 | .919 | .081 | 0 | 完成 |
| DS control s42 | 250 | — | — | — | — | 完成 |
| DAPO s42 | 250 | .4476 | .975 | .025 | 0 | 完成 |
| DAPO s43 | 250 | .4549 | .931 | .069 | 0 | 完成 |
| PPO s42 | 500 | ≈0 | 0 | 1.0 | .7296 | invalid |
| PPO s43 | 312（挂死） | ≈0 | 0 | 1.0 | .636 | invalid |

## 8. 尚未完成

```text
abstention/K12：脚本参数错误（--dump-rows 不识别），未完成
B_band held-out：构建中
pass@k：排队中
最终 full 报告/最终 sign-off：未完成
```

## 9. 边界

```text
E 只评一次
不跑 vLLM / pass@8
PPO invalid，不进方法结论
DAPO LOO 仅机制诊断
K12/E_business 是 GSM8K 代理
DAPO 不显著优于 GRPO（Δ=GRPO−DAPO -0.22pp）
```

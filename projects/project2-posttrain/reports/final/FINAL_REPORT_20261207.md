# 项目 2 最终技术报告（2026-12-07）

## 0. 摘要

本项目完成了一条完整的后训练实验链：

```text
SFT/PEFT 选型
→ DPO/PPO/GRPO/DAPO
→ gate/full
→ E 一次评测
→ held-out / pass@k / abstention / 1.7B 补充
```

主结论：

```text
DAPO 没有显著优于 GRPO
DAPO vs SFT 只有 +1.28pp 方向性，不显著
RL 在 B_band held-out 有提升，但没有迁移到 E
```

**不建议将 DAPO 或本轮 RL 方案上线。**

## 1. 问题

```text
1. 0.6B SFT 起点选 A2 还是 A3？
2. DAPO 是否优于 DPO/PPO/GRPO？
3. RL 能否改善 K12 业务风险—覆盖？
```

## 2. 设计与数据

- SFT：`D-SFT-TRAIN-A` 10,900；A2 LoRA r64。
- RL：`D-RL-TRAIN-BBAND` 481；DPO pairs 503。
- dev：C、D1；E 只评一次。
- 数据题级互斥；E 不进入训练/选型/阈值。
- 命名/alias/重叠：`docs/design/DATA_NAMING.md`。

## 3. E 主结果

| Arm | macro pass@1 |
|---|---:|
| SFT | 39.65% |
| BC | 39.69% |
| DPO | 40.26% |
| GRPO | 40.62% |
| KL0 | 40.63% |
| DS control | 40.69% |
| DAPO | 40.84% |

| 对比 | 差值 | 95% CI | 判定 |
|---|---:|---:|---|
| GRPO − DAPO, 2seed | -0.22pp（DAPO 高 0.22pp） | 两 seed 跨 0 | 不显著 |
| DAPO vs SFT | +1.28pp | [-0.32,+2.88] | 不显著 |
| GRPO vs SFT | +1.01pp | [-0.60,+2.65] | 不显著 |

```text
MDE = 1.5pp
DAPO vs SFT 的方向性效应低于 MDE
```

## 4. 补充实验

### 4.1 B_band held-out（204 条）

```text
SFT   18.63%
GRPO  21.81%
DAPO  24.26%
```

DAPO s42 有 1 条 verifier timeout，按错误计入。

### 4.2 pass@k（E_math500 前 250 条）

```text
       pass@1  pass@4  pass@8
SFT     28.25%   49.50%   58.00%
GRPO    30.30%   50.95%   60.00%
DAPO    29.53%   50.55%   59.20%
```

### 4.3 abstention

```text
       coverage  wrong-accept
SFT      50.0%       6.4%
GRPO     55.4%       6.5%
DAPO     52.0%       8.5%
```

### 4.4 1.7B scale

```text
SFT   49.80%
GRPO  51.00%
DAPO  52.40%
```

边界：100 步 / group_size 4 / 单 seed / E_math500 only。

## 5. 解释

```text
1. 统计：E 效应低于 MDE，CI 跨 0
2. 迁移：B_band 有提升，E 没有
3. 采样：pass@k 没有稳定优势
4. 业务：abstention 风险—覆盖更差
5. 容量：1.7B 只有方向性，不能证明容量是唯一原因
```

## 6. 失败分析

- PPO s42：EOS=0/trunc=1，早停后继续到 500，protocol deviation。
- PPO s43：step 312 后挂死，kill 后 resume 跳过 PPO。
- PPO 标记 invalid，不进方法结论；不写“PPO 方法失败”。

## 7. 结论

```text
SFT 选 A2
DAPO 未显著优于 GRPO
DAPO vs SFT 只有方向性 +1.28pp
RL 在 B_band 分布内有适配收益，但未迁移到 E
不建议上线 DAPO / RL 方案
```

## 8. 复现

见 `repro/README.md`；结果 JSON 见 `reviews/evidence/final_results_20261207/`。


## 9. DAPO LOO（修正后，1 seed 诊断）

| Arm | GSM8K | MATH-500 |
|---|---:|---:|
| 完整 DAPO s42（E_math500 正确值） | 63.31% | 34.80% |
| no_ds | 61.71% | 32.20% |
| no_clip_high | 62.32% | 34.40% |
| no_token_level | 58.61% | 36.20% |
| no_overlong | 63.99% | 35.20% |

结论：

```text
LOO MATH-500 与完整 DAPO 同量级（32–36 vs 34.8），不存在“MATH 差距异常大”
GSM8K 上 no_token_level -4.7pp、no_ds -1.6pp 是方向性下降
单 seed，不能写机制显著；RQ2 只能写“未观察到可归因的稳定机制贡献”
```

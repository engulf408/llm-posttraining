# 项目 2 最终结果汇总（2026-12-07）

> 状态：所有训练/评测已完成；GPU 已空闲。服务器为容器且无 systemd，内部 shutdown/poweroff 失败；当前 SSH 已不可达，实际实例状态以 Compshare 控制台为准。  
> E 只评一次；以下补充实验均为 secondary/diagnostic，不改变 E primary。

## 1. E 主结果（0.6B）

| Arm | macro pass@1 |
|---|---:|
| SFT A2 | 39.65% |
| BC | 39.69% |
| DPO | 40.26% |
| GRPO | 40.62% |
| KL0 | 40.63% |
| DS control | 40.69% |
| DAPO | 40.84% |

主比较：

```text
Δ=GRPO−DAPO, 2seed = -0.22pp（DAPO 高 0.22pp），CI 跨 0，不显著
DAPO vs SFT = +1.28pp，CI [-0.32,+2.88]，不显著
GRPO vs SFT = +1.01pp，CI [-0.60,+2.65]，不显著
```

结论：

> **DAPO 没有显著优于 GRPO；DAPO vs SFT 只有方向性 +1.28pp，不显著。**

## 2. B_band held-out（204 条完整）

| Arm | pass@1 | verify_timeout |
|---|---:|---:|
| SFT | 18.63% | 0 |
| GRPO s42 | 21.57% | 0 |
| GRPO s43 | 22.06% | 0 |
| DAPO s42 | 22.06% | 1 |
| DAPO s43 | 26.47% | 0 |

2seed 均值：

```text
SFT        18.63%
GRPO       21.81%
DAPO       24.26%
```

解释：

> **RL 在 B_band 训练分布内有描述性提升；没有迁移到 E。**

DAPO s42 的 1 条 verify_timeout 按错误计入；排除后约 45/203=22.17%，不改变量级。

## 3. pass@k（E_math500 前 250 条，secondary）

| Arm | pass@1 | pass@4 | pass@8 |
|---|---:|---:|---:|
| SFT | 28.25% | 49.50% | 58.00% |
| GRPO 2seed mean | 30.30% | 50.95% | 60.00% |
| DAPO 2seed mean | 29.53% | 50.55% | 59.20% |

结论：

```text
DAPO 没有在 pass@1/4/8 上稳定优于 GRPO
pass@8 均值 DAPO 59.2% < GRPO 60.0%
```

## 4. Abstention（K12 校准 5% 风险 → E_business）

| Arm | eval coverage | selective acc | wrong-accept |
|---|---:|---:|---:|
| SFT | 50.0% | 93.6% | 6.4% |
| GRPO | 55.4% | 93.5% | 6.5% |
| DAPO | 52.0% | 91.5% | 8.5% |

结论：

```text
GRPO coverage 最高
DAPO wrong-accept 最差
DAPO 没有改善风险—覆盖
```

边界：K12 对 A6 非 held-out；E_business ⊂ E_GSM8K，不是第二 test。

## 5. 1.7B 最小 scale check

| Arm | E_math500 pass@1 | format |
|---|---:|---:|
| 1.7B SFT | 49.80% | 76.0% |
| 1.7B GRPO | 51.00% | 80.6% |
| 1.7B DAPO | 52.40% | 83.4% |

差值：

```text
1.7B DAPO vs GRPO = +1.4pp
1.7B DAPO vs SFT  = +2.6pp
```

边界：

```text
100 步 / group_size 4 / 单 seed / E_math500 only
不是显著性检验，不是 7B 外推
0.6B DAPO E_math500 34.8%，低于 1.7B DAPO 52.4%
```

结论：

> **1.7B DAPO 方向性高于 GRPO/SFT，且高于 0.6B DAPO 的 34.8%；但 100 步/单 seed/E_math500 only，不能证明“0.6B null 是容量导致”，也不能说容量已排除。**

## 5b. DAPO LOO（修正后）

| Arm | GSM8K | MATH-500 |
|---|---:|---:|
| 完整 DAPO s42 | 63.31% | 34.80% |
| no_ds | 61.71% | 32.20% |
| no_clip_high | 62.32% | 34.40% |
| no_token_level | 58.61% | 36.20% |
| no_overlong | 63.99% | 35.20% |

```text
LOO MATH-500 与完整 DAPO 同量级；GSM8K 上 no_token/no_ds 方向性下降；单 seed，不写机制显著。
```

## 6. 最终判断

```text
E primary：DAPO 不显著优于 GRPO（Δ=GRPO−DAPO -0.22pp）
B_band held-out：DAPO > GRPO > SFT（描述性）
pass@k：DAPO 没有稳定优势
abstention：DAPO 风险—覆盖不优
1.7B scale：DAPO 方向性 +1.4pp，但非显著性
```

可以写：

> RL 在训练分布内有适配收益，但没有迁移到 E benchmark；DAPO 不是稳定优于 GRPO。

不能写：

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
```

## 7. 运行状态

```text
所有训练/评测已完成
GPU 已空闲
服务器容器无法内部关机；需控制台停止
无后续 GPU 任务
```

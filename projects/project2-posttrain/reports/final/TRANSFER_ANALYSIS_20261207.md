# 迁移分析：为什么 B_band held-out 有提升，E 没有

## 1. 现象

### 分布内（B_band held-out，204 条）

| Arm | pass@1 |
|---|---:|
| SFT | 18.63% |
| GRPO | 21.81% |
| DAPO | 24.26% |

```text
GRPO vs SFT：+3.18pp
DAPO vs SFT：+5.63pp
DAPO vs GRPO：+2.45pp
```

### 分布外（E 四 benchmark）

```text
Δ=GRPO−DAPO 2seed：−0.22pp（DAPO 高 0.22pp），CI 跨 0
DAPO vs SFT：+1.28pp，CI [-0.32,+2.88]，不显著
```

## 2. 结论

> RL 的收益主要在 **B_band 训练分布内**；没有观察到向 E 的迁移。

这不等于“RL 无效”，而是：

```text
学到的是分布内适配
不是通用 reasoning 提升
```

## 3. 三个辅助证据

### 3.1 pass@k

```text
DAPO pass@8 59.2%
GRPO pass@8 60.0%
```

```text
DAPO 没有改善采样覆盖
```

### 3.2 abstention

```text
DAPO wrong-accept 8.5%
GRPO wrong-accept 6.5%
```

```text
DAPO 的风险—覆盖更差
```

### 3.3 1.7B scale

```text
1.7B SFT 49.8
1.7B GRPO 51.0
1.7B DAPO 52.4
```

```text
DAPO +1.4pp vs GRPO
但只有 100 步 / 单 seed / E_math500
```

> 1.7B 有方向性，但不能证明“0.6B null 是容量导致”。

## 4. 可能解释

```text
1. B_band 是 A2 pass_rate 0.2–0.8 的特定难度带
2. E 的题型/长度/难度不同
3. final-answer reward 只奖励答案，不奖励过程
4. 250 步只够分布内适配
5. DAPO 机制可能改变长度/格式，不改变通用推理
6. 0.6B headroom 有限
```

这些解释非互斥；当前实验不能分离。

## 5. 正确写法

可以写：

> 在 0.6B/B_band/250 步/2 seed 下，RL 在训练分布内有描述性提升，但在 E 上没有可检测迁移；DAPO 不是稳定优于 GRPO。

不能写：

```text
DAPO 泛化更好
RL 无效
容量是唯一原因
held-out 提升等于 E 提升
```

## 6. 下一步

```text
1. 用真实业务分布做 in-domain eval
2. 1.7B 250 步 × 2 seed × full E
3. 只有 1.7B 稳定正向，再考虑 7B
4. 否则优先改 reward/数据，而不是加参数量
```

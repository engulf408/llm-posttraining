# 决策备忘录：是否上线 DAPO / RL 方案

**日期：** 2026-12-07  
**项目：** 项目 2 后训练实验（Qwen3-0.6B / 1.7B）  
**结论：** **不建议上线 DAPO；不建议基于本轮 RL 结果做模型替换。**

---

## 1. 决策问题

```text
是否把 DAPO 或本轮 RL 方案部署到 K12 数学场景？
```

评估标准：

```text
1. E 四 benchmark 是否有稳定、可检测的提升
2. 训练分布内的提升能否迁移到 E
3. 采样覆盖 / 风险—覆盖是否有优势
4. 1.7B 是否有方向性支持
```

---

## 2. 核心证据

### 2.1 E primary：没有显著提升

| 对比 | 差值 | 95% CI | 判定 |
|---|---:|---:|---|
| GRPO − DAPO, 2seed | -0.22pp（DAPO 高 0.22pp） | 两 seed 均跨 0 | 不显著 |
| DAPO vs SFT | +1.28pp | [-0.32, +2.88] | 不显著 |
| GRPO vs SFT | +1.01pp | [-0.60, +2.65] | 不显著 |

E macro：

```text
SFT   39.65%
GRPO  40.62%
DAPO  40.84%
```

结论：

> DAPO 没有显著优于 GRPO；DAPO vs SFT 只有方向性 +1.28pp，未达 MDE 1.5pp。

### 2.2 held-out：只证明分布内适配

B_band held-out 204 条：

```text
SFT   18.63%
GRPO  21.81%
DAPO  24.26%
```

结论：

> RL 在训练分布内有描述性提升，但没有迁移到 E。

这不能支持上线：

```text
线上分布 ≠ B_band
E 没有提升
held-out 提升不是部署证据
```

### 2.3 pass@k：没有采样优势

E_math500 前 250 条：

```text
       pass@1  pass@4  pass@8
SFT     28.25%   49.50%   58.00%
GRPO    30.30%   50.95%   60.00%
DAPO    29.53%   50.55%   59.20%
```

结论：

> DAPO pass@8 均值低于 GRPO；没有看到采样覆盖优势。

### 2.4 abstention：风险—覆盖更差

K12 校准 5% 风险 → E_business：

```text
       coverage  wrong-accept
SFT      50.0%       6.4%
GRPO     55.4%       6.5%
DAPO     52.0%       8.5%
```

结论：

> DAPO wrong-accept 最差；不能支持业务弃答方案。

### 2.5 1.7B scale：只有方向性

```text
1.7B SFT   49.80%
1.7B GRPO  51.00%
1.7B DAPO  52.40%
```

```text
DAPO vs GRPO +1.4pp
```

边界：

```text
100 步 / group_size 4 / 单 seed / E_math500 only
0.6B DAPO E_math500 34.8%，低于 1.7B
```

结论：

> 不能证明“0.6B null 是容量导致”，也不能外推 7B。

---

## 3. 决策

```text
1. DAPO 不进入部署候选
2. 保留 SFT / GRPO 作为基线
3. 不基于本轮结果替换线上模型
4. 不在 K12 业务上部署 abstention
```

---

## 4. 如果业务仍要求继续

按成本排序：

```text
第一步：分布匹配评估
  用真实业务分布，而不是 E / B_band 代理

第二步：1.7B 250 步 × 2 seed × full E
  约 30–50 GPU h

第三步：7B 同 recipe
  只在 1.7B 有稳定正结果后考虑
```

不接受的方案：

```text
直接上 7B 碰运气
用 held-out 提升替代 E 结论
用 gate 的 +2pp 写 full 结论
```

---

## 5. 风险

```text
本轮 E 只评一次，不能反复挑结果
held-out 204 条只作诊断
pass@k 只有 250 条，非完整
1.7B 只有单 seed、100 步
abstention 的 K12 对 A6 非 held-out
```

---

## 6. 一句话

> **本轮 RL 没有给出可上线的正结果；DAPO 不进入部署候选。当前交付价值是：避免一次无效上线，并保留可复现的评测与负结果分析。**

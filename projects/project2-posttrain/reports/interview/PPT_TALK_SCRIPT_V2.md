# PPT v2 讲稿（18 页，10 分钟路线）

> **这是 v2 的讲稿，不是旧 19 页稿。**
> 10 分钟主线：13 页必讲 + 4 页备用，约 8:20，留 1:40 缓冲。

## 10 分钟路线（必讲页）

| 页 | 主题 | 时长 |
|---|---|---:|
| S1 | 封面：负结果 + no-go | 20s |
| S2 | 一页速览：三个结论一个决策 | 35s |
| S3 | 三个可证伪问题 + 预注册 | 35s |
| S4 | 数据切分：题级互斥 + E once | 25s |
| S6 | SFT 选型：A2 vs A3 | 25s |
| S7 | RL 方法：同分布 + gate | 25s |
| S8 | E primary：DAPO 最高但不显著 | 55s |
| S9 | E 归因：bounded null | 45s |
| S10 | B_band held-out：分布内提升 | 40s |
| S11 | 迁移归因：没有迁移到 E | 45s |
| S14 | 1.7B：方向性支持容量，但不证明 | 35s |
| S15 | PPO：invalid + protocol deviation | 30s |
| S18 | 决策：不上线 DAPO | 30s |

备用页（被问再翻）：

```text
S5  证据地图
S12 pass@k
S13 abstention
S16 verifier 修复
S17 归因总表
```

## 逐页一句话

**S1**：这不是“DAPO 涨点故事”，而是完整后训练实验链 + 负结果归因 + no-go 决策。

**S2**：E 上 Δ=GRPO−DAPO = −0.22pp，意味着 DAPO 点估计高 0.22pp、CI 跨 0；分布内有提升但未迁移；决策不上线。

**S3**：三个问题都提前写判定：MDE 1.5pp、paired CI、E once；不能看到 null 再找解释。

**S4**：A 训 SFT，B_band 训 RL，C/D1 做 dev，E 只评一次；先堵选择偏差。

**S6**：A2/A3 宏平均 39.32 vs 39.06，差 0.26pp；A2 更稳、更快，所以选 A2，不写显著。

**S7**：DPO/PPO/GRPO/DAPO 同 B_band；DAPO 四机制已实现，不等于四机制都有效；gate 只验证链路。

**S8**：DAPO 40.84 vs GRPO 40.62；Δ=GRPO−DAPO −0.22pp（DAPO 高 0.22pp），CI 跨 0；DAPO vs SFT +1.28pp 也未过 MDE。

**S9**：当前设计只能排除 >1.5pp 稳定提升；bounded null，不是“RL 无效”。

**S10**：held-out 204：SFT 18.63 / GRPO 21.81 / DAPO 24.26；DAPO s42 1 条 verifier timeout，仍按错误计入。

**S11**：分布内 +5.63/+3.18，到 E 只剩 +1.28/+1.01，CI 全跨 0；RL 学到的是分布内适配。

**S14**：1.7B DAPO 52.4 > GRPO 51.0 > SFT 49.8；0.6B DAPO E_math500 34.8，低于 1.7B；方向性支持容量，但 100 步/单 seed/E_math500 only，不能证明唯一原因。

**S15**：PPO s42 退化到 EOS=0/trunc=1、reward=0；s43 step312 挂死；invalid + protocol deviation，不进方法结论。

**S18**：不上线 DAPO；保留 SFT/GRPO；下一步是分布匹配、1.7B 250 步 2 seed、再谈 7B。

## 附录（不计入 10 分钟主线）

```text
A1：完整 E primary 11 字段归因表
A2：DAPO LOO 单 seed 诊断
```

主 deck 共 20 页：18 页主线/备用 + 2 页附录。

## 30 秒 HR 版

> 这个项目完整走了 SFT 选型、DPO/PPO/GRPO/DAPO、E 一次评测和负结果归因。主结果是 DAPO 没有显著优于 GRPO；B_band 分布内有描述性提升，但没有迁移到 E；所以决策是不上线 DAPO。我能讲清楚为什么 null、哪里有效、哪里不能上线。

## 不要说的

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升等于 E 提升
0.6B DAPO E_math500 57.6%（错误；正确 34.8%）
```

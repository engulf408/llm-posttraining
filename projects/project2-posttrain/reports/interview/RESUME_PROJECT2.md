# 简历描述：项目 2（后训练实验体系）

> 依据 `垂域后训练优化/docs/简历评估-项目2与垂域项目.md` 重写。
> 原则：**主语从“训了模型/涨点”换成“实验体系与决策”**；效果数字放括号里作证据，不把 null 写成失败。

---

## 1. 项目标题

```text
Qwen3 0.6B/1.7B 数学推理后训练与 RL 方法判断
```

可加副标题：

```text
可预注册实验体系 / 7-arm 同预算对比 / 负结果归因 / 可复现评测
```

---

## 2. 一句话定位

```text
搭建可预注册、可复现的后训练实验与决策流程：7 个实验臂同预算对比，
用 MDE 1.5pp + paired bootstrap 判定方法是否有效，并对负结果做迁移分析与归因。
```

---

## 3. 三条 bullet（标准版）

```text
Qwen3 0.6B/1.7B 数学推理后训练与 RL 方法判断（个人项目）    2026.10–2026.12
技术栈：Python / PyTorch / HuggingFace / PEFT(LoRA, DoRA, QLoRA) /
        DPO / PPO / GRPO / DAPO / math_verify / paired bootstrap
```

### Bullet 1：实验体系

设计并执行 SFT 选型 → DPO/PPO/GRPO/DAPO 同预算对比 → gate → E-once 评测的完整链路；预注册 MDE 1.5pp、paired bootstrap(10k)、E 只评一次，保证“未观察到差异”是提前写好的判定，而不是事后解释。  
（范围：7 arms · 2 seed（关键 RL 方法）· 4 benchmark · E 2,519 题 · 100 GPU·h）

### Bullet 2：负结果归因与迁移分析

定位到增益集中在训练分布内：B_band held-out 204 条上 DAPO−SFT +5.63pp，迁移到 E 后仅 +1.28pp 且 CI 跨 0；据此判定 RL 学到的是分布内适配而非通用推理能力。主结果 DAPO 40.84% vs GRPO 40.62%，Δ=GRPO−DAPO -0.22pp、CI 跨 0，按预注册判定为“未观察到显著差异”，输出 no-go 决策。

### Bullet 3：评测与训练工程

修复 verifier 病态 LaTeX 触发的 sympy 死锁：定位到具体 batch，改用 subprocess 硬超时，held-out 评测从 96/204 卡死恢复到 204/204 完成；建立可复现包（配置 / 数据切分 / 结果 JSON / 一键命令）并公开脱敏仓库；将 PPO s42 退化、s43 挂死隔离为 invalid + protocol deviation，避免错误归因。

---

## 4. 简历数字口径

只放过程数字，效果数字放括号：

```text
7 arms · 2 seed（关键 RL 方法）· 4 benchmark
E = 2,519 题只评一次 · held-out 204
MDE 1.5pp · paired bootstrap 10k · 100 GPU·h
verifier 修复：96/204 → 204/204
```

---

## 5. 30 秒口述版

> 我搭了一套可预注册的后训练实验体系：7 个实验臂同预算对比 SFT、DPO、PPO、GRPO、DAPO，用 MDE 和 paired bootstrap 判断方法有没有用。E 上 DAPO 与 GRPO 差异不显著；B_band 分布内有描述性提升，但没有迁移到 E，所以最终决策是不上线 DAPO。工程上我还定位并修复了 verifier 卡死，完成 204/204 复跑，并把 PPO 失败隔离成 invalid，保证结论不被污染。

---

## 6. 英文版

```text
Post-training experiment system for Qwen3-0.6B/1.7B math reasoning.
Designed an SFT-selection → DPO/PPO/GRPO/DAPO → gate → E-once pipeline
with pre-registered MDE 1.5pp, paired bootstrap (10k), and a single E evaluation.

Ran a 7-arm, same-budget comparison; DAPO vs GRPO was not significant on E
(40.84% vs 40.62%, Δ=GRPO−DAPO -0.22pp, 95% CI crosses 0). The held-out
B_band gain (+5.63pp for DAPO−SFT) did not transfer to E (+1.28pp, CI crosses 0),
supporting a no-go deployment decision.

Fixed a sympy/math_verify verifier hang with subprocess hard timeouts,
restoring held-out evaluation from 96/204 to 204/204; isolated PPO collapse/hang
as invalid + protocol deviation and shipped a reproducible evaluation package.
```

---

## 7. 不要写

```text
✗ DAPO 提升 0.22pp
✗ DAPO 显著优于 GRPO
✗ RL 无效
✗ B_band 是主结论
✗ held-out 提升等于 E 提升
✗ 1.7B 证明容量
✗ SOTA / 首次 / 大幅提升
```

尤其不能写：

```text
“pass@1 从 39.65% 提升到 40.84%，未达显著”
```

这会让初筛觉得“既像涨点、又自己说不显著”，自相矛盾。

---

## 8. 和垂域项目的组合

简历主写两个：

```text
项目 2：方法论 / 严谨性
垂域项目：落地 / 奖励设计
项目 1：降为补充，一句话或面试提及
```

连接句：

```text
先用可预注册的实验体系判断“方法到底有没有用”，
再把这套标准搬到垂域里，去回答“奖励该怎么设计”。
```

---

## 9. 面试防守点

```text
问：0.6B/1.7B 能说明什么？
答：项目目标是选型与决策，不是 SOTA；1.7B 只作方向性。

问：主结论 null 有什么意义？
答：避免一次无效上线 + 可复现评测包 + 明确下一步按成本排序。

问：DAPO 不显著不新？
答：不新；贡献是证明方式——预注册 + MDE + 迁移分析 + 失败隔离。
```

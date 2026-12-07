> **已废弃：本文件按旧 19 页 v1 编号；v2 讲稿见 `PPT_TALK_SCRIPT_V2.md`。**

# PPT 10 分钟讲稿

> 对象：后训练/算法/工程实习面试  
> 原则：先讲问题，再讲证据，最后讲边界；不把 null 说成 success。

## 0:00–0:50 封面 + 一页速览（Slide 1–2）

“这个项目不是单纯跑一个 DAPO 涨点，而是完整走了一遍后训练实验：SFT 选型、RL 方法比较、E 一次评测、负结果分析。核心结论是：DAPO 没有显著优于 GRPO，DAPO vs SFT 只有 +1.28pp 的方向性，但不显著。”

## 0:50–1:40 问题（Slide 3）

“我一开始把问题拆成三个可证伪的问题：A2 还是 A3 进 RL；DAPO 是否优于 GRPO；RL 能否改善 K12 风险—覆盖。每个问题提前写清判定标准和不能写的结论。”

## 1:40–2:40 设计与数据（Slide 4–5）

“数据是题级互斥的：A 训 SFT，B_band 训 RL，C/D1 做 dev，E 只评一次。B_band 是按 A2 pass_rate 0.2–0.8 过滤的 481 条；DPO pairs 也来自同一个分布，避免方法 vs 数据分布混杂。”

## 2:40–3:30 SFT 选型（Slide 6）

“A2 和 A3 基本打平，宏平均 39.32 vs 39.06，差 0.26pp。A2 在 GSM-Symbolic 更稳、评测更快，所以选 A2 进 RL。D1 1.7B 是规模边界，不混进 PEFT 主表。”

## 3:30–4:20 RL 方法与 gate（Slide 7–8）

“四个方法同分布：DPO 用 503 pairs，PPO/GRPO/DAPO 用 B_band。DAPO 四个机制是 DS、clip-higher、token-level、overlong。Gate 只用 D1 150 题，40–100 步，查 EOS/trunc/KL/reward/NaN；gate 的 22% vs 20% 不当作方法结论。”

## 4:20–5:20 E 主结果（Slide 9–10）

“E 只评一次。DAPO macro 40.84%，GRPO 40.62%，SFT 39.65%。但 paired CI 显示：Δ=GRPO−DAPO 2seed −0.22pp（DAPO 高 0.22pp），CI 跨 0；DAPO vs SFT +1.28pp，CI 跨 0；MDE 1.5pp。所以结论是 null，不是 DAPO 显著。”

## 5:20–6:10 为什么 null（Slide 11）

“我不把 null 甩给容量。至少有五个非互斥解释：效应低于 MDE、250 步预算、B_band 到 E 的迁移、0.6B 容量、DAPO 机制可能 no-op。当前实验只能说明 bounded null。”

## 6:10–7:00 LOO 与失败（Slide 12–13）

“LOO 四臂只作机制诊断；但 MATH-500 差距异常大，所以我先标 caveat，不写机制显著。PPO s42 退化、s43 挂死，记录为 invalid + protocol deviation，不进方法结论。”

## 7:00–8:10 补充实验（Slide 14–17）

“held-out 204 条：SFT 18.63、GRPO 21.81、DAPO 24.26，说明 RL 在训练分布内有适配收益；但 E 没有迁移。pass@k 250 条，DAPO pass@8 59.2 低于 GRPO 60.0；abstention DAPO wrong-accept 8.5% 最差；1.7B scale DAPO 52.4 高于 GRPO 51.0，但只有 100 步单 seed，不能证明容量。”

## 8:10–9:10 个人贡献（Slide 18）

“我负责的是设计、执行、审计、交付：预注册、gate/full、E once、MDE、数据切分、verifier 卡死修复、远端恢复和最终报告。最能证明能力的不是 +1.28pp，而是负结果可解释、失败可隔离、实验可复现。”

## 9:10–10:00 结论（Slide 19）

“可以写：SFT 选 A2；DAPO 未显著优于 GRPO；RL 在 B_band 分布内有提升，但没有迁移到 E；1.7B 只有方向性。不能写：DAPO 显著、RL 无效、容量是唯一原因。下一步是最终报告、可复现包，以及有资源时的 1.7B 250 步/7B scale。”

## 收尾一句话

“这是一个负结果项目，但它把‘为什么 null、哪里有效、哪里不能上线’讲清楚了。”

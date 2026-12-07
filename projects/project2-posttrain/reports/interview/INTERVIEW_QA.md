# 面试追问清单（15 问）

## Q1 为什么 DAPO 不显著？

E 上 Δ=GRPO−DAPO 2seed −0.22pp（即 DAPO 点估计高 0.22pp），CI 跨 0；MDE 1.5pp。当前设计只能排除 >1.5pp 的稳定提升，不能排除小效应。不能写“DAPO 无效”。

## Q2 是不是模型太小？

容量是合理假设，但没有被隔离。1.7B 只有 100 步、单 seed、单 benchmark；0.6B DAPO 在 E_math500 的 34.8% 低于 1.7B 的 52.4%；1.7B 方向性更高，但 100 步/单 seed，容量未隔离。所以不能把 null 归因于容量。

## Q3 为什么 held-out 有提升、E 没有？

held-out 是 B_band 同分布；E 是不同 benchmark。RL 可能学到分布内解题/格式/长度行为，没有迁移到通用 reasoning。held-out 204：SFT 18.63、GRPO 21.81、DAPO 24.26；E 无显著差异。

## Q4 pass@k 呢？

E_math500 前 250 条：DAPO pass@8 59.2%，GRPO 60.0%。DAPO 没有稳定采样优势。pass@k 是 secondary，不是完整 500。

## Q5 abstention 有什么用？

K12 校准 5% 风险，E_business 评测。GRPO coverage 55.4% 最高；DAPO wrong-accept 8.5% 最差。所以没有业务优势，不能上线。

## Q6 PPO 为什么 invalid？

s42 EOS=0/trunc=1，早停后继续到 500；s43 step 312 后挂死。记录为 invalid + protocol deviation；不写“PPO 方法失败”。

## Q7 为什么不用 E 选 checkpoint？

E 只评一次，不能用于选择；C/D1 才是 dev。用 E 选会泄漏。

## Q8 数据有没有泄漏？

A/B/C/D/H/E 题级互斥；E 不进训练/选型/阈值；13-gram 检查低于警告线。E_business ⊂ E_GSM8K，不是第二个 test；K12 ⊂ A6，业务表排除 A6。

## Q9 为什么 DAPO 用 KL=0，GRPO 用 KL .02？

这是预注册 recipe；另有 KL0 控制臂。主比较包含 recipe 差异，所以只写方法级结论，不写“纯算法差异”。

## Q10 为什么 LOO 结果 MATH 差距大？

LOO 只作 diagnostic；MATH 差距异常大，先怀疑 config/run 混杂，不写机制显著。需要先审计再解释。

## Q11 1.7B 能不能说明容量？

不能。100 步/group4/单 seed/E_math500；DAPO +1.4pp 只是方向性。要证明容量，需要 250 步、2 seed、full E，甚至 7B。

## Q12 为什么不做 7B？

预算 100 GPU h 上限；7B full RL 成本高，且没有 1.7B 稳定正结果支撑，先做最小 scale check 更合理。

## Q13 这个项目到底交付了什么？

三样：一个 no-go 决策（不上线 DAPO）；一套可复现的评测/数据/结果包；一个可解释的负结果（分布内有提升、E 无迁移）。不是“涨点模型”。

## Q14 最大的工程亮点？

verifier 病态 LaTeX 导致 sympy 卡死；定位到具体样本，修复为 subprocess hard timeout，完整 204 条 held-out 才跑完。这是可复现的工程修复。

## Q15 如果重做，会改什么？

1）先定义交付目标和 in-domain 数据；2）1.7B 250 步 2 seed 再决定是否 7B；3）reward/课程优先于加参数量；4）先做 pass@k/held-out，再决定 full E；5）保留负结果和失败记录。

---

## 不能说的话

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升等于 E 提升
96/204 或 203/204 是完整 held-out
1.7B 100 步证明容量
```

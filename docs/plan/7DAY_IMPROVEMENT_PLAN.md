# 项目 2 七天改进计划（交付导向）

> 日期：2026-12-08 – 2026-12-14  
> 目标：把“null 结果”交付成 **可复现的负结果 + no-go 决策 + 后训练评测工具包**。  
> 默认不跑大 GPU；只有 1.7B 250 步 2 seed 作为可选的 Day 7 后续项。

## 0. 七天后的验收物

必须交付：

```text
1. 决策备忘录：是否上线 DAPO
2. 最终技术报告：E primary + held-out + pass@k + abstention + 1.7B
3. 可复现包：configs/scripts/manifests/results + 校验命令
4. 迁移分析：为什么 B_band 有提升、E 没有
5. 工程说明：verifier 病态样本卡死与 subprocess 修复
6. 面试 PPT：18 页最终版
7. 10 分钟讲稿 + 追问清单
```

验收原则：

```text
不写 DAPO 显著
不把 held-out 写成 E
不把 96/204 或 203/204 当完整结果
不把 1.7B 100 步写成容量证明
```

---

## Day 1（2026-12-08）：决策备忘录

产出：

```text
reports/final/DECISION_MEMO_20261207.md
```

内容：

```text
问题：RL 是否值得上线？
结论：不建议上线 DAPO
证据：E null；held-out 有分布内提升；pass@k 无优势；abstention 更差
建议：保留 SFT/GRPO 基线；DAPO 不进入部署候选
```

验收：

```text
2–3 页
每个结论有数字
明确“不建议上线”的边界
```

---

## Day 2（2026-12-09）：可复现包

产出：

```text
repro/README.md
repro/MANIFEST.json
```

内容：

```text
关键脚本清单
关键结果文件清单
数据 alias / split manifest
一键校验命令
已知边界
```

验收：

```text
新机器按 README 能定位：
  配置
  数据切分
  E 结果
  held-out 结果
  pass@k / abstention
  verifier 修复
```

---

## Day 3（2026-12-10）：最终技术报告

产出：

```text
reports/final/FINAL_REPORT_20261207.md
```

结构：

```text
1. 摘要
2. 问题与设计
3. 数据与防泄漏
4. SFT/RL 方法
5. E primary
6. 补充实验
7. 失败分析
8. 结论边界
9. 复现方式
```

验收：

```text
所有数字与 JSON 一致
不出现“DAPO 显著”
明确 E 只评一次
```

---

## Day 4（2026-12-11）：迁移分析

产出：

```text
reports/final/TRANSFER_ANALYSIS_20261207.md
```

内容：

```text
B_band held-out：SFT 18.63 / GRPO 21.81 / DAPO 24.26
E：Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），不显著
pass@k：DAPO pass@8 59.2 < GRPO 60.0
abstention：DAPO wrong-accept 8.5 > GRPO 6.5
1.7B：DAPO 52.4 > GRPO 51.0，但 100 步/单 seed
```

结论：

```text
RL 可能学到训练分布内行为
没有迁移到 E；
也不能证明容量是唯一原因
```

验收：

```text
区分“分布内适配”与“泛化”
不把 held-out 当 E
```

---

## Day 5（2026-12-12）：工程说明

产出：

```text
reports/evidence/VERIFIER_SUBPROCESS_FIX.md
```

内容：

```text
病态预测导致 sympy/math_verify 卡死
SIGALRM 无法打断
verifier 放入子进程，hard timeout
eval_bench --verify-subprocess
DAPO s42 1 条 timeout 仍按错误计入
```

验收：

```text
有现象、根因、修复、使用方式、边界
不把“卡死修复”写成“模型提升”
```

---

## Day 6（2026-12-13）：PPT 最终版

产出：

```text
reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx
```

验收：

```text
18 页
包含 held-out / pass@k / abstention / 1.7B
结论页不 overclaim
每页能讲 30–60 秒
```

检查：

```text
页数 19
无空页
数字与最终报告一致
```

---

## Day 7（2026-12-14）：讲稿与追问

产出：

```text
reports/interview/PPT_TALK_SCRIPT_V2.md
reports/interview/INTERVIEW_QA.md
```

内容：

```text
10 分钟逐页讲稿
15 个高频追问
每个追问的“能说/不能说/证据”
```

高频追问：

```text
为什么 DAPO 不显著？
是不是模型太小？
为什么 held-out 有提升但 E 没有？
PPO 为什么 invalid？
数据有没有泄漏？
为什么不做 7B？
为什么 pass@8 只有 250 条？
这个项目到底交付了什么？
```

验收：

```text
不背稿也能讲
每个结论有数字/边界
不把 null 说成失败
```

---

## 可选（不属于七天默认范围）

```text
1.7B 250 步 × 2 seed × full E
预计 30–50 GPU h
即使跑，也不保证正结果
```

只在有资源且业务明确要求“positive model”时做。

---

## 优先级

```text
P0：Day 1 决策备忘录
P0：Day 3 最终报告
P0：Day 7 讲稿/追问
P1：Day 2 可复现包
P1：Day 4 迁移分析
P2：Day 5 工程说明
P2：Day 6 PPT polish
```

核心判断：

> **七天后不是交付“DAPO 涨点”，而是交付“一个可靠的 no-go 决策 + 可复现负结果 + 后训练评测工具包”。**


---

## 执行记录（2026-12-07 提前完成）

| Day | 交付 | 状态 |
|---|---|---|
| D1 | 决策备忘录 `reports/final/DECISION_MEMO_20261207.md` | 完成 |
| D2 | 可复现包 `repro/README.md` + `repro/MANIFEST.json` | 完成 |
| D3 | 最终技术报告 `reports/final/FINAL_REPORT_20261207.md` | 完成 |
| D4 | 迁移分析 `reports/final/TRANSFER_ANALYSIS_20261207.md` | 完成 |
| D5 | verifier 修复说明 `reports/evidence/VERIFIER_SUBPROCESS_FIX.md` | 完成 |
| D6 | PPT 18 页最终版 | 完成 |
| D7 | 讲稿 `reports/interview/PPT_TALK_SCRIPT_V2.md` + 追问 `reports/interview/INTERVIEW_QA.md` | 完成 |

说明：以上为文档/交付提前完成；Day 7 的“实际练习”仍需本人过一遍讲稿。

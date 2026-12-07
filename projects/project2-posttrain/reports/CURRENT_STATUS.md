# 项目 2.0 当前状态（2026-12-07 FINAL）

## 1. 一句话

```text
所有训练/评测已完成；E primary 为 null：DAPO 没有显著优于 GRPO。
B_band held-out 有描述性提升，但没有迁移到 E。
决策：不上线 DAPO。
```

## 2. 最终状态

| 项 | 状态 |
|---|---|
| 项目 1（SFT/PEFT） | 已完成、审计通过 |
| 项目 2 SFT 多 seed | 完成；A2 选为 RL 起点 |
| Gate v2.3.8 | PASS 46/0 |
| Full | **已完成**；E 只评一次 |
| E primary | DAPO 40.84 / GRPO 40.62 / SFT 39.65；Δ=GRPO−DAPO -0.22pp（DAPO 高 0.22pp），CI 跨 0，不显著 |
| Held-out 204 | SFT 18.63 / GRPO 21.81 / DAPO 24.26（描述性，无 CI） |
| pass@k 250 | DAPO pass@8 59.2 < GRPO 60.0；无稳定优势 |
| abstention | GRPO coverage 55.4 最高；DAPO wrong-accept 8.5 最差 |
| 1.7B scale | SFT 49.8 / GRPO 51.0 / DAPO 52.4；100 步/单 seed，仅方向性 |
| PPO | invalid；s42 退化，s43 step312 挂死；不进方法结论 |
| 决策 | 不上线 DAPO；保留 SFT/GRPO 基线 |
| 服务器 | 容器无 systemd；内部 shutdown 失败；需 Compshare 控制台停止 |

## 3. 关键修正（2026-12-07）

```text
E per-benchmark 列顺序：aggregate values = [gsm8k, gsm-sym, livemath, math500]
DAPO s42 的 E_math500 = 34.8%，不是 57.6%
1.7B DAPO 52.4% > 0.6B DAPO 34.8%，方向性支持容量假设，但 100 步/单 seed 不能证明
主比较方向：Δ = GRPO − DAPO；-0.22pp 表示 DAPO 点估计高 0.22pp
```

## 4. 最终入口

- 最终汇总：`reports/FINAL_RESULTS_SUMMARY_20261207.md`
- 最终报告：`reports/FINAL_REPORT_20261207.md`
- 决策备忘：`reports/DECISION_MEMO_20261207.md`
- 迁移分析：`reports/TRANSFER_ANALYSIS_20261207.md`
- verifier 修复：`reports/VERIFIER_SUBPROCESS_FIX.md`
- E primary 证据：`reviews/final/final_results_20261207/E_primary/`
- 最终 PPT：`reports/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx`
- 可复现包：`repro/README.md`、`repro/MANIFEST.json`
- 讲稿/追问：`reports/PPT_TALK_SCRIPT_V2.md`、`reports/INTERVIEW_QA.md`
- 7 天计划：`docs/plan/7DAY_IMPROVEMENT_PLAN.md`

## 5. 不可写

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升等于 E 提升
把 96/204 或 203/204 写成完整 held-out
把 1.7B 100 步写成容量证明
```

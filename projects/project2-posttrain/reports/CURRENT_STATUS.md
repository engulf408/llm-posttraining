# 项目 2.0 当前状态（2026-12-07 FINAL）

## 1. 一句话

```text
项目 2 已完成；E primary null（DAPO 未显著优于 GRPO）；
B_band held-out 描述性提升、未迁移到 E；决策：不上线 DAPO。
```

## 2. 最终结果

```text
E macro：SFT 39.65 / GRPO 40.62 / DAPO 40.84
Δ = GRPO − DAPO = -0.22pp（DAPO 高 0.22pp），CI 跨 0，不显著

B_band held-out 204：SFT 18.63 / GRPO 21.81 / DAPO 24.26（描述性）
pass@k 250：DAPO pass@8 59.2 < GRPO 60.0
abstention：GRPO coverage 55.4 最高；DAPO wrong-accept 8.5 最差
1.7B：SFT 49.8 / GRPO 51.0 / DAPO 52.4（100 步/单 seed）
PPO：invalid + protocol deviation，不进方法结论
```

## 3. 入口

```text
reports/
├── final/          最终结论
├── evidence/       预注册/gate/预算/SFT/verifier/数据/图
├── interview/      PPT/讲稿/追问
├── INDEX.md
└── CURRENT_STATUS.md
```

具体：

```text
final/FINAL_RESULTS_SUMMARY_20261207.md
final/FINAL_REPORT_20261207.md
final/DECISION_MEMO_20261207.md
final/TRANSFER_ANALYSIS_20261207.md
evidence/PREREGISTRATION_RL_20261202.md
evidence/gate/
evidence/figures/
interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx
```

原始结果：

```text
../../../reviews/evidence/final_results_20261207/
../../../reviews/evidence/full_monitoring/
```

## 4. 关键修正

```text
E per-benchmark 顺序：gsm8k, gsm-sym, livemath, math500
DAPO s42 E_math500 = 34.8%，不是 57.6%
1.7B DAPO 52.4% > 0.6B 34.8%，方向支持容量但 100 步/单 seed 不能证明
主比较方向：Δ = GRPO − DAPO
```

## 5. 不可写

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升 = E 提升
0.6B DAPO E_math500 = 57.6%
```

## 6. 服务器

```text
容器无 systemd；内部 shutdown 失败；SSH 已不可达；
实际实例状态以 Compshare 控制台为准。
```

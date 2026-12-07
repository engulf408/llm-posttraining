# 项目 2.0：Qwen3 0.6B/1.7B 数学推理后训练

> **状态（2026-12-07 FINAL）**
> 项目 2 已完成；E primary null（DAPO 未显著优于 GRPO）；B_band held-out 有描述性提升但未迁移到 E；决策：不上线 DAPO。

## 1. 最终入口

| 内容 | 路径 |
|---|---|
| 当前状态 | `reports/CURRENT_STATUS.md` |
| 最终结果 | `reports/final/FINAL_RESULTS_SUMMARY_20261207.md` |
| 技术报告 | `reports/final/FINAL_REPORT_20261207.md` |
| 决策备忘 | `reports/final/DECISION_MEMO_20261207.md` |
| 迁移分析 | `reports/final/TRANSFER_ANALYSIS_20261207.md` |
| 最终 PPT | `reports/interview/ppt_v2/项目2_后训练实验_面试汇报_v2_20261207.pptx` |
| 10 分钟讲稿 | `reports/interview/PPT_TALK_SCRIPT_V2.md` |
| 面试追问 | `reports/interview/INTERVIEW_QA.md` |
| 复现包 | `repro/README.md`、`repro/MANIFEST.json` |

## 2. 主结果

```text
E macro（0.6B）：
SFT 39.65 / GRPO 40.62 / DAPO 40.84

主比较：
Δ = GRPO − DAPO = -0.22pp（DAPO 点估计高 0.22pp）
CI 跨 0，|Δ| < MDE 1.5pp
=> 未观察到显著差异

B_band held-out 204：
SFT 18.63 / GRPO 21.81 / DAPO 24.26
=> 分布内描述性提升，无 CI

pass@k 250：
DAPO pass@8 59.2 < GRPO 60.0
=> 无稳定采样优势

abstention：
GRPO coverage 55.4 最高；DAPO wrong-accept 8.5 最差

1.7B E_math500：
SFT 49.8 / GRPO 51.0 / DAPO 52.4
=> 100 步/单 seed，仅方向性

PPO：
s42 退化、s43 step312 挂死
=> invalid + protocol deviation，不进方法结论
```

决策：

```text
不上线 DAPO；保留 SFT / GRPO 基线
```

## 3. 项目定位

```text
工程选型 + 证据链 + 失败分析
不宣称新方法/排名/规模有效
PPO 与 DPO 的负结果如实写
```

边界：

```text
E primary 只评一次
B_band 为训练分布内诊断，不是 E
1.7B 为 Tier-2，不进主结论
K12 / E_business 只作业务代理
```

不可写：

```text
DAPO 显著优于 GRPO
RL 无效
容量是唯一原因
held-out 提升 = E 提升
0.6B DAPO E_math500 = 57.6%
```

## 4. 证据与复现

```text
reports/evidence/gate/                    # gate 9 件
reports/evidence/c_dev/                       # C 证据
reports/evidence/figures/                 # 结果图
reviews/evidence/final_results_20261207/  # E / held-out / passk / abstention / 1.7B
reviews/evidence/full_monitoring/20261206_0222_eval/   # E aggregate/primary
reviews/evidence/full_monitoring/20261206_loo/         # LOO raw
```

可复现命令：

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe -m pytest tests -q
```

服务器路径：

```text
/workspace/project2-posttrain
```

已知限制：

```text
E 的 50 个 raw per-benchmark JSON 在服务器，未回传本地
本地有 E_primary/aggregate_v23.json + primary_*.json
pass@k 只评 250 条，是 secondary
1.7B 只有 100 步 / 单 seed / E_math500
```

## 5. 数据与命名

- canonical 名见 `data/data_aliases.json` 与 `docs/design/DATA_NAMING.md`；
- 数据切分见 `reports/evidence/DATA_SPLIT_USAGE.md`；
- 题目级互斥 + E once 口径见 `reports/evidence/PREREGISTRATION_RL_20261202.md`。

## 6. 目录

```text
src/         训练/评测/verifier
scripts/     数据/评测/编排/PPT 构建
configs/     实验配置
data/        数据卡 + aliases
reports/     报告
  final/       最终结论
  evidence/    证据与过程口径
  interview/   PPT / 讲稿 / 追问
reviews/     当前评审 + 原始结果
repro/       可复现包
```

过程文档已归档到外部 `大模型后训练实习_archive_20261207`，不在当前入口。

## 7. 工程亮点

```text
1. verifier 病态 sympy 卡死 -> subprocess hard timeout -> 204/204 重跑
2. PPO s43 step312 挂死 -> partial 证据 / kill / resume 缺失 arm
3. gate -> E once -> 2seed CI/MDE -> no-go decision
```

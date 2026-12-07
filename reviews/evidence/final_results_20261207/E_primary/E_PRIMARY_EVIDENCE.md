# E primary 证据说明（2026-12-07）

## 文件

```text
reviews/evidence/final_results_20261207/E_primary/
  aggregate_v23.json
  primary_dapo_vs_grpo_2seed.json
  primary_dapo_vs_grpo_s42.json
  primary_dapo_vs_grpo_s43.json
  primary_dapo_vs_sft_s42.json
  primary_grpo_vs_sft_s42.json
  E_EVAL_DONE
```

原始每臂四 benchmark JSON 在服务器 `/workspace/logs/rl_full/eval_resume/`，服务器容器已停止，未能纳入本地；本地保留聚合 JSON 与 primary JSON。`aggregate_v23.json` 含每臂每 benchmark 的 4 个值，可复算 macro。

## E macro（pass@1）

| arm | n | macro |
|---|---:|---:|
| sft | 4 | 39.65% |
| bc | 4 | 39.69% |
| dpo | 8 | 40.26% |
| grpo | 8 | 40.62% |
| grpo_kl0 | 4 | 40.63% |
| grpo_ds_control | 4 | 40.69% |
| dapo | 8 | 40.84% |

## 方向 / estimand

PREREG §10.4：

```text
a = DAPO
b = GRPO
Δ = mean(GRPO − DAPO)
Δ < 0 表示 DAPO 更好
```

所以：

```text
Δ = -0.22pp
=> DAPO 比 GRPO 高 0.22pp
=> CI 跨 0，未观察到显著差异
```

这不是“DAPO 低 0.22pp”。此前报告若写“DAPO vs GRPO -0.22”必须补充方向。

DAPO vs SFT 的 +1.28pp 是另一条 secondary contrast；它不等于两个 macro 均值简单相减的 1.19pp，因为前者是题级 paired macro，后者是聚合均值差。

## 结论

```text
DAPO 点估计略高于 GRPO（+0.22pp）
但 CI 跨 0、|Δ|<MDE 1.5pp
=> 未观察到显著差异
```

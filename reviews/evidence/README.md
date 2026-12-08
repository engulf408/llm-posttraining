# reviews/evidence

最终结论在 `projects/project2-posttrain/reports/final/`；本目录只放原始结果与监控证据。

## 1. 最终结果

```text
final_results_20261207/
  E_primary/              E aggregate/primary
  band_holdout_*.json     B_band held-out 204
  passk_*.json            pass@k 250
  *k12.json / abstention
  *E_math500.json         1.7B scale
```

## 2. 运行监控

```text
full_monitoring/
  20261204_0625/          PPO s42 raw log
  20261204_2312_hang/     PPO s43 hang 证据
  20261206_0222_eval/     E aggregate/primary
  20261206_loo/           LOO raw
```

## 3. 使用

```text
最终结论看 `projects/project2-posttrain/reports/final/`
数字复核看本目录
旧评审/旧 gate FAIL 在外部 archive_20261207
```

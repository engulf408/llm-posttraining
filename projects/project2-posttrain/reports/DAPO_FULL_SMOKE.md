# DAPO Full 本地 Smoke（2026-12-02）

> 目的：验证 DAPO 四机制在非随机 A2 adapter 上真实可运行；**不是正式 gate 结果**。

## 配置

- 模型：`D:/models/Qwen3-0.6B-Base`
- SFT adapter：`outputs/a2_lora_r64_server`（server A2 副本）
- 数据：`data/processed/B_band_local.jsonl`（120 候选 prompt 中 band 0.2–0.8 保留 32）
- 步数：20
- `max_new_tokens=512`
- `batch_prompts=1`，`group_size=8`
- DAPO：DS fill batch、clip_low=0.2/clip_high=0.28、token-level、overlong max_len=384/buffer=128/penalty=0.2、KL=0
- seed=42

## 结果

| 字段 | 值 |
|---|---:|
| steps | 20 |
| reward_mean | 0.3603 |
| zero_var_all_mean | 0.0000 |
| batch_filled_rate | 1.0000 |
| last_eos_rate | 0.75 |
| last_trunc_rate | 0.25 |
| last_kl | 0.0 |
| last_clipfrac | 0.000586 |
| overlong_penalized_total | 118 |
| overlong_eos_penalized_total | 71 |
| dapo_token_level | true |
| dapo_dynamic_sampling | true |
| dapo_overlong_shaping | true |

D1 eval（A2 起点/同 adapter，非训练后 adapter）：
- n=150，pass@1=0.1733，format_rate=0.7133，verify_timeouts=0。

## 证据

```text
outputs/rl_smoke/dapo_a2_band/train_record.json
outputs/rl_smoke/dapo_a2_band/train_log.jsonl
outputs/rl_smoke/dapo_a2_band.log
outputs/rl_smoke/dapo_a2_band_D1.json
```

## 限制

- 本地 RTX 5070，B_band 只有 32 题，不是正式 gate 的 B_band≥300；
- 20 步只验证链路/机制，不验证收敛；
- 正式 gate 必须在 SFT P5 结束后、B_band≥300、D1 上跑 40–50 步，并由 `check_gate.py` 判 PASS；
- 本 smoke 不替代 gate，也不写“四机制已验证有效”。

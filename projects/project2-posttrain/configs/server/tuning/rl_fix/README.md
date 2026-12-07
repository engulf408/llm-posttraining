# RL gate / 消融配置映射（0.6B）

> 训练入口：`src/train_dpo.py`、`src/train_grpo.py`、`src/train_ppo.py`。  
> 评测入口：`src/eval_bench.py`；业务评测：`scripts/eval_risk_coverage.py`。  
> 所有结果必须带 `versions.json` / `gate_summary.json`，不要只留散落 JSON。

## Gate

| 方法 | config | output |
|---|---|---|
| DPO | `configs/server/tuning/rl_fix/dpo_06b_gate.yaml` | `outputs/rl_fix/dpo_06b_gate` |
| GRPO | `configs/server/tuning/rl_fix/grpo_06b_gate.yaml` | `outputs/rl_fix/grpo_06b_gate` |
| PPO | `configs/server/tuning/rl_fix/ppo_06b_gate.yaml` | `outputs/rl_fix/ppo_06b_gate` |
| DAPO full | `configs/server/tuning/rl_fix/dapo_06b_gate.yaml` | `outputs/rl_fix/dapo_06b_gate` |

## 数据角色

| 数据 | 用途 |
|---|---|
| `data/processed/B_band.jsonl` | GRPO/DAPO 训练（N1 band 0.2–0.8） |
| `data/processed/D1.jsonl` | RL 选型/早停 |
| `data/processed/D2.jsonl` | RL 通用 dev；**不选阈值** |
| `data/processed/K12_calib.jsonl` | K12 abstention τ；**不训练/不选模型** |
| `data/processed/E_*.jsonl` | 最终测试；只评一次 |

## Gate 前后顺序

```text
B_band build/validate (kept>=300, zero-var<0.35)
  -> A2 SFT D1 baseline
  -> DPO gate (best_path)
  -> GRPO gate
  -> PPO gate
  -> DAPO full gate
  -> gate_summary.json
```

## 一致性约束

- DPO/PPO/GRPO/DAPO 同 A2 起点、同 B/B_band、同 verifier、同 E；
- equal generated-token 主口径：在线 rollout + DPO/BC 离线生成 + DAPO 丢弃 token 全部记账；
- 2 seed 起步；题级 paired bootstrap 95% CI；MDE 见 `reports/evidence/PREREGISTRATION_RL_20261202.md`；
- E 只评一次，D2/K12 不反向调 E。

## 未完成/不要误用

- `dapo_06b_gate.yaml` / `dapo_06b_full.yaml` 已配 DAPO full：DS fill batch、token-level total-token、overlong soft、KL=0；
- 仍必须用非随机 adapter 跑 20–50 步 gate smoke，确认 DS 实际填满、token-level 生效、overlong 带 EOS 也生效；
- `scripts/run_rl_gate.sh` 需先通过 `ALL_SEEDS3_DONE`、D1/D2、B_band、adapter 校验。

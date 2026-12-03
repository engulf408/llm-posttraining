# Gate 判据修订 v2.3.8：PPO EOS 改为 last-20 聚合

> 触发：v2.3.7 gate FAIL，唯一失败项 `ppo:eos>0.05`，actual=0.0。
> 诊断：`reviews/final/ppo_eos_diagnosis_20261203.md`。
> 状态：修订已代码化；待团队会签后，只重跑一次完整四方法 gate。

## 1. 为什么不是“直接降阈值”

PPO 最后 5 步：

```text
0.5, 0.5, 0.25, 0.25, 0.0
```

前面多次出现 0.25–1.0 的 EOS；最后一步刚好 4/4 全截断。

但 4 条 rollout 的 last-step EOS 波动很大：

```text
p=0.1 时，4 条全不 EOS 概率约 65.6%
```

所以旧判据 `last_eos_rate > 0.05` 不是“PPO 是否可训练”的稳定估计。

## 2. 修订内容

### 2.1 train_ppo 记录

新增：

```text
eos_count_total
samples_total
eos_rate_mean
eos_rate_last20
trunc_rate_last20
```

### 2.2 check_gate

三种方法统一：

```text
grpo:eos_last20 > 0.05
ppo:eos_last20  > 0.05
dapo:eos_last20 > 0.05
```

只诊断：

```text
*:eos_last_step
*:trunc_last20
```

`train_grpo` 也补：

```text
eos_count_total / trunc_count_total / samples_total
eos_rate_mean / eos_rate_last20 / trunc_rate_last20
```

阈值**不降低**；只是把估计从 4 条 rollout 换成最后 20 步、约 80 条 rollout 的加权聚合。

### 2.3 实际聚合值（v2.3.7 PPO log 复算）

```text
all 40 steps：160 samples，eos_count≈75，eos_mean=0.46875
last 20 steps：80 samples，eos_mean=0.4000
last 10 steps：40 samples，eos_mean=0.3750
last 5 steps：20 samples，eos_mean=0.3000
```

因此若 train_ppo 记录正确，`eos_rate_last20=0.40 > 0.05`，修订后会 PASS；但重跑仍需按新产物验证。

### 2.4 仍保留

```text
reward_mean > 0.1
no NaN
kl <= 0.1
clipfrac <= 0.5
value_loss_reduction >= 0.3 或 EV > -1
```

## 2.5 原始 FAIL 归档

v2.3.7 FAIL 原始证据已归档：

```text
reviews/gate_v237_fail_20261203/
  gate_decision.json
  gate_summary.json
  versions.json
  四方法 train_record.json
  ppo_06b_gate_train_log.jsonl
  run_rl_gate_v237.log
```

## 3. 重跑纪律

```text
1. 保留 v2.3.7 FAIL 原始证据；
2. 在 clean tag（计划 rl-v23.8）上只重跑一次完整四方法 gate；
3. 不得只重跑 PPO 拼结果；
4. 新 gate versions 记录 commit/tag/band pairs/B_band sha；
5. PASS 后才 final sign-off / full。
```

## 4. 如果 last20 仍 FAIL

则：

```text
gate = FAIL
```

处理：

- **不启动 full**；
- 不把 PPO 改成 diagnostic 后放行；
- 不做“DAPO 单独绕过 gate”；
- 只能重新会签新的 gate 语义，或停止 full；
- PPO 结论如实写“gate 不稳定”。

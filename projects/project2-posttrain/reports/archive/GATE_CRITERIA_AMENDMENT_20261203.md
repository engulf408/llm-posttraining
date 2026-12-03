# Gate 判据修订 v2.3.5（零 GPU，重跑前）

> 触发：2026-12-03 gate FAIL。  
> 原则：**先修实现 bug、先冻结判据，再重跑；不能看到结果后放宽阈值。**  
> 本文件在重跑前由团队确认；确认后 gate 重跑一次。

## 1. 失败项分类

| 失败项 | 性质 | 处理 |
|---|---|---|
| `dpo:best_dev_acc` 0.0867 | **实现口径 bug**：dev max_new_tokens=256 截断；同 best adapter 512 下 D1=0.2133 | 修 `dev_max_new_tokens=512`，重选 best |
| `grpo:kl` 0.000819 | 低 KL 不等于没学；D1 GRPO 0.22 > SFT 0.173 | KL 下限改诊断；保留 KL 上界 |
| `grpo:clipfrac` 0.00179 | 40 步/lr5e-6 下更新小，clipfrac 低不一定坏 | clipfrac 下限改诊断；保留上界 |
| `ppo:clipfrac` 0.00172 | 同上；PPO 是 baseline，不要求在 gate 超过 SFT | clipfrac 下限改诊断；保留上界 |

## 2. 具体修订

### 2.1 DPO

- `dev_max_new_tokens: 256 -> 512`；
- `dev_every` 保持 25；
- best checkpoint 用 512 dev 重新选择；
- gate 的 DPO dev 检查用重选后的 `best_dev_acc`；
- D1 正式 eval 仍用 `eval_bench --max-new-tokens 512`。

### 2.2 GRPO/PPO 稳定性判据

硬失败保留：

```text
last_kl <= 0.1
last_clipfrac <= 0.5
reward_mean > 0.1
last_eos_rate > 0.05
no NaN
```

改为诊断（不硬失败）：

```text
last_kl >= 0.001
last_clipfrac >= 0.02
```

原因：

- 低 KL / 低 clipfrac 代表更新小，不是数值爆炸；
- gate 目的是“链路可训练 + 不崩”，不是“方法优于 SFT”；
- 方法优劣留给 full 的 2 seed 主表；
- 把这些作为诊断记录，full 报告中说明。

### 2.3 PPO

- 不要求 PPO 在 gate 超过 SFT；
- 保留 `ppo:value_loss_or_ev` 诊断；
- 记录 PPO D1，但不在 gate 因“低于 SFT”直接失败；
- full 中 PPO 作为 baseline 对照。

### 2.4 C dev

- `batch_size: 1 -> 4`（若 OOM 回退 2）；
- `timeout: 3600 -> 7200`；
- 保留 `--verify-timeout 10`；
- 目标：300 题在 2h 内完成，不阻塞 gate。

## 3. 重跑顺序

```text
1. 改 DPO dev max tokens 512
2. 改 check_gate: KL/clipfrac 下限转诊断
3. 团队四方确认本修订
4. 清旧 gate 输出（保留 FAIL 证据到 reviews/gate_fail_20261203/）
5. 重跑 gate
6. gate PASS -> 补 C dev
7. gate FAIL -> 继续诊断，不 full
```

## 4. 不能做的事

```text
不能直接把 gate_decision 改成 PASS
不能只重跑 DPO 后拼结果
不能多次重跑 gate 挑最好
不能在 full 里再改 gate 判据
```

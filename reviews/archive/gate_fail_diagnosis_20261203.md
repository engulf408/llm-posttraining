# Gate FAIL 诊断（2026-12-03，零 GPU）

## 0. 结论

**Gate 失败不是“模型完全没学”，主要是一个实现口径问题 + 两个 gate 判据问题；当前不能直接 full。**

- Gate 结束：`2026-12-03 00:18 UTC`（08:18 CST）
- decision：**FAIL**
- Full：被正确阻断，未启动
- GPU：已空闲

---

## 1. 失败项与证据

| 检查 | actual | expected | 判断 |
|---|---:|---:|---|
| `dpo:best_dev_acc>=sft-2pp` | 0.0867 | ≥0.1533 | **DPO dev 口径问题** |
| `grpo:kl range` | 0.000819 | [0.001, 0.1] | 低但非零；判据偏严 |
| `grpo:clipfrac range` | 0.00179 | [0.02, 0.5] | 低但训练在学 |
| `ppo:clipfrac range` | 0.00172 | [0.02, 0.5] | PPO 需单独看 |

D1 pass@1：

```text
SFT    0.1733
DPO    0.2133
GRPO   0.2200
PPO    0.1200
DAPO   0.1933
```

DAPO gate 指标正常：

```text
reward_mean          0.335
zero_var_all_mean    0.0125
batch_filled_rate    1.0
overlong_eos_penalized 146
token_level          true
kl                   0.0
nan                  false
```

---

## 2. DPO dev 0.0867 的根因

### 2.1 证据

DPO train_record：

```text
steps: 100
best_dev_acc: 0.08666666666666667
best_step: 100
best_path: .../dpo_06b_gate/best
```

DPO dev 日志：

```json
{"step":100,"dev":{"pass@1":0.0867,"n":150,"avg_len":250.67,"eos_rate":0.0867}}
```

而 gate 的 D eval 对同一个 `best` adapter 得到：

```text
DPO D1 pass@1 = 0.2133
```

### 2.2 根因

训练内 dev 评测使用：

```yaml
dev_max_new_tokens: 256
```

gate 正式 eval 使用：

```text
max_new_tokens=512
```

DPO 回答在 256 token 处被截断，EOS 率只有 0.0867，dev pass@1 被低估；因此 `best_dev_acc` 也低。

**这不是 DPO 模型本身只有 8.67% 的能力；同一 best adapter 在 512 token 下是 21.33%。**

修复方向：

1. `dev_max_new_tokens: 512`；
2. 重新选 best checkpoint；
3. 重新跑 gate 的 DPO dev 检查；
4. 不要用 256-token dev 结果做 gate 决策。

---

## 3. GRPO/PPO clipfrac 低

- GRPO 最后 40 步 `clipfrac` 约 0.0003–0.0022；
- PPO 最后 40 步 `clipfrac` 约 0.0012–0.0029；
- 二者都低于 gate 的 `[0.02,0.5]`。

但 GRPO D1：

```text
0.220 > SFT 0.173
```

说明不是“完全没学”。

更合理的解释：

- 40 步 gate、学习率 5e-6，策略更新幅度小；
- clipfrac 低是“没有大量越界”，不是坏事；
- 用 clipfrac 下限判断“是否学习”本身不合适。

**注意：不能看到结果后直接放宽阈值。** 需要先写 gate 判据修订记录，再由团队确认，再重跑。

---

## 4. PPO 的独立问题

PPO D1：

```text
0.120 < SFT 0.173
```

PPO value loss 降低，但 explained_var 仍为负；PPO 在 gate 上没有超过 SFT。

这可能是：

- PPO 对 0.6B/40 步太敏感；
- value head 冷启动；
- G=4 + 500/250 步的 equal-token 还没到 full；
- 也可能 PPO 不适合作为这个设置的主方法。

**建议：** PPO 不因 clipfrac 单独失败，但应在 gate 诊断里单列“PPO 未超过 SFT”，不能把它当成通过。

---

## 5. C dev 超时

C watcher：

```text
start 2026-12-03T01:19:35Z
进度 99/300，elapsed 2469s
timeout 3600s，exit=124
```

按 25s/题估算：

```text
300 × 25s ≈ 7500s ≈ 2.1h
```

3600s timeout **明显不够**，不是样本卡死。

修复：

```text
batch_size=4 或 8
timeout=7200s
或 vLLM
```

C 仍是 13/14，不影响 gate 结论，但影响 SFT 表完整性。

---

## 6. 建议的下一步

### 先做（零 GPU / 小诊断）

1. 修 `dpo_06b_gate.yaml` 的 `dev_max_new_tokens: 256 -> 512`；
2. 重算 DPO best checkpoint 的 dev；
3. 写 gate 判据修订说明：
   - DPO dev 使用 512；
   - clipfrac 下限改为诊断，不作为“未学习”硬失败；
   - 学习信号用 D1 pass@1 / reward / KL，而不是 clipfrac 下限。
4. 团队确认后重跑 gate。

### 不要做

```text
不要直接 full
不要直接放宽阈值后重跑
不要把 DPO dev 0.0867 当成模型真实能力
不要用 C 超时阻塞 gate
```

---

## 7. 当前状态

```text
SFT：完成
Gate：FAIL，已定位主要问题
C dev：超时，仍缺
Full：未启动
GPU：空闲
```

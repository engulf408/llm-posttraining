# PPO EOS=0 Gate 失败诊断（v2.3.7）

## 0. 结论

**不是 PPO 完全没学，也不是 EOS token 配置错误；是 gate 用“最后一个 step 的 4 条 rollout”判断 EOS，噪声过大。**

当前 gate：

```text
decision = FAIL
唯一失败 = ppo:eos>0.05
actual = 0.0
```

PPO 的 EOS 并非全程为 0：

```text
前 40 step 中多次出现 eos_rate = 0.25 / 0.5 / 0.75 / 1.0
最后 5 step：0.5, 0.5, 0.25, 0.25, 0.0
```

最后一步刚好 4/4 全部截断，因此 `last_eos_rate=0.0`。

---

## 1. 证据

### D1 评测

```text
SFT  0.1733
DPO  0.2067
GRPO 0.2333
PPO  0.1667
DAPO 0.1933
```

PPO：

```text
format_rate = 0.4933
D1 pass@1 = 0.1667
```

PPO 是弱 baseline，但不是“完全没输出”。

### PPO 训练日志

最后 5 步：

| step | eos | trunc | avg_len |
|---:|---:|---:|---:|
| 36 | 0.50 | 0.50 | 434.8 |
| 37 | 0.50 | 0.50 | 410.8 |
| 38 | 0.25 | 0.75 | 502.8 |
| 39 | 0.25 | 0.75 | 479.3 |
| 40 | **0.00** | **1.00** | 512.0 |

其他 step 也出现过 0：

```text
step 8, 27, 32, 33
```

说明 0 EOS 是 **间歇性截断**，不是恒定配置错误。

---

## 2. 根因

### 2.1 gate 判据只看最后一个 batch

`check_gate.py`：

```text
ppo:eos>0.05
实际读 ppo_06b_gate.last_eos_rate
```

而 `last_eos_rate` 来自：

```text
最后一个 step 的 4 条 rollout
```

4 条样本的 EOS 是二项分布；当真实 EOS 概率约 0.5 时，4 条全不结束的概率约：

```text
0.5^4 = 6.25%
```

所以这个判据本身有约 6% 的假失败概率。

### 2.2 PPO 确实有截断倾向

虽然不是全程 0，但 PPO 的 trunc_rate 多次达到 0.5–1.0，平均长度接近 450–512。

这可能是：

- PPO 策略偏向长回答；
- value/advantage 训练不稳定；
- max_new_tokens=512 下长尾被截断。

所以不能简单说“PPO 没问题”；应写：

> **PPO 弱、截断偏高；gate FAIL 的直接原因是 last-step 判据噪声。**

---

## 3. 建议修订

### 3.1 记录聚合 EOS

PPO 训练日志/record 增加：

```text
eos_count_total
samples_total
eos_rate_mean = eos_count_total / samples_total
eos_rate_last5
```

### 3.2 gate 用聚合指标

推荐：

```text
ppo:eos_mean > 0.05
```

同时保留：

```text
ppo:eos_last_step 只诊断
ppo:trunc_mean 只诊断
```

这样不会因为 4 条 rollout 的偶然全截断而误杀。

### 3.3 不做的

```text
不直接把阈值 0.05 降到 0
不只重跑 PPO 拼结果
不看结果后随手放宽
```

### 3.4 如果修订后仍 FAIL

则说明 PPO 真的不适合当前 0.6B/40 步 gate，应：

- 把 PPO 标为“gate 不稳定 baseline”；
- 不因 PPO 阻塞 DAPO 主实验；
- 但 full 主表仍要如实报告 PPO。

---

## 4. 当前状态

```text
Gate v2.3.7：FAIL（仅 PPO last-step EOS）
Full：未启动
C：14/14
GPU：空闲
```

下一步：

```text
1. 团队会签 EOS 聚合判据修订
2. 改 train_ppo 记录 eos_count/samples
3. 改 check_gate 用 eos_mean
4. 重跑一次完整四方法 gate
5. PASS 后才 final sign-off / full
```

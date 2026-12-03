# DAPO 四机制实现审计（task-69，2026-12-03 18:40）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：`src/train_grpo.py`、`src/grpo.py`、`src/dapo.py`、`configs/server/tuning/rl_fix/dapo_06b_gate.yaml`、`dapo_06b_full.yaml`、`reviews/gate_fail_20261203/dapo_06b_gate_train_record.json`
- 结论：**通过（实现层面）**。四机制均是真实代码路径，不是只解析 flag；但 **不能声称四机制都已有效**：token-level 相对现有 GRPO 可能 no-op，clip-higher/DS 在 gate 上作用很小，overlong 实际生效，KL=0 实际生效。

## 0. 逐项代码证据

### 1) Dynamic Sampling：过滤全对/全错 + 继续采样填 batch
- `train_grpo.py:104-169`：
  - `while len(accepted_group_rewards) < bs and attempts < dapo_max_attempts`（`:115`）；
  - 每次重新采样 `need` 个 prompt（`:116-117`）；
  - `valid = ... 0.0 < sum(group_rewards) < G`（`:162`）；
  - 无效 group：`dropped_groups += 1`、`dropped_groups_tokens += ...`（`:163-166`）；
  - 有效 group 才进入 `accepted_group_rewards/accepted_group_samples`（`:167-169`）；
  - 训练时 `batch_filled = len(accepted_group_rewards) >= bs`（`:205`），记录 `batch_filled_rate`（`:314`）。
- `dapo.py:11-19` 有 `dynamic_sample_keep()` 判定函数，但 `train_grpo.py` 实际使用内联 `valid` 判断，不是调用该 helper；**不是 no-op**，但 helper 目前是死代码/单测对象。
- Gate 证据：`dapo_06b_gate_train_record.json:9-10` `batch_filled_rate=1.0`、`zero_var_all_mean=0.0125`；说明有 pre-filter zero-var 并填满 batch。`run_rl_gate.log` 有每步 attempts/dropped（train_record 只存 rate，未存 attempts/dropped 总量）。

**风险**：`dapo_max_attempts=4`（gate/full config `:22`）不是“无限直到填满”；若 4 次后仍不足，代码会在**非空但 underfilled** 时继续训练（`:202-205` 只记录 False，不报错），或在全空时 skip 该步。gate 上 `batch_filled_rate=1.0`，但 full 需记录 underfill；严格说不是“保证填满”。

### 2) Clip-Higher：实际使用 0.2/0.28 非对称 clip
- `grpo.py:47-52`：
  - `low = clip_low if not None else clip`、`high = clip_high if not None else clip`；
  - `clipped = torch.clamp(ratio, 1.0 - low, 1.0 + high) * advantages`；
  - `policy_loss=-min(unclipped, clipped)`；
  - `clipfrac` 用 `ratio < 1-low` 或 `ratio > 1+high`（`:60-61`）。
- `train_grpo.py:82-84` 读取 `clip_low/clip_high`；`:235-244` 作为参数传入 `grpo_loss`。
- gate/full configs 均 `clip:0.2, clip_low:0.2, clip_high:0.28`（gate `:11-13`，full `:11-13`）。
- Gate 证据：`last_clipfrac=0.000949`（`dapo_06b_gate_train_record.json:20`），说明有 clipping 统计，但 40 步/lr5e-6 下极少数 ratio 越界；**clip-higher 的 upper 0.28 在 gate 上几乎不触发**。

**风险**：实现正确，但 gate 上效果接近 no-op；full/LOO 才能判断 0.28 是否实际起作用。`clip_low/high` 未写入 gate train_record（只在 config/train_log），报告需引用 config。

### 3) Token-Level Loss：total-token 归一化
- `train_grpo.py:227` `total_tokens = sum(mask.sum())`；
- `:229-248` 每个 sample：
  - `loss = grpo_loss(...)`；`grpo_loss` 本身返回 token 均值（`grpo.py:51-53`）；
  - `weight = int(mask.sum()) / total_tokens`（`:246`）；
  - `(loss * weight).backward()`（`:247`）；
  - 数学上 `Σ (token_sum_i / n_i) * (n_i / N) = Σ token_sum_i / N`，即 total-token 归一化；
  - `dapo_token_level` 为 true 时使用该权重，否则 `1/n_updates`（样本平均）。
- gate/full config `dapo_token_level: true`（gate `:23`，full `:23`）。
- gate 证据：`dapo_token_level=true`（train_record `:16`）。

**风险**：现有 `grpo_loss` 本身已是 token-level ± existing GRPO baseline 也是 token-level；DAPO 的 total-token 与 sample-level 只在**多序列长度不等**时不同。若 GRPO baseline 已是 token-level，则 DAPO token-level 在 LOO 中可能 no-op；不能据此声称机制贡献。

### 4) Overlong Soft Penalty：带 EOS 也罚
- `dapo.py:22-39`：
  - `len > max_len` 时 `frac = min(1, (len-max_len)/buffer_len)`；
  - `reward -= penalty_factor * frac`；
  - 不检查 EOS，带/不带 EOS 都按长度罚（`:35-38`）。
- `train_grpo.py:145-157`：先按 `len(kept) > overlong_max_len` 计数 `overlong_penalized`，若 `hit_eos` 加 `overlong_eos_penalized`；再调用 `overlong_adjusted_reward` 实际改 reward；
- `:282-283` 记录每步计数，`:315-316` 汇总 `overlong_penalized_total`/`overlong_eos_penalized_total`；
- configs `overlong_max_len=384, buffer=128, penalty=0.2`（gate/full `:19-21`）。
- gate 证据：`overlong_penalized_total=248`、`overlong_eos_penalized_total=146`（train_record `:11-12`）；说明不是只解析 flag，确实有大量超长惩罚，且 146 条带 EOS 也罚。

**风险**：penalty 只作用于 reward，不改变 advantage 计算方式；soft penalty 在 384–512 区间最大 0.2，可能被正确性 reward 抵消；full 需报告长度/奖励分布。

### 5) KL=0：实际不引入 ref KL
- gate/full config `kl_coef: 0.0`（gate `:14`，full `:14`）；
- `train_grpo.py:85` 读取；`:235-245` 传入 `grpo_loss`；
- `grpo.py:54-57` 只有 `ref_logps is not None and kl_coef > 0` 才计算并加 KL；`kl_coef=0` 时 `kl=0`，loss 不含 ref KL；
- gate 证据：`last_kl=0.0`（train_record `:19`）。

**风险**：ref model 仍加载并做 ref forward（`:218`），用于记录/未来对照；KL=0 是**真的不加惩罚**，不是“ref 未计算”。full 仍应保留 ref 作为稳定性诊断。

## 1. 是否可声称“DAPO 四机制实现”

**可以声称“实现”**（代码路径真实、flag 被消费、gate 记录有对应字段）；但**不能声称“四机制均有效/均有贡献”**：
- `token-level` 相对现有 GRPO 可能是 no-op；LOO 必须如实报。
- `clip-higher` gate 上 clipfrac≈0.00095，upper 0.28 几乎不触发；full/LOO 才能判断。
- `DS` gate 上 zero-var 1.25%、batch_filled=1.0；B_band 已是 0.2–0.8，DS 可丢弃的 group 少；full 需记录 dropped/attempts。
- `overlong` gate 实际罚 248 条（146 带 EOS），**不是 no-op**；但 soft 幅度有限。
- `KL=0` 实际关闭；与 GRPO+KL0 控制配合可拆 KL 混杂。

## 2. P1/P2（实现证据缺口，不是 P0）

1. **gate train_record 缺 `attempts`/`dropped_groups`/`dropped_groups_tokens` 汇总**：只存 `batch_filled_rate`；需从 `train_log` 补聚合，或加进 record，便于审计 DS。
2. **gate train_record 缺 `clip_low/clip_high`**：只在 config/train_log；建议 record 冗余。
3. **DS underfill**：`dapo_max_attempts=4` 后可能 underfilled；建议 full 加 `batch_filled=False` 计数/失败阈值，或无限重试到 bs。
4. **token-level no-op 风险**：现有 GRPO 已 token-level；LOO 必须写“未观察到贡献”，不得把 total-token 当已验证增益。
5. **clip-higher 低触发**：gate clipfrac 0.00095；full 报告 clipfrac/upper-bound 触发率，否则机制 2/3 可能实际 no-op。

## 3. 结论

**通过（实现层面）**：`train_grpo.py:104-169` DS、`:235-248` token-level、`dapo.py:22-39` overlong、`grpo.py:47-52` clip-higher、`configs` KL=0 均为真实代码路径，gate train_record 有 `batch_filled_rate=1.0`、`overlong_penalized_total=248`/EOS=146、`dapo_token_level=true`、`last_kl=0` 证据。  
**不得写“四机制全部有效”或“均显著贡献”**；只可写“四机制已实现，其中 overlong/KL=0 有 gate 激活证据，token-level/clip-higher 存在 no-op/低触发风险，DS 在 B_band 上丢弃空间有限；以 LOO 和 full 报告为准”。

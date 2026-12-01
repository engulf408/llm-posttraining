# RL 代码修复与 gate 实验计划（2026-12-02）

> 范围：只修 RL 阶段（DPO/GRPO/PPO）与其配置/测试。
> 边界：**不改 SFT 定稿文件**（`src/train_sft.py`、`SFTDataset`、SFT 配置）。
> 目的：把旧 RL 结果从“方法结论”降级为“待验证”，并给出一套可执行的 gate。

## 0. 结论

旧版 RL 实验存在 P0/P1 问题：

1. PPO 无 ref / KL，且每 prompt 只采 1 条（设计 G=4）；
2. GRPO/PPO rollout 与 old logprob 在 `train()` 模式下计算，LoRA dropout 使 old/new 口径不一致；
3. **old/ref/new logprob 使用 decode 后重新 tokenize 的文本，且未生成 EOS 时人工补 EOS**（P0-1，已修：改为实际 sampled token ids）；
4. response 右截断可能丢 EOS，reward 与 logprob 错位；
5. DPO 的 lr/β 配方、无 SFT replay、无 dev 早停；
6. GRPO 大量 zero-variance group，没有 N1 难度过滤；
7. 单 seed、数据/算力未对齐。

本轮先修代码，再跑小步 gate；**不直接重跑 250 步**。

## 1. 代码变更

| 文件 | 变更 |
|---|---|
| `src/rl_utils.py` | 新增：保留 EOS 的文本编码（DPO 用）；**`sequence_logps_from_ids`：old/ref/new 直接用实际 sampled token**；`trim_generated_ids`；eval pass@1 |
| `src/ppo.py` | PPO loss 增加可选 `ref_logps` / `kl_coef`（k3 KL）；记录 approx_kl |
| `src/train_grpo.py` | rollout/old/ref 在 `eval()` 下；更新阶段 `train()`；old/ref/new 用实际 token ids；EOS/长度/zero-var/KL/clipfrac/grad norm 日志 |
| `src/train_ppo.py` | 加 ref model；G 默认 4；KL；eval rollout；实际 token logprob；加 EV；记录 reward/EOS/trunc/长度/policy/value/entropy/clipfrac/KL |
| `src/train_dpo.py` | 保留 EOS 截断；low-lr + β 可配；SFT replay；dev 早停；checkpoint；margin/acc/replay/dev 日志 |
| `scripts/build_grpo_band.py` | 新增 N1 静态难度过滤（pass rate 0.2–0.8） |
| `scripts/run_rl_gate.sh` | gate 编排：band → DPO → GRPO → PPO；检测 SFT 队列时拒绝启动 |
| `configs/server/tuning/rl_fix/*.yaml` | 新 gate 配置，不覆盖旧结果 |
| `tests/test_rl_utils.py` | EOS 截断/mask/PPO KL 单测 |

## 2. 本地 smoke（RTX 5070 12G；只验证链路，不用于结果）

命令：

```powershell
cd projects/project2-posttrain
E:\anaconda\envs\qwen\python.exe -u src\train_grpo.py --config configs\local\rl_smoke_grpo.yaml --max-steps 1 --limit 1
E:\anaconda\envs\qwen\python.exe -u src\train_ppo.py  --config configs\local\rl_smoke_ppo.yaml  --max-steps 1 --limit 1
E:\anaconda\envs\qwen\python.exe -u src\train_dpo.py  --config configs\local\rl_smoke_dpo.yaml  --max-steps 1 --limit 2
```

结果：

| 脚本 | 结果 |
|---|---|
| GRPO | 1 step 跑通；reward=0，zero_var=1.0（smoke adapter 随机，正常）；kl≈0.0002；trunc_rate=1.00（32 token 未生成 EOS，未被人工补 EOS）；peak≈2.51GB |
| PPO | 1 step 跑通；G=2；kl≈0.0002；value_loss≈0.91；EV≈-8.1（随机 value head，正常）；peak≈2.52GB |
| DPO | 1 step 跑通；replay_loss≈1.30；dev 早停已真触发（2 steps、patience=1，best_step=1）；peak≈2.88GB |

单测：**208 passed**（新增 trim/actual-token 边界测试）。

## 3. Gate 配置

### DPO

```text
configs/server/tuning/rl_fix/dpo_06b_gate.yaml
```

- lr=5e-6；β=0.3；
- 30% SFT replay；
- D dev 每 25 步评测，patience=3；
- 100 steps 上限；
- checkpoint 每 25 步；
- 训练结束记录 `best_path/best_step`，gate 优先评估 `best/`；
- replay 固定 batch_size=1（bs>1 的相对权重需另行重标定）。

### GRPO

```text
configs/server/tuning/rl_fix/grpo_06b_gate.yaml
```

- B_band（N1 pass rate 0.2–0.8）；
- G=8，40 steps；
- max_new_tokens=512，记录 trunc_rate；
- eval rollout + 实际 token 的 old/ref logprob；
- 记录 zero_var / KL / clipfrac / EOS。

### PPO

```text
configs/server/tuning/rl_fix/ppo_06b_gate.yaml
```

- G=4；
- ref + KL=0.02；
- 40 steps；
- max_new_tokens=512，记录 trunc_rate；
- eval rollout + 实际 token 的 old/ref logprob；
- 记录 value loss / entropy / clipfrac / KL / EV / EOS。

## 4. Gate 执行

先等 SFT 3-seed 队列结束，再执行：

```bash
cd /workspace/project2-posttrain
bash scripts/run_rl_gate.sh
```

脚本会：

1. 用 A2 SFT adapter 在 B 上采 N1=8，生成 `B_band.jsonl`；
2. DPO gate；
3. GRPO gate；
4. PPO gate；
5. 产物写到 `/workspace/outputs/rl_fix/`。

## 5. Gate 判据（预注册）

**前置检查**：

- DPO pairs、A replay、D dev、B/A adapters 全部存在；
- `B_band.jsonl` kept ≥300，band=0.2–0.8；
- SFT 3-seed 已结束（`ALL_SEEDS3_DONE` 且无 SFT 进程）；
- gate adapter 固定为 A2 作代表；final 结果需用最终 selected adapter 重跑；
- 记录 adapter/tokenizer/commit hash。

| 方法 | 通过（全部满足） | 失败（任一） |
|---|---|---|
| DPO | 用 best checkpoint；dev pass@1 ≥ SFT−2.0；train acc/margin 非退化；replay loss 不持续上升；无 NaN | dev 低于 SFT−3；NaN；replay 无效；best 未记录 |
| GRPO | reward mean（近 10 步）>0.10；zero_var <0.35；EOS rate >0.05；KL∈[0.001,0.1]；clipfrac∈[0.02,0.5]；avg_len<2×SFT；无 NaN | reward 恒 0；zero_var≥0.45；EOS=0 且长度顶满；KL>0.2/NaN |
| PPO | reward mean>0.10；EOS rate>0.05；KL∈[0.001,0.1]；clipfrac∈[0.02,0.5]；value loss 下降≥30% 或 EV>-1（诊断）；entropy>0.5×初始；avg_len<2×SFT；无 NaN | reward 恒 0；EOS=0 且长度顶满；KL>0.2/NaN；value loss 爆；EV≤-1 |

> 这些判据只判断“能否学习/链路是否正确”，不判断“方法是否优于 SFT”。通过后才允许 full 250 步/多 seed。

## 6. 已知限制

- 本地 smoke 使用了 1-step adapter，不能解读效果；
- gate 尚未在 4090 上执行（SFT 3-seed 队列占用 GPU）；
- gate 的 B_band 默认 limit=1000，只用于链路验证；
- DPO 的 SFT replay 比例/lr/β 仍需小网格；
- PPO 的 value clip/advantage normalization 尚未加（先验证主链路）；
- 单 seed/置信区间问题仍未解决。

## 7. 不改 SFT 的核对

```bash
git diff --name-only | grep -E 'train_sft.py|SFTDataset|configs/server/phase_a'
```

预期：没有由本轮 RL 修复引入的 SFT 改动。
（工作区中已有的 `train_sft.py`/`debug_a1.yaml` 改动来自之前本地调试，不是本轮修改。）

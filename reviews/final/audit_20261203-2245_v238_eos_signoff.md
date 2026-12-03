# v2.3.8 EOS 修订最终会签（task-75，2026-12-03 22:45）

- 审核人：审核智能体 auditor（只读；未跑 GPU）
- 对象：commit `db5f56f`（v2.3.8 EOS 修订）、`GATE_CRITERIA_AMENDMENT_V238.md`、`train_ppo.py`、`train_grpo.py`、`check_gate.py`、`reviews/gate_v237_fail_20261203/`
- 结论：**通过（EOS 修订可放行；尚无 full 放行）**。执行约束：clean tag 后只重跑一次完整四方法 gate；last20 仍 FAIL 即 gate FAIL、不启动 full、不做 DAPO 绕过。

## 0. 核验证据

### 1) v2.3.7 FAIL 原始证据已归档
- `reviews/gate_v237_fail_20261203/`：`gate_decision.json`=FAIL、`gate_summary.json`、`versions.json`、四方法 train_record、PPO train_log、`run_rl_gate_v237.log` 齐全。
- 失败检查唯一为 `ppo:eos>0.05` actual=0.0；PPO record `last_eos_rate=0.0`、`last_trunc_rate=1.0`、D1 0.1667/format 0.4933，与诊断一致。

### 2) 从 v2.3.7 PPO log 独立复算聚合 EOS
- 40 步、160 samples：`eos_count_total=75`，`eos_rate_mean=0.46875`；
- last20：80 samples，`eos_rate_last20=0.400`；
- last10：40 samples，0.375；last5：20 samples，0.300；
- last5 rates=`0.5,0.5,0.25,0.25,0.0`，最后一步 4/4 截断、trunc=1.0。
- 与 `GATE_CRITERIA_AMENDMENT_V238.md` 的数字一致；`0.400 > 0.05`，说明聚合判据不会被最后一步 4 条 rollout 的噪声误杀。

### 3) 代码实现
- `train_ppo.py:305-324`：`eos_count_total/trunc_count_total/samples_total/eos_rate_mean/trunc_rate_mean/eos_rate_last20/trunc_rate_last20`，`_weighted_last_k` 按 `samples` 加权；
- `train_grpo.py:314-340`：同组字段；`_samples` 对 GRPO 用 `valid_samples`，DAPO skip 行 0 samples 不计入；
- `check_gate.py:61-64,75-78,93-96`：GRPO/PPO/DAPO 统一 `eos_last20>0.05`；`last_eos`/`trunc_last20` 为 diagnostic；阈值仍 0.05，未降低；
- 其他硬判据保留（reward/no NaN/KL 上界/clipfrac 上界/PPO value-loss 或 EV/DAPO 各项）。

### 4) 失败语义
- `GATE_CRITERIA_AMENDMENT_V238.md §4`：last20 仍 FAIL → gate FAIL、不启动 full、不改 PPO diagnostic 放行、不做 DAPO 单独绕过；只能重新会签 gate 语义或停止 full。与要求一致。
- 只允许一次完整四方法重跑；禁止只重跑 PPO/拼接结果；clean tag 后再跑。

## 1. P0/P1

**P0：无。**
- v2.3.7 FAIL 证据归档、聚合判据、实际聚合值、失败语义均闭环。
- 唯一执行前置：clean tag（计划 `rl-v23.8`）→ 一次完整四方法 gate；这是流程要求，不是代码缺陷。

**P1（不阻塞会签）**
- 报告需同时列“原始 last-step FAIL → last20 修订 → 新 PASS/FAIL”；PPO trunc_mean/last20 必须列诊断（当前 trunc 偏高）。
- PPO D1 0.1667<SFT 0.1733：gate 只证明链路，不证明 PPO 学习/优于 SFT；full 报告如实写弱 baseline。
- 新 gate 的 `versions.json` 仍需补 `GATE_TAG/GATE_COMMIT` 为 v2.3.8/tag（此前已修默认，但需在 rerun 产物确认）。
- 若 last20 仍 FAIL：按 §4 停 full/重会签，不启用“PPO diagnostic 放行”。

## 2. 结论

**通过（EOS 修订最终会签）**。可打 clean tag 并按 v2.3.8 只重跑一次完整四方法 gate；本次不是 full 放行/final sign-off，full 仍需 gate PASS 后另行决定。task-75 保持 in_progress。

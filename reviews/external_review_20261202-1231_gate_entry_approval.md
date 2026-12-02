# 外部 gate-entry 审批 v2.2（task-45）

- 审批人：`auditor2`（只读；只写本报告）
- 时间：2026-12-02 12:31（Asia/Shanghai）
- 对象：v2.2 plan/FROZEN/PREREG、DAPO full B_band smoke、`check_gate.py`、`run_rl_gate.sh`、DAPO full/LOO 配置
- 问题：是否允许 SFT P5 结束后跑 0.6B gate（DPO/PPO/GRPO/DAPO）？这是 **gate-entry**，不是 final sign-off。

---

## §0 结论

**不允许（当前预注册 gate 会因 DAPO clipfrac 判据直接 FAIL）；最小 P0 修完后即允许。**

只差 **一个 gate 判据**，不是设计/实现/数据问题。修完即可在 SFT P5 后开 gate；gate PASS 后再 final sign-off。

---

## §1 DAPO B_band smoke 核验

`outputs/rl_smoke/dapo_a2_band/train_record.json`（20 步、B_band_local、max512）：

| 项 | 值 | gate 要求 | 判定 |
|---|---:|---|---|
| reward_mean | 0.360 | >0.10 | ✅ |
| zero_var_all_mean | 0.000 | <0.35 | ✅ |
| batch_filled_rate | 1.000 | ≥0.9 | ✅ |
| last_eos_rate | 0.750 | >0.05 | ✅ |
| last_kl | 0.000 | =0（DAPO 例外） | ✅ |
| last_clipfrac | **0.000586** | **[0.02, 0.5]** | ❌ |
| overlong_penalized_total | 118 | 启用 | ✅ |
| overlong_eos_penalized_total | **71** | 带 EOS 也生效 | ✅ |
| dapo_token_level | true | true | ✅ |
| dapo_dynamic_sampling | true | true | ✅ |

- smoke 本身是干净的：steps=20、batch_fill=1.0、EOS=0.75、KL=0、overlong 带 EOS 71；这解决了上一轮“证据不完整/EOS=0/underfill”的问题。
- **唯一不达标是 `clipfrac=0.000586`，远低于 gate 要求的 0.02**。`check_gate.py:84` 与 PREREG 表都要求 DAPO clipfrac∈[0.02,0.5]；按当前预注册跑 gate，DAPO 必然 FAIL。

---

## §2 最小 P0（修完即允许 gate-entry）

### P0-1 DAPO clipfrac 判据先预注册修正（唯一阻塞）

- 现状：DAPO full 的 clip-higher 是 `clip_low=0.2 / clip_high=0.28`；20 步 smoke clipfrac=0.000586；LR 5e-6 下 40–50 步大概率仍远低于 0.02。这个阈值是从 GRPO 直接复用的，对 DAPO 不适用。
- 修法（二选一，**必须在开 gate 前**完成并记录，不能看到 gate 结果后再改）：
  1. **把 DAPO clipfrac 降级为诊断**（像 PPO EV 一样，不参与硬失败）；gate 只保留 reward/zero-var/EOS/batch_fill/KL=0/token/overlong/no-NaN；
  2. 或按 smoke 先验重新预注册一个 DAPO 专用范围（例如 `clipfrac≥0` 或 `[0,0.5]`），并在 PREREG/check_gate/final plan 同步写明“旧 0.02 是 GRPO 阈值，不适用于 DAPO”。
- 必须同步：`PREREGISTRATION_RL_20261202.md`、`check_gate.py:84`、`EXPERIMENT_PLAN_FINAL_20261202.md` gate 表、`gate_summary` 说明；保留修订记录（时间/原因/未看 gate 结果）。
- 修完后，按当前 smoke 其他项均达标，DAPO gate 可以跑；否则不要开 gate。

### P0-2（随 P0-1 一起做）gate 前工件核对

- `run_rl_gate.sh` 已包含 DAPO；`check_gate.py` 已包含 DAPO record/eval；
- 确认 server B_band（≥300）与 local B_band 32 的差异只影响 smoke，不影响 gate；
- 确认 DAPO gate config `max_steps=40`、B_band、max512、`dapo_max_attempts=4`；gate 输出 `gate_summary.json`+`gate_decision.json`；
- 确认 DPO/PPO/GRPO 的 gate 配置未因 smoke 改动。

---

## §3 允许条件

**在 P0-1（DAPO clipfrac 判据预注册修正）完成并记录后，允许 SFT P5 结束后按预注册跑 0.6B gate（DPO/PPO/GRPO/DAPO）。**

- gate 不是 final sign-off；gate PASS 后才进入 full，再 final sign-off。
- 若 gate 中 DAPO 仍因其他项失败，按预注册“失败不进入 full”，记录原因，不用 full 反推 gate。
- 不建议为了过 gate 改 reward/EOS/batch_fill 等硬判据；只修 DAPO clipfrac 这个明显不适用的阈值，并预注册留痕。

---

## §4 四维评分（gate-entry 视角）

- 合理性 **4/5**：smoke 已闭环，数据/预算/预注册齐；扣分在 DAPO clipfrac 阈值复用。
- 完整性 **4/5**：gate/check_gate/full/LOO 配置齐；扣分在阈值同步。
- 创新性 **2.5/5**：DAPO-style adaptation + LOO-4 + no-gold risk–coverage；不是新算法。
- 可行性 **3.5/5**：预算 4–6h gate；修完判据即可跑；DAPO 其他项 smoke 已达标。
- 综合 **3.5/5**；**当前 gate-entry：不允许；P0-1 修完即允许。**

---

**一句话**：DAPO smoke 已经证明 DS/token/overlong/EOS/batch_fill 都正常，**唯一挡 gate 的是 `clipfrac=0.000586` 对不上 0.02 的旧阈值**；把这个 DAPO 阈值预注册改成诊断/专用范围并同步 PREREG/check_gate，就可以在 SFT P5 后开 gate。这不是 final sign-off。

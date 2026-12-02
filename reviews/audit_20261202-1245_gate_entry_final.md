# Gate-entry 最终批准（task-47，2026-12-02 12:45）

- 审核人：审核智能体 auditor（只读；只写 `reviews/`）
- 对象：`0efdb71` + tag `rl-v22-gate`；`check_gate.py`、`PREREGISTRATION_RL_20261202.md`、FROZEN、B_band manifest
- 复跑：`pytest tests -q` → **212 passed**；git clean；tag 指向 `0efdb71`
- 结论：**不批准（当前状态）；唯一 P0 修完即批准 gate-entry**。

## P0（唯一）

**`check_gate.py` 的 DPO acc 判据仍与预注册不一致**
- `scripts/check_gate.py:55` 仍为 `acc_last20 >= 0.5`。
- 但 `reports/PREREGISTRATION_RL_20261202.md:51` 明确“gate 前修订：DPO 用 margin_last20>0、**acc_last20>0** 非退化”；`:63` DPO 行写“margin/acc 非退化”。
- 影响：DPO gate 的 acc 在 (0,0.5) 时会被 check_gate 判 FAIL，公式与预注册不一致；lead 声称“DPO acc 已修”但实际代码未改。
- 期望（最小一行）：`add("dpo:acc>0", finite(dpo.get("acc_last20")) and dpo["acc_last20"] > 0, ...)`，或删除 acc 硬判据并只报“非退化”；改后重跑 `check_gate` 的 PASS mock（evals 非空）和一次实际 gate_summary dry-run。

## 其他已核实（无 P0）

- FROZEN 顺序已修：`docs/design/FROZEN.md:4,46` 现为“gate-entry 审批 → 0.6B gate → gate PASS → final sign-off/full”；符合本次 gate-entry（不是 final sign-off）。
- DAPO clipfrac 已改为 diagnostic（`check_gate.py:84-85`，PREREG DAPO 行一致）；nan 字段与 DAPO token-level/overlong/batch_filled/KL=0 判据在 check_gate 中；PPO value-loss/EV OR 已实现。
- DAPO full B_band 20-step smoke 已核：reward 0.3603、zero_var_all 0、batch_filled_rate 1.0、EOS 0.75、KL=0、overlong_eos_penalized 71、token_level true；D1 pass@1 0.1733；`reports/DAPO_FULL_SMOKE.md` 明确不是正式 gate。
- `run_rl_gate.sh` 已含 DAPO full、D1 eval、B_band manifest 生成、check_gate；B_band manifest 本地 32 题已记录，server B_band 会在 gate 重建并写 manifest（`B_band_manifest.json` 的 server_block 注明 pending）。
- 212 tests passed；git clean；tag `rl-v22-gate` 指向 `0efdb71`。

## 批准条件

1. 修 `check_gate.py:55` 的 DPO acc 一条（>0 或删除硬判据，与 PREREG §3/§4 对齐）；
2. 重跑 212 tests 与 `check_gate` PASS mock；git clean/tag 更新；
3. SFT P5 结束、GPU 空闲、`ALL_SEEDS3_DONE`、无 SFT 进程、B_band≥300、A2 adapter/D1/D2/DPO pairs 齐全。

满足 1–2 后：**批准 gate-entry**，允许在 SFT P5 结束后按 v2.2 跑 DPO/PPO/GRPO/DAPO 0.6B gate；**仍不是 final sign-off**，final sign-off 在 gate PASS 后另做。

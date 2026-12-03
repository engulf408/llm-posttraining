# 会签：v2.3.8 PPO EOS last20 聚合修订（2026-12-03）

- 会签人：`auditor2`（设计/统计；只读；未跑 GPU）
- 对象：commit `db5f56f`、`GATE_CRITERIA_AMENDMENT_V238.md`、`check_gate.py`、`train_ppo.py`/`train_grpo.py`、`reviews/gate_v237_fail_20261203/`
- 结论：**通过**。

## 核验

- **统计方向正确**：last-step 4 条 rollout 的 EOS 是二项噪声（p=0.1 时全不 EOS 约 65.6%）；改为 **last20 加权聚合（约 80 样本）** 比单 step 稳，阈值仍 0.05、未降低。
- **三方法统一**：GRPO/PPO/DAPO 的 `check_gate` 都改为 `eos_last20>0.05`；`last_step_eos`、`trunc_last20` 仅诊断；`train_ppo`/`train_grpo` 均输出 `eos_count_total/samples_total/eos_rate_last20/trunc_rate_last20`。
- **FAIL 保留**：v2.3.7 FAIL 原始 decision/summary/versions/4 records/PPO log/run log 已归档 `reviews/gate_v237_fail_20261203/`。
- **重跑纪律**：修订冻结后只重跑一次完整四方法 gate；FAIL 仍拒绝 full；不单跑 PPO/不拼结果；last20 仍 FAIL 则 gate FAIL、不绕过。
- **PPO 弱 baseline**：D1 0.1667<SFT 0.1733、format 0.4933；gate 只判链路，不写“PPO 有效”，full 如实报告。

## P1（不阻塞 tag/重跑）

1. `eos_count_total` 用 `round(rate*samples)` 聚合有取整误差；建议直接累计 `eos_count/samples` 原始计数，或至少保留 `samples_total` 供复算。
2. `last20` 在 p=0.05 时有约 1.6% 假失败（80 样本）；报告可补 Wilson/Clopper–Pearson CI，并在 gate summary 写样本数。
3. gate 新跑需记录 commit/tag/B_band/DPO band pairs sha；v2.3.8 tag 后再跑，确保 provenance 与 v2.3.7 FAIL 区分。
4. full 启动仍以用户授权为准；本会签不触发执行。

**一句话**：last-step EOS 噪声诊断成立；last20 聚合、阈值不降、FAIL 保留、单次重跑纪律均满足，**通过**，可 tag v2.3.8 后重跑 gate。

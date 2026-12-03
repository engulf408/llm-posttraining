# 会签：PPO EOS=0 诊断与 gate 判据修订（2026-12-03）

- 会签人：`auditor2`（设计/统计角度；只读；未跑 GPU）
- 对象：`reviews/final/ppo_eos_diagnosis_20261203.md`
- 结论：**有条件通过**。

## 判断

- **last-step 4 条 rollout 的 EOS 是统计噪声**：p=0.5 时 4 条全截断概率 6.25%；p=0.1 时 4 条全不 EOS 概率约 65.6%——用 `last_eos_rate` 做硬 gate 判据本身不成立。
- **PPO 确有截断偏高/弱 baseline**：D1 pass@1=0.1667 < SFT 0.1733，format=0.4933；不能写成“PPO 没问题”。
- **聚合 EOS 的方向正确**；但不能用“全 40 步 mean”做硬判据：早期探索可能 EOS 高、末期崩塌会被平均掩盖。

## 必要条件（冻结后再重跑）

1. **主判据用最后 K 步聚合 EOS**（建议最后 10–20 步、40–80 样本；不要用全 40 步 mean），阈值仍 pre-register >0.05；
2. `train_ppo` 记录 `eos_count_total/samples_total/eos_rate_mean/eos_rate_lastK/eos_rate_last_step/trunc_rate_lastK`；
3. `check_gate`：`ppo:eos_lastK>0.05` 为硬判据；`last_step_eos`、`trunc_mean` 只诊断；**不把阈值降到 0**；
4. 报告 Wilson/Clopper–Pearson 区间与样本数，避免 4 样本误判；
5. 修订写入 PREREG/FROZEN/current，保留原 FAIL 证据，**只重跑一次完整四方法 gate**，不单跑 PPO 拼结果；
6. PPO D1 0.1667<SFT 0.1733 只能写“弱 baseline / gate 链路通过”，不能写“PPO 有效”。

## P1

- 若最后 K 步聚合仍 FAIL，按诊断 §3.4 把 PPO 标为“gate 不稳定 baseline”，不阻塞 DAPO 主实验，但 full 如实报告。
- `trunc_rate` 高说明长短尾问题；full 报告需列 avg_len/trunc/EOS，不只看 EOS。
- `gate` 的 DPO band pairs/provenance 仍按 v2.3.7 前置项核，不要只修 EOS。

> 一句话：**EOS 判据从 last-step 改为“最后 K 步聚合 + last-step/trunc 诊断”才统计上成立；全 40 步 mean 会掩盖末期崩塌，不能当主判据。**

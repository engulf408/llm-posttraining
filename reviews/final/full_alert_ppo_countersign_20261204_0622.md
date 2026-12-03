# 会签：PPO seed42 full 退化告警（2026-12-04 06:22）

- 会签人：`auditor2`（统计/结论边界；只读；未跑 GPU）
- 对象：`reviews/final/full_alert_ppo_20261204_0622.md`
- 结论：**通过（full 继续；PPO 降级为 implementation unstable / degenerate baseline，排除出方法结论）。**

## 统计/结论边界

1. **PPO 在 PREREG 中是 secondary**：技术 primary 是 DAPO vs GRPO；PPO 不参与 primary 判定。PPO seed42 在 step≈435/500 出现 reward=0、EOS=0、trunc=1、KL 0.64–1.15，是**实现/长跑不稳定**，不是“PPO 方法失败”的证据。
2. **不得用 PPO 做方法结论**：
   - 不写“PPO 有效”，也不写“PPO 方法失败”；
   - 不把 gate PPO D1 .18 或 full PPO 退化结果放入 DAPO/GRPO 主比较；
   - PPO 只作 implementation-unstable / degenerate baseline 附录，报告 KL/value/entropy/长度证据。
3. **full 继续**：PPO 退化不影响已完成 DPO 和后续 GRPO/DAPO primary；停止 full 会浪费已完成算力，且不会让 primary 更干净。
4. **E 只评一次不变**：PPO 若退化成 0/崩，E 结果如实列入 appendix；不因 PPO 单独重评 E，不挑 checkpoint。
5. **不改 primary/PREREG/gate 判据**：不能因为 PPO 崩了就改主指标、改 gate、或重跑 PPO 拼结果；任何 PPO diagnostic 单独记录，不混入 primary。
6. **gate 只是初步信号**：gate 40 步 PPO 通过、full 500 步退化，说明 gate 不保证长跑稳定；这是限制，不是改判据的理由。gate 的 DAPO .22 vs GRPO .20 仍不得当 primary。
7. **seed43 PPO**：若继续跑，只能算 diagnostic/completeness；不得用 seed43 替换 seed42、不得挑 seed；若 seed42 已明确退化且预算紧，建议跳过 PPO seed43，把省下时间留给 primary/LOO，并在报告写“PPO 仅 1 seed、implementation unstable”。该决定需 Lead 记录，不影响 primary。

## 必要条件（P0）

- PPO 从 primary/secondary 方法结论中排除，仅保留“implementation unstable”失败分析；
- 不写“PPO 方法失败/有效”；
- 不因 PPO 改 E/primary/判据；
- 若跑 PPO seed43，必须预先声明 diagnostic，且不挑结果；
- full 继续、E 一次、DAPO/GRPO 主比较不变。

## P1

- full 后做 PPO 诊断：KL 爆/长度顶满/EOS=0/value 负 EV，定位是超参、KL、value head 还是 500 步不稳定；不重跑 full 500。
- 报告列 PPO gate（40 步）vs full（500 步）差异，作为 gate 外推限制。
- 预算：若跳过 PPO seed43，更新 run 数/预算，主方法 2 seed 不砍。
- 结论边界继续保留：DAPO .22 vs GRPO .20 是 gate 初步信号，full 2 seed 后才谈方向/MDE。

**一句话**：full 继续；PPO 只写“implementation unstable/degenerate baseline”，不作方法结论；DAPO vs GRPO primary 与 E-once 不变；gate 22/20 不当 primary。**

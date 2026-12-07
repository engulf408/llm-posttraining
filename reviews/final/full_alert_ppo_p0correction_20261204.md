# 会签：PPO deviation / ledger P0 修正（commit 366690e，2026-12-04）

- 会签人：`auditor2`（统计/结论边界；只读；未跑 GPU）
- 对象：`FULL_LAUNCH_20261204.md`、`VERSIONS_MANIFEST.full`、`run_rl_full.sh`、commit 366690e、PPO raw log
- 结论：**有条件通过（full 可继续，不重启）；修正记录可以，但 running full 的 ledger/PPO s43 必须在结束后补验证。**

## 已核

- **PPO s42 协议偏离起点已修正**：reward=0 连续≥10 首步 168；EOS=0 连续≥10 首步 170；KL>0.2 连续≥10 首步 187；不是此前写的 350–435。raw log 439 行可复算。
- **PPO 隔离**：s42 为 implementation unstable/degenerate，不参与 primary/secondary 方法结论、不算 PPO CI/排名、不写 PPO 方法失败/有效；E 若评到 PPO 只作 appendix invalid。
- **ledger 本地脚本已改**：`run_rl_full.sh` 的 equal-token ledger 改用 `dpo_pairs_06b_band.jsonl`（503/sha 0866…），与 DPO full 实际 pairs 一致；旧 2655 不再作为 ledger 输入。
- **PPO s43 规则**：若随 full 跑满 500，记录额外 protocol deviation，仅 diagnostic，不参与 PPO 统计/不替换 s42；不 cherry-pick seed。
- full 未停；primary DAPO vs GRPO 不受 PPO 影响；E 只评一次；gate 22/20 仍不当 primary。

## 必要条件（full 结束后验证）

1. **running full 启动于 366690e 之前**：进程内的 ledger 可能仍用旧 2655 pairs；full 结束后必须用 band pairs 503 **重算** `equal_token_ledger`，在报告中写 `pairs=503/sha 0866`，不得直接使用旧 ledger。若自动产物已生成旧 ledger，保留为“错误/旧版本”但不用于 fairness。
2. `FULL_LAUNCH`/`VERSIONS.full`/最终报告三处 deviation 起点统一为 **168/170/187**，并保留 raw log；不得只写“350–435”。
3. PPO s42/s43 在最终报告中标 `implementation unstable/protocol deviation`，不进 primary/secondary 比较；PPO s43 若跑满记录额外 deviation；若可跳过则记录 skip，不硬跑。
4. E 只评一次；PPO E 仅 appendix；DAPO/GRPO primary 不变。
5. full 完成后更新 budget actual（PPO 额外 ~250–270 步 + s43 若跑的算力计入），但主方法 2 seed 不砍。

## 结论

**有条件通过。** 现有修正方向正确；full 可继续且不需重启。full 后必须按 band 503 重算 ledger、统一 deviation 记录、隔离 PPO，再谈结果/结论。gate 22% vs 20% 仍只是初步信号，不能当 primary。
